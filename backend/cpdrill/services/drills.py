"""Drills: a timed queue of exercises, one attempt each (PLAN.md §6).

The drill starts its first item at once. Each item is an attempt in `drill` mode with a deadline
`minutes_each` after it starts; when the deadline passes the attempt ends as a timeout (checked
lazily, so a closed tab cannot stretch it). `next` moves on once the current attempt has ended,
`skip` gives it up first, and `end` gives it up and stops the drill early.

A due SRS exercise follows review rules (blank rewrite, shuffled choices) inside a drill too;
the others follow practice rules. The grade's time is still measured from "Start coding".

Exercises with an open attempt are not selected, so a drill never takes over work in progress.
If one was opened between selection and its turn, the drill adopts that attempt and gives it
the deadline.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from datetime import timedelta

from cpdrill.core.drill import DrillFilter, select_queue
from cpdrill.core.judge import Verdict
from cpdrill.db import attempts, drills, submissions
from cpdrill.db.database import Connection, Database
from cpdrill.db.drills import DrillRow, ItemRow
from cpdrill.services.attempts import DRILL, AttemptService
from cpdrill.services.catalog import Catalog, ExerciseNotFound
from cpdrill.services.clock import Clock, stamp
from cpdrill.services.stats import StatsService
from cpdrill.services.views import DrillItemStatus, DrillItemView, DrillRequest, DrillView


class DrillNotFound(Exception):
    pass


class DrillConflict(Exception):
    """The request does not fit the drill's current state."""


class NoMatchingExercises(Exception):
    pass


class DrillService:
    def __init__(
        self,
        db: Database,
        catalog: Catalog,
        attempts: AttemptService,
        stats: StatsService,
        clock: Clock,
        rng: Callable[[], random.Random] = random.Random,
    ) -> None:
        self._db = db
        self._catalog = catalog
        self._attempts = attempts
        self._stats = stats
        self._clock = clock
        self._rng = rng

    def start(self, request: DrillRequest) -> DrillView:
        with self._db.transaction() as conn:
            running = drills.active(conn)
            if running is not None:
                raise DrillConflict(f"drill {running.id} is still running; finish or end it first")
            drill_filter = DrillFilter(
                tracks=frozenset(request.tracks), tags=frozenset(request.tags)
            )
            queue = select_queue(
                self._stats.drill_candidates(conn), drill_filter, request.count, self._rng()
            )
            if not queue:
                raise NoMatchingExercises("no exercise without an open attempt matches the filter")
            drill_id = drills.insert(
                conn,
                tracks=[t.value for t in request.tracks],
                tags=list(request.tags),
                minutes_each=request.minutes_each,
                started_at=stamp(self._clock()),
                exercise_ids=queue,
            )
            drill = self._drill(conn, drill_id)
            self._start_item(conn, drill, drills.items(conn, drill_id)[0])
            return self._view(conn, drill)

    def active(self) -> DrillView | None:
        with self._db.transaction() as conn:
            drill = drills.active(conn)
            return None if drill is None else self._view(conn, drill)

    def get(self, drill_id: int) -> DrillView:
        with self._db.transaction() as conn:
            return self._view(conn, self._drill(conn, drill_id))

    def next(self, drill_id: int) -> DrillView:
        """Move on after the current attempt has ended (accepted, given up or timed out)."""
        with self._db.transaction() as conn:
            drill = self._running(conn, drill_id)
            current = self._current_attempt(conn, drill)
            if current is not None and current.ended_at is None:
                raise DrillConflict("the current exercise is still open; solve or skip it")
            self._advance(conn, drill)
            return self._view(conn, self._drill(conn, drill_id))

    def skip(self, drill_id: int) -> DrillView:
        """Give up the current exercise and move on."""
        with self._db.transaction() as conn:
            drill = self._running(conn, drill_id)
            self._give_up_current(conn, drill)
            self._advance(conn, drill)
            return self._view(conn, self._drill(conn, drill_id))

    def end(self, drill_id: int) -> DrillView:
        """Give up the current exercise and stop; remaining exercises are left untouched."""
        with self._db.transaction() as conn:
            drill = self._running(conn, drill_id)
            self._give_up_current(conn, drill)
            drills.end(conn, drill_id, stamp(self._clock()))
            return self._view(conn, self._drill(conn, drill_id))

    # --- helpers -------------------------------------------------------------------------------

    def _drill(self, conn: Connection, drill_id: int) -> DrillRow:
        drill = drills.get(conn, drill_id)
        if drill is None:
            raise DrillNotFound(f"drill {drill_id}")
        return drill

    def _running(self, conn: Connection, drill_id: int) -> DrillRow:
        drill = self._drill(conn, drill_id)
        if drill.ended_at is not None:
            raise DrillConflict(f"drill {drill_id} has ended")
        return drill

    def _current_attempt(self, conn: Connection, drill: DrillRow) -> attempts.AttemptRow | None:
        """The attempt of the last started item, with an overdue deadline applied."""
        started = [i.attempt_id for i in drills.items(conn, drill.id) if i.attempt_id is not None]
        row = attempts.get(conn, started[-1]) if started else None
        return None if row is None else self._attempts.expire_in(conn, row)

    def _give_up_current(self, conn: Connection, drill: DrillRow) -> None:
        row = self._current_attempt(conn, drill)
        if row is not None and row.ended_at is None:
            exercise = self._catalog.get(row.exercise_id)
            self._attempts.end_in(conn, row, exercise, "gave_up", stamp(self._clock()))

    def _advance(self, conn: Connection, drill: DrillRow) -> None:
        pending = [i for i in drills.items(conn, drill.id) if i.attempt_id is None]
        if pending:
            self._start_item(conn, drill, pending[0])
        else:
            drills.end(conn, drill.id, stamp(self._clock()))

    def _start_item(self, conn: Connection, drill: DrillRow, item: ItemRow) -> None:
        exercise = self._catalog.get(item.exercise_id)
        latest = attempts.latest(conn, exercise.id)
        if latest is not None and self._attempts.expire_in(conn, latest).ended_at is None:
            deadline = stamp(self._clock() + timedelta(minutes=drill.minutes_each))
            attempts.attach_to_drill(conn, latest.id, drill.id, deadline)
            attempt_id = latest.id
        else:
            row = self._attempts.open_in(
                conn, exercise, DRILL, drill_id=drill.id, minutes=drill.minutes_each
            )
            attempt_id = row.id
        drills.set_item_attempt(conn, drill.id, item.pos, attempt_id)

    def _view(self, conn: Connection, drill: DrillRow) -> DrillView:
        items = [self._item_view(conn, item) for item in drills.items(conn, drill.id)]
        started = [i.pos for i in items if i.attempt_id is not None]
        return DrillView(
            id=drill.id,
            tracks=drill.tracks,
            tags=drill.tags,
            minutes_each=drill.minutes_each,
            started_at=drill.started_at,
            ended_at=drill.ended_at,
            current=started[-1] if started and drill.ended_at is None else None,
            items=items,
            solved=sum(i.status == "solved" for i in items),
        )

    def _item_view(self, conn: Connection, item: ItemRow) -> DrillItemView:
        try:
            spec = self._catalog.get(item.exercise_id).spec
            title, track = spec.title, spec.track
        except ExerciseNotFound:
            spec, title, track = None, item.exercise_id, None
        row = None if item.attempt_id is None else attempts.get(conn, item.attempt_id)
        if row is not None and spec is not None:
            row = self._attempts.expire_in(conn, row)
        history = [] if row is None else submissions.for_attempt(conn, row.id)
        return DrillItemView(
            pos=item.pos,
            exercise_id=item.exercise_id,
            title=title,
            track=track,
            attempt_id=item.attempt_id,
            status=_item_status(row),
            started_at=None if row is None else row.started_at,
            deadline_at=None if row is None else row.deadline_at,
            elapsed_ms=None if row is None else row.elapsed_ms,
            verdicts=[Verdict(s.verdict) for s in history if s.kind == "submit"],
        )


def _item_status(row: attempts.AttemptRow | None) -> DrillItemStatus:
    if row is None:
        return "pending"
    if row.outcome == "ac":
        return "solved"
    if row.outcome == "gave_up":
        return "gave_up"
    if row.outcome == "timeout":
        return "timeout"
    return "locked" if row.unlocked_at is None else "active"
