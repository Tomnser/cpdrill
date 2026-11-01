"""AI review of an attempt's latest judged code (PLAN.md §6).

The server picks the mode from the attempt, never the client: **socratic** while the attempt is
open, **full** once it has ended (accepted, given up or timed out: the point where the debrief
opens too). A Socratic prompt gets neither the reference solution, the debrief nor the technique,
and a Socratic response containing a fenced code block is discarded. Reviews are stored per
attempt; asking again about the same submission returns the stored review without a new call.
Each stored Socratic review counts as one hint when the attempt is graded (`AttemptService`).

The feature is off (and hidden by the UI) unless a reviewer exists, which `context.py` builds
only while `ANTHROPIC_API_KEY` is set.
"""

from __future__ import annotations

from pathlib import Path

from cpdrill.core.exercise import DEBRIEF, STATEMENT, Exercise, Role
from cpdrill.core.judge import Verdict
from cpdrill.core.review import (
    PROMPT_FILE,
    FullIssue,
    FullReview,
    Reference,
    Reviewer,
    ReviewFailed,
    ReviewMode,
    ReviewSubject,
    build_prompt,
    code_fence_in,
    load_template,
    parse_stored,
)
from cpdrill.core.tests_io import TestGroup, load_cases
from cpdrill.db import attempts, reviews, submissions
from cpdrill.db.attempts import AttemptRow
from cpdrill.db.database import Database
from cpdrill.db.reviews import ReviewRow
from cpdrill.db.submissions import SubmissionRow
from cpdrill.services.attempts import STARTER_EXT, AttemptConflict, AttemptNotFound, AttemptService
from cpdrill.services.catalog import Catalog
from cpdrill.services.clock import Clock, stamp, utc_now
from cpdrill.services.text import shown
from cpdrill.services.views import JudgeKind, ReviewIssueView, ReviewStatusView, ReviewView

SAMPLES_IN_PROMPT = 3

JUDGED_BY: dict[str, str] = {
    "run": "Run (the samples and the student's own tests)",
    "submit": "Submit (the samples, then the hidden tests)",
    "debug": "a sanitizer re-run of one test",
}
VERDICT_NAMES: dict[str, str] = {
    Verdict.AC: "accepted",
    Verdict.WA: "wrong answer",
    Verdict.TLE: "time limit exceeded",
    Verdict.RE: "runtime error",
    Verdict.CE: "compile error",
}


class ReviewUnavailable(Exception):
    pass


class ReviewService:
    def __init__(
        self,
        db: Database,
        catalog: Catalog,
        attempts: AttemptService,
        reviewer: Reviewer | None,
        clock: Clock = utc_now,
        template: Path = PROMPT_FILE,
    ) -> None:
        self._db = db
        self._catalog = catalog
        self._attempts = attempts
        self._reviewer = reviewer
        self._clock = clock
        self._template = template

    def status(self) -> ReviewStatusView:
        reviewer = self._reviewer
        return ReviewStatusView(
            enabled=reviewer is not None, model=None if reviewer is None else reviewer.model
        )

    def for_attempt(self, attempt_id: int) -> list[ReviewView]:
        """Newest first."""
        with self._db.transaction() as conn:
            if attempts.get(conn, attempt_id) is None:
                raise AttemptNotFound(f"attempt {attempt_id}")
            judged = {s.id: s for s in submissions.for_attempt(conn, attempt_id)}
            rows = reviews.for_attempt(conn, attempt_id)
        return [_view(row, judged[row.submission_id]) for row in reversed(rows)]

    def request(self, attempt_id: int) -> ReviewView:
        """Review the attempt's latest judged code, in the mode its state allows."""
        reviewer = self._reviewer
        if reviewer is None:
            raise ReviewUnavailable("AI review is off: set ANTHROPIC_API_KEY and restart cpdrill")
        with self._db.transaction() as conn:
            row = attempts.get(conn, attempt_id)
            if row is None:
                raise AttemptNotFound(f"attempt {attempt_id}")
            row = self._attempts.expire_in(conn, row)
            mode: ReviewMode = "socratic" if row.ended_at is None else "full"
            submission = _reviewed(row, submissions.for_attempt(conn, attempt_id))
            stored = reviews.find(conn, submission.id, mode)
            if stored is not None:
                return _view(stored, submission)
        exercise = self._catalog.get(row.exercise_id)
        # The call takes a while, so it runs outside any transaction.
        prompt = build_prompt(
            mode, _subject(exercise, submission, mode), load_template(self._template)
        )
        result = reviewer.review(prompt)
        if mode == "socratic" and code_fence_in(result.review) is not None:
            raise ReviewFailed(
                "The review contained code, which a review before the attempt is solved must not;"
                " it was discarded. Ask again."
            )
        with self._db.transaction() as conn:
            saved = reviews.insert(
                conn,
                attempt_id=attempt_id,
                submission_id=submission.id,
                mode=mode,
                model=result.model,
                response=result.review.model_dump_json(),
                at=stamp(self._clock()),
            )
        return _view(saved, submission)


def _reviewed(row: AttemptRow, history: list[SubmissionRow]) -> SubmissionRow:
    """The accepted submit of a solved attempt, else the latest Run, Submit or sanitizer run."""
    if row.outcome == "ac":
        accepted = [s for s in history if s.kind == "submit" and s.verdict == Verdict.AC]
        if accepted:
            return accepted[-1]
    if not history:
        raise AttemptConflict("nothing to review yet: Run or Submit your code first")
    return history[-1]


def _subject(exercise: Exercise, submission: SubmissionRow, mode: ReviewMode) -> ReviewSubject:
    spec = exercise.spec
    if spec.function is not None:
        program = (
            f"only the function `{spec.function.signature}`; a hidden harness (which already"
            " includes <bits/stdc++.h> and `using namespace std`) reads the input, calls it and"
            " prints the result"
        )
    else:
        program = "a complete program reading standard input and writing standard output"
    samples = load_cases(exercise, TestGroup.SAMPLE)[:SAMPLES_IN_PROMPT]
    statement = exercise.read_text(STATEMENT).strip()
    for case in samples:
        statement += (
            f"\n\nSample {case.name} input:\n{shown(case.input)}"
            f"\nSample {case.name} output:\n{shown(case.expected)}"
        )
    verdict = VERDICT_NAMES.get(submission.verdict, submission.verdict)
    reference = None
    if mode == "full":
        reference = Reference(
            technique=spec.technique,
            solution=exercise.source(Role.SOLUTION, STARTER_EXT).read_text(encoding="utf-8"),
            debrief=exercise.read_text(DEBRIEF) if exercise.path(DEBRIEF).is_file() else "",
        )
    return ReviewSubject(
        title=spec.title,
        statement=statement,
        program=program,
        limits=f"{spec.limits.time_ms} ms CPU time, {spec.limits.memory_mb} MB memory",
        verdict=f"{JUDGED_BY[submission.kind]}: {verdict}",
        code=submission.code,
        reference=reference,
    )


def _view(row: ReviewRow, submission: SubmissionRow) -> ReviewView:
    review = parse_stored(row.mode, row.response)
    full = review if isinstance(review, FullReview) else None
    last_line = max(1, submission.code.rstrip("\n").count("\n") + 1)

    def line(n: int) -> int:
        return min(max(n, 1), last_line)

    return ReviewView(
        id=row.id,
        attempt_id=row.attempt_id,
        submission_id=row.submission_id,
        mode=row.mode,
        model=row.model,
        created_at=row.created_at,
        submission_kind=_kind(submission.kind),
        verdict=submission.verdict,
        code=submission.code,
        summary=review.summary,
        issues=[
            ReviewIssueView(
                start_line=line(min(issue.region.start_line, issue.region.end_line)),
                end_line=line(max(issue.region.start_line, issue.region.end_line)),
                severity=issue.severity,
                question=None if isinstance(issue, FullIssue) else issue.question,
                explanation=issue.explanation if isinstance(issue, FullIssue) else None,
                fix=(issue.fix.strip("\n") or None) if isinstance(issue, FullIssue) else None,
            )
            for issue in review.issues
        ],
        complexity=None if full is None else full.complexity,
        edge_cases=[] if full is None else list(full.edge_cases),
        idioms=[] if full is None else list(full.idioms),
        speed_tips=[] if full is None else list(full.speed_tips),
    )


def _kind(kind: str) -> JudgeKind:
    if kind == "submit":
        return "submit"
    return "debug" if kind == "debug" else "run"
