"""The attempt lifecycle: open → (gate) → coding → AC or give up.

An attempt is locked while its reasoning gate is unanswered, active while coding, and ends on
an accepted Submit or an explicit give-up. Only then do the debrief, the reference solution and
a disguised technique become visible.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from cpdrill.core.exercise import DEBRIEF, Exercise, Role
from cpdrill.core.judge import Verdict
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.reasoning import choice_order, displayed_order, gate_is_open
from cpdrill.core.schema import ChoiceQuestion, Question
from cpdrill.db import attempts, drafts, submissions
from cpdrill.db.attempts import AnswerRow, AttemptRow
from cpdrill.db.database import Connection, Database
from cpdrill.services.catalog import Catalog
from cpdrill.services.views import (
    AnswerRequest,
    AttemptStatus,
    AttemptView,
    DebriefView,
    JudgeKind,
    QuestionView,
)

PRACTICE = "practice"
STARTER_EXT = CppLanguage.source_ext
"""Starter code shown in a new attempt; per-language starters arrive with the Python track."""

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


class AttemptNotFound(Exception):
    pass


class AttemptConflict(Exception):
    """The request does not fit the attempt's current state."""


class AttemptLocked(AttemptConflict):
    pass


class InvalidAnswer(Exception):
    pass


class AttemptService:
    def __init__(self, db: Database, catalog: Catalog, clock: Clock = utc_now) -> None:
        self._db = db
        self._catalog = catalog
        self._clock = clock

    # --- queries -------------------------------------------------------------------------------

    def current(self, exercise_id: str) -> AttemptView | None:
        """The open attempt, else the most recent finished one, else None."""
        exercise = self._catalog.get(exercise_id)
        with self._db.transaction() as conn:
            row = attempts.latest(conn, exercise_id)
            return None if row is None else self._view(conn, row, exercise)

    def revealed_exercises(self) -> set[str]:
        with self._db.transaction() as conn:
            return attempts.revealed_exercise_ids(conn)

    def debrief(self, attempt_id: int) -> DebriefView:
        with self._db.transaction() as conn:
            row, exercise = self._load(conn, attempt_id)
            if row.ended_at is None:
                raise AttemptConflict("the debrief opens after an accepted submit or giving up")
            history = submissions.for_attempt(conn, attempt_id)
            draft = drafts.get(conn, attempt_id)
            code = history[-1].code if history else draft.code if draft is not None else ""
        return DebriefView(
            debrief=exercise.read_text(DEBRIEF),
            technique=exercise.spec.technique,
            tags=list(exercise.spec.tags),
            solution=exercise.source(Role.SOLUTION, STARTER_EXT).read_text(encoding="utf-8"),
            code=code,
        )

    # --- commands ------------------------------------------------------------------------------

    def start(self, exercise_id: str) -> AttemptView:
        exercise = self._catalog.get(exercise_id)
        with self._db.transaction() as conn:
            latest = attempts.latest(conn, exercise_id)
            if latest is not None and latest.ended_at is None:
                raise AttemptConflict(f"attempt {latest.id} on {exercise_id} is still open")
            now = self._now()
            gated = exercise.spec.reasoning.require_before_coding
            row = attempts.insert(
                conn,
                exercise_id=exercise_id,
                mode=PRACTICE,
                started_at=now,
                unlocked_at=None if gated else now,
                choice_order=choice_order(exercise.spec, rng=None),
            )
            return self._view(conn, row, exercise)

    def answer(self, attempt_id: int, question: int, request: AnswerRequest) -> AttemptView:
        with self._db.transaction() as conn:
            row, exercise = self._load(conn, attempt_id)
            self._require_open(row)
            questions = exercise.spec.reasoning.questions
            if not 0 <= question < len(questions):
                raise InvalidAnswer(f"question {question} does not exist")
            if any(a.question == question for a in attempts.answers(conn, attempt_id)):
                raise AttemptConflict(f"question {question} is already answered")
            spec_question = questions[question]
            if isinstance(spec_question, ChoiceQuestion):
                order = displayed_order(spec_question, _stored_order(row, question))
                if request.choice is None or not 0 <= request.choice < len(order):
                    raise InvalidAnswer("pick one of the choices")
                original = order[request.choice]
                attempts.save_answer(
                    conn,
                    attempt_id,
                    question=question,
                    choice=original,
                    correct=original == spec_question.answer,
                    text=None,
                    at=self._now(),
                )
            else:
                text = (request.text or "").strip()
                if not text:
                    raise InvalidAnswer("write an answer first")
                attempts.save_answer(
                    conn,
                    attempt_id,
                    question=question,
                    choice=None,
                    correct=None,
                    text=text,
                    at=self._now(),
                )
            return self._view(conn, row, exercise)

    def unlock(self, attempt_id: int) -> AttemptView:
        """Start coding (and the timer) once the gate is answered. Idempotent."""
        with self._db.transaction() as conn:
            row, exercise = self._load(conn, attempt_id)
            self._require_open(row)
            answered = {a.question for a in attempts.answers(conn, attempt_id)}
            if not gate_is_open(exercise.spec, answered):
                raise AttemptLocked("answer every reasoning question first")
            attempts.set_unlocked(conn, attempt_id, self._now())
            return self._view(conn, _reload(conn, attempt_id), exercise)

    def unlock_hint(self, attempt_id: int) -> AttemptView:
        with self._db.transaction() as conn:
            row, exercise = self._load(conn, attempt_id)
            self._require_coding(row)
            unlocked = attempts.unlocked_hints(conn, attempt_id)
            if unlocked >= len(exercise.spec.hints):
                raise AttemptConflict("there are no more hints")
            attempts.unlock_hint(conn, attempt_id, unlocked, self._now())
            return self._view(conn, row, exercise)

    def give_up(self, attempt_id: int) -> AttemptView:
        with self._db.transaction() as conn:
            row, exercise = self._load(conn, attempt_id)
            self._require_open(row)
            attempts.end(conn, attempt_id, "gave_up", self._now())
            return self._view(conn, _reload(conn, attempt_id), exercise)

    def save_draft(self, attempt_id: int, code: str) -> None:
        with self._db.transaction() as conn:
            self._load(conn, attempt_id)
            drafts.save(conn, attempt_id, code, self._now())

    # --- used by judging -----------------------------------------------------------------------

    def exercise_for_judging(self, attempt_id: int) -> Exercise:
        """The attempt's exercise; refuses while the reasoning gate is still locked."""
        with self._db.transaction() as conn:
            row, exercise = self._load(conn, attempt_id)
        if row.unlocked_at is None:
            raise AttemptLocked("answer the reasoning questions before running code")
        return exercise

    def record(
        self,
        attempt_id: int,
        *,
        kind: JudgeKind,
        language: str,
        code: str,
        verdict: Verdict,
        compiler: str,
    ) -> None:
        """Log a judge call; an accepted Submit ends an open attempt as solved."""
        with self._db.transaction() as conn:
            now = self._now()
            submissions.insert(
                conn,
                attempt_id=attempt_id,
                kind=kind,
                language=language,
                code=code,
                verdict=verdict.value,
                compiler=compiler,
                at=now,
            )
            if kind == "submit" and verdict is Verdict.AC:
                attempts.end(conn, attempt_id, "ac", now)

    # --- helpers -------------------------------------------------------------------------------

    def _now(self) -> str:
        # Milliseconds: the browser compares the draft's save time with its local copy.
        return self._clock().isoformat(timespec="milliseconds")

    def _load(self, conn: Connection, attempt_id: int) -> tuple[AttemptRow, Exercise]:
        row = attempts.get(conn, attempt_id)
        if row is None:
            raise AttemptNotFound(f"attempt {attempt_id}")
        return row, self._catalog.get(row.exercise_id)

    @staticmethod
    def _require_open(row: AttemptRow) -> None:
        if row.ended_at is not None:
            raise AttemptConflict(f"attempt {row.id} is already finished")

    @staticmethod
    def _require_coding(row: AttemptRow) -> None:
        AttemptService._require_open(row)
        if row.unlocked_at is None:
            raise AttemptLocked("answer the reasoning questions first")

    def _view(self, conn: Connection, row: AttemptRow, exercise: Exercise) -> AttemptView:
        spec = exercise.spec
        answers = {a.question: a for a in attempts.answers(conn, row.id)}
        history = submissions.for_attempt(conn, row.id)
        submits = [s for s in history if s.kind == "submit"]
        starter = exercise.source(Role.STARTER, STARTER_EXT)
        draft = drafts.get(conn, row.id)
        return AttemptView(
            id=row.id,
            exercise_id=row.exercise_id,
            mode=row.mode,
            status=_status(row),
            started_at=row.started_at,
            unlocked_at=row.unlocked_at,
            ended_at=row.ended_at,
            gate_required=spec.reasoning.require_before_coding,
            gate_open=gate_is_open(spec, set(answers)),
            questions=[
                _question_view(i, q, _stored_order(row, i), answers.get(i))
                for i, q in enumerate(spec.reasoning.questions)
            ],
            hints=spec.hints[: attempts.unlocked_hints(conn, row.id)],
            hints_total=len(spec.hints),
            code=draft.code if draft is not None else _starter(starter),
            draft_saved_at=draft.updated_at if draft is not None else None,
            submits=len(submits),
            failed_submits=sum(s.verdict != Verdict.AC for s in submits),
        )


def _starter(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _status(row: AttemptRow) -> AttemptStatus:
    if row.outcome == "ac":
        return "solved"
    if row.outcome == "gave_up":
        return "gave_up"
    return "locked" if row.unlocked_at is None else "active"


def _stored_order(row: AttemptRow, question: int) -> list[int]:
    return row.choice_order[question] if question < len(row.choice_order) else []


def _reload(conn: Connection, attempt_id: int) -> AttemptRow:
    row = attempts.get(conn, attempt_id)
    assert row is not None
    return row


def _question_view(
    index: int, question: Question, stored: list[int], answer: AnswerRow | None
) -> QuestionView:
    if isinstance(question, ChoiceQuestion):
        order = displayed_order(question, stored)
        answered = answer is not None
        return QuestionView(
            index=index,
            prompt=question.prompt,
            kind="choice",
            choices=[question.choices[i] for i in order],
            answered=answered,
            chosen=order.index(answer.choice)
            if answer is not None and answer.choice in order
            else None,
            correct=answer.correct if answer is not None else None,
            correct_choice=order.index(question.answer) if answered else None,
            explain=question.explain if answered else None,
            text=None,
        )
    return QuestionView(
        index=index,
        prompt=question.prompt,
        kind="free_text",
        choices=[],
        answered=answer is not None,
        chosen=None,
        correct=None,
        correct_choice=None,
        explain=None,
        text=answer.text if answer is not None else None,
    )
