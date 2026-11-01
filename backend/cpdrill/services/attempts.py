"""The attempt lifecycle: open → (gate) → coding → AC, give up or timeout.

An attempt is locked while its reasoning gate is unanswered, active while coding, and ends on
an accepted Submit, an explicit give-up, or (drill attempts) when its deadline passes. Only then
do the debrief, the reference solution and a disguised technique become visible.

Ending an attempt derives its review grade (a Socratic AI review counts as a hint) and, for
`srs: true` exercises, updates the exercise's SRS card in the same transaction. A card that is
not due yet may only move earlier: again reschedules it as usual, hard reschedules it but keeps
the due date if the new one would be later, and good and easy leave it unchanged.

Modes:
- practice: the starter file and the gate in authored order.
- review: started instead of practice when an SRS exercise is due.
- drill: started by a drill, with a deadline.

Review rules (blank rewrite) apply to every attempt opened on a due SRS exercise, review or drill:
the editor starts empty (stdio) or with the bare signature (function), and choices are shuffled.
"""

from __future__ import annotations

import random
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path

from cpdrill.core import grading, srs
from cpdrill.core.exercise import DEBRIEF, Exercise, Role, blank_rewrite_code
from cpdrill.core.judge import Verdict
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.reasoning import choice_order, displayed_order, gate_is_open
from cpdrill.core.schema import ChoiceQuestion, Question
from cpdrill.db import attempts, drafts, reviews, submissions
from cpdrill.db import srs as cards
from cpdrill.db.attempts import AnswerRow, AttemptRow, Outcome
from cpdrill.db.database import Connection, Database
from cpdrill.services.catalog import Catalog
from cpdrill.services.clock import Clock, elapsed_ms, local_date, stamp, utc_now
from cpdrill.services.views import (
    AnswerRequest,
    AttemptMode,
    AttemptStatus,
    AttemptView,
    DebriefView,
    JudgeKind,
    QuestionView,
)

PRACTICE: AttemptMode = "practice"
REVIEW: AttemptMode = "review"
DRILL: AttemptMode = "drill"
STARTER_EXT = CppLanguage.source_ext
"""Starter code shown in a new attempt; per-language starters arrive with the Python track."""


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
        """The open attempt, else the most recent finished one, else None.

        None also when the exercise is due for review and its latest attempt is finished: the
        finished attempt must not be shown, and `start` then opens a blank-rewrite review.
        """
        exercise = self._catalog.get(exercise_id)
        with self._db.transaction() as conn:
            row = attempts.latest(conn, exercise_id)
            if row is None:
                return None
            row = self._expire(conn, row, exercise)
            if row.ended_at is not None and self.is_due_in(conn, exercise):
                return None
            return self._view(conn, row, exercise)

    def today(self) -> date:
        return local_date(self._clock())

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
        """A new attempt: a review if the exercise is due, else practice."""
        exercise = self._catalog.get(exercise_id)
        with self._db.transaction() as conn:
            latest = attempts.latest(conn, exercise_id)
            if latest is not None and self._expire(conn, latest, exercise).ended_at is None:
                raise AttemptConflict(f"attempt {latest.id} on {exercise_id} is still open")
            mode = REVIEW if self.is_due_in(conn, exercise) else PRACTICE
            return self._view(conn, self.open_in(conn, exercise, mode), exercise)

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
            self.end_in(conn, row, exercise, "gave_up", self._now())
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
        """Log a judge call; an accepted Submit ends an open attempt as solved.

        The deadline is checked when judging starts (`exercise_for_judging`), so a submit that
        began in time still counts if it finishes after the deadline.
        """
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
                row, exercise = self._load(conn, attempt_id, expire=False)
                self.end_in(conn, row, exercise, "ac", now)

    # --- used by drills, inside their own transaction ------------------------------------------

    def open_in(
        self,
        conn: Connection,
        exercise: Exercise,
        mode: AttemptMode,
        *,
        drill_id: int | None = None,
        minutes: int | None = None,
    ) -> AttemptRow:
        """Insert a new attempt; `minutes` gives it a deadline.

        Review rules apply when the exercise is due, whatever the mode.
        """
        moment = self._clock()
        now = stamp(moment)
        gated = exercise.spec.reasoning.require_before_coding
        blank = self.is_due_in(conn, exercise)
        # Shuffled choices, so that their position is not memorised.
        rng = random.Random() if blank else None
        return attempts.insert(
            conn,
            exercise_id=exercise.id,
            mode=mode,
            blank_rewrite=blank,
            started_at=now,
            unlocked_at=None if gated else now,
            choice_order=choice_order(exercise.spec, rng=rng),
            drill_id=drill_id,
            deadline_at=None if minutes is None else stamp(moment + timedelta(minutes=minutes)),
        )

    def end_in(
        self, conn: Connection, row: AttemptRow, exercise: Exercise, outcome: Outcome, at: str
    ) -> None:
        """Finish an open attempt, grade it and, for SRS exercises, reschedule the card."""
        elapsed = elapsed_ms(row.unlocked_at, at)
        if not attempts.end(conn, row.id, outcome, at, elapsed):
            return
        submits = [s for s in submissions.for_attempt(conn, row.id) if s.kind == "submit"]
        grade = grading.grade(
            grading.AttemptFacts(
                outcome=outcome,
                hints_used=attempts.unlocked_hints(conn, row.id),
                socratic_reviews=reviews.socratic_count(conn, row.id),
                failed_submits=sum(s.verdict != Verdict.AC for s in submits),
                first_submit_ac=bool(submits) and submits[0].verdict == Verdict.AC,
                elapsed_ms=elapsed,
                target_minutes=exercise.spec.target_minutes,
            )
        )
        attempts.set_grade(conn, row.id, grade.value)
        if not exercise.spec.srs:
            return
        today = local_date(at)
        stored = cards.get(conn, exercise.id)
        not_due = stored is not None and date.fromisoformat(stored.due) > today
        if not_due and grade in (grading.Grade.GOOD, grading.Grade.EASY):
            return  # a card that is not due may only move earlier, never later
        card = srs.schedule(None if stored is None else _card(stored), grade, today)
        if not_due and stored is not None and card.due > date.fromisoformat(stored.due):
            card = replace(card, due=date.fromisoformat(stored.due))  # hard: ease drops, due stays
        saved = cards.CardRow(
            exercise_id=exercise.id,
            ease=card.ease,
            interval_days=card.interval_days,
            reps=card.reps,
            lapses=card.lapses,
            due=card.due.isoformat(),
        )
        cards.save(conn, saved)
        cards.log(conn, saved, attempt_id=row.id, grade=grade.value, reviewed_on=today.isoformat())

    def expire_in(self, conn: Connection, row: AttemptRow) -> AttemptRow:
        return self._expire(conn, row, self._catalog.get(row.exercise_id))

    # --- helpers -------------------------------------------------------------------------------

    def _now(self) -> str:
        return stamp(self._clock())

    def _load(
        self, conn: Connection, attempt_id: int, *, expire: bool = True
    ) -> tuple[AttemptRow, Exercise]:
        row = attempts.get(conn, attempt_id)
        if row is None:
            raise AttemptNotFound(f"attempt {attempt_id}")
        exercise = self._catalog.get(row.exercise_id)
        return (self._expire(conn, row, exercise) if expire else row), exercise

    def _expire(self, conn: Connection, row: AttemptRow, exercise: Exercise) -> AttemptRow:
        """End an open attempt whose deadline has passed, as a timeout at the deadline."""
        if row.ended_at is not None or row.deadline_at is None:
            return row
        if self._clock() < datetime.fromisoformat(row.deadline_at):
            return row
        self.end_in(conn, row, exercise, "timeout", row.deadline_at)
        return _reload(conn, row.id)

    def is_due_in(self, conn: Connection, exercise: Exercise) -> bool:
        if not exercise.spec.srs:
            return False
        card = cards.get(conn, exercise.id)
        return card is not None and date.fromisoformat(card.due) <= self.today()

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
        blank = row.blank_rewrite
        draft = drafts.get(conn, row.id)
        if draft is not None:
            code = draft.code
        elif blank:
            code = blank_rewrite_code(spec)
        else:
            code = _starter(exercise.source(Role.STARTER, STARTER_EXT))
        return AttemptView(
            id=row.id,
            exercise_id=row.exercise_id,
            mode=_mode(row.mode),
            blank_rewrite=blank,
            status=_status(row),
            started_at=row.started_at,
            unlocked_at=row.unlocked_at,
            ended_at=row.ended_at,
            deadline_at=row.deadline_at,
            drill_id=row.drill_id,
            elapsed_ms=row.elapsed_ms,
            target_minutes=spec.target_minutes,
            grade=None if row.grade is None else grading.Grade(row.grade),
            gate_required=spec.reasoning.require_before_coding,
            gate_open=gate_is_open(spec, set(answers)),
            questions=[
                _question_view(i, q, _stored_order(row, i), answers.get(i))
                for i, q in enumerate(spec.reasoning.questions)
            ],
            hints=spec.hints[: attempts.unlocked_hints(conn, row.id)],
            hints_total=len(spec.hints),
            code=code,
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
    if row.outcome == "timeout":
        return "timeout"
    return "locked" if row.unlocked_at is None else "active"


def _mode(mode: str) -> AttemptMode:
    if mode == REVIEW:
        return REVIEW
    return DRILL if mode == DRILL else PRACTICE


def _card(row: cards.CardRow) -> srs.Card:
    return srs.Card(
        ease=row.ease,
        interval_days=row.interval_days,
        reps=row.reps,
        lapses=row.lapses,
        due=date.fromisoformat(row.due),
    )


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
