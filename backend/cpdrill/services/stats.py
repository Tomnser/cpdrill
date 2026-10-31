"""Progress per exercise (list status, due flags, drill candidates) and the dashboard."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from cpdrill.core import stats
from cpdrill.core.drill import Candidate
from cpdrill.core.exercise import Exercise
from cpdrill.core.schema import Track
from cpdrill.db import srs as cards
from cpdrill.db import stats as queries
from cpdrill.db.database import Connection, Database
from cpdrill.db.stats import ProgressRow
from cpdrill.services.catalog import Catalog
from cpdrill.services.clock import Clock, local_date
from cpdrill.services.views import (
    DashboardView,
    DayCount,
    DueView,
    ExerciseStatus,
    ProgressCount,
    TechniqueTime,
)

UPCOMING_DAYS = 7


@dataclass(frozen=True)
class ExerciseProgress:
    rows: Mapping[str, ProgressRow]
    due_on: Mapping[str, date]
    """Due date of every SRS exercise whose review is due today or earlier."""

    def revealed(self, exercise_id: str) -> bool:
        row = self.rows.get(exercise_id)
        return row is not None and row.revealed

    def status(self, exercise_id: str) -> ExerciseStatus:
        row = self.rows.get(exercise_id)
        if row is None:
            return "new"
        return "solved" if row.solved else "attempted"

    def due(self, exercise_id: str) -> bool:
        return exercise_id in self.due_on

    def visible_tags(self, exercise: Exercise) -> frozenset[str]:
        """A disguised exercise's tags stay hidden until it is revealed."""
        spec = exercise.spec
        shown = spec.reveal_technique or self.revealed(exercise.id)
        return frozenset(spec.tags) if shown else frozenset()


class StatsService:
    def __init__(self, db: Database, catalog: Catalog, clock: Clock) -> None:
        self._db = db
        self._catalog = catalog
        self._clock = clock

    def progress(self) -> ExerciseProgress:
        with self._db.transaction() as conn:
            return self.progress_in(conn)

    def progress_in(self, conn: Connection) -> ExerciseProgress:
        today = local_date(self._clock())
        srs_ids = {e.id for e in self._catalog.refresh().all() if e.spec.srs}
        due_on = {
            card.exercise_id: date.fromisoformat(card.due)
            for card in cards.all_cards(conn)
            if card.exercise_id in srs_ids and date.fromisoformat(card.due) <= today
        }
        return ExerciseProgress(rows=queries.progress(conn), due_on=due_on)

    def drill_candidates(self, conn: Connection) -> list[Candidate]:
        """Every exercise except those with an open attempt, which a drill must not take over."""
        progress = self.progress_in(conn)
        return [
            Candidate(
                exercise_id=exercise.id,
                track=exercise.spec.track,
                tags=progress.visible_tags(exercise),
                due=progress.due(exercise.id),
                solved=progress.status(exercise.id) == "solved",
                last_practised=row.last_practised if row is not None else None,
            )
            for exercise in self._catalog.refresh().all()
            if (row := progress.rows.get(exercise.id)) is None or not row.open
        ]

    def dashboard(self) -> DashboardView:
        today = local_date(self._clock())
        exercises = {e.id: e for e in self._catalog.refresh().all()}
        with self._db.transaction() as conn:
            progress = self.progress_in(conn)
            all_cards = cards.all_cards(conn)
            solves = queries.solves(conn)
            correct, answered = queries.reasoning_accuracy(conn)

        upcoming: dict[date, int] = {today + timedelta(d): 0 for d in range(1, UPCOMING_DAYS + 1)}
        for card in all_cards:
            due = date.fromisoformat(card.due)
            exercise = exercises.get(card.exercise_id)
            if due in upcoming and exercise is not None and exercise.spec.srs:
                upcoming[due] += 1

        times: dict[str, list[int]] = defaultdict(list)
        for solve in solves:
            exercise = exercises.get(solve.exercise_id)
            if exercise is not None and solve.elapsed_ms is not None:
                times[exercise.spec.technique].append(solve.elapsed_ms)

        return DashboardView(
            today=today.isoformat(),
            due=[
                DueView(
                    exercise_id=exercise_id,
                    title=exercises[exercise_id].spec.title,
                    track=exercises[exercise_id].spec.track,
                    due=due.isoformat(),
                )
                for exercise_id, due in sorted(progress.due_on.items(), key=lambda kv: kv[1])
                if exercise_id in exercises
            ],
            upcoming=[DayCount(date=d.isoformat(), count=n) for d, n in upcoming.items()],
            tracks=_counts(
                ((e, [e.spec.track.value]) for e in exercises.values()),
                progress,
                order=[t.value for t in Track],
            ),
            tags=_counts(
                ((e, sorted(progress.visible_tags(e))) for e in exercises.values()), progress
            ),
            streak_days=stats.streak((local_date(s.ended_at) for s in solves), today),
            techniques=[
                TechniqueTime(technique=name, solves=len(values), median_ms=median)
                for name, values in sorted(times.items())
                if (median := stats.median_ms(values)) is not None
            ],
            reasoning_correct=correct,
            reasoning_answered=answered,
        )


def _counts(
    groups: Iterable[tuple[Exercise, list[str]]],
    progress: ExerciseProgress,
    order: list[str] | None = None,
) -> list[ProgressCount]:
    """Progress per group name; `order` fixes the order and lists empty groups too."""
    totals: dict[str, list[int]] = {name: [0, 0, 0] for name in order or []}
    for exercise, names in groups:
        status = progress.status(exercise.id)
        for name in names:
            total = totals.setdefault(name, [0, 0, 0])
            total[0] += 1
            total[1] += status != "new"
            total[2] += status == "solved"
    names = order if order is not None else sorted(totals)
    return [
        ProgressCount(name=n, total=totals[n][0], attempted=totals[n][1], solved=totals[n][2])
        for n in names
    ]
