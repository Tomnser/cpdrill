"""SRS cards (one per exercise that has been graded) and the review log."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class CardRow:
    exercise_id: str
    ease: float
    interval_days: int
    reps: int
    lapses: int
    due: str
    """Local date, YYYY-MM-DD."""


def get(conn: sqlite3.Connection, exercise_id: str) -> CardRow | None:
    row = conn.execute("SELECT * FROM srs_cards WHERE exercise_id = ?", (exercise_id,)).fetchone()
    return None if row is None else CardRow(**dict(row))


def all_cards(conn: sqlite3.Connection) -> list[CardRow]:
    return [CardRow(**dict(row)) for row in conn.execute("SELECT * FROM srs_cards ORDER BY due")]


def save(conn: sqlite3.Connection, card: CardRow) -> None:
    conn.execute(
        "INSERT INTO srs_cards (exercise_id, ease, interval_days, reps, lapses, due)"
        " VALUES (:exercise_id, :ease, :interval_days, :reps, :lapses, :due)"
        " ON CONFLICT (exercise_id) DO UPDATE SET ease = excluded.ease,"
        " interval_days = excluded.interval_days, reps = excluded.reps,"
        " lapses = excluded.lapses, due = excluded.due",
        card.__dict__,
    )


def log(
    conn: sqlite3.Connection, card: CardRow, *, attempt_id: int, grade: str, reviewed_on: str
) -> None:
    conn.execute(
        "INSERT INTO srs_log"
        " (exercise_id, attempt_id, grade, reviewed_on, ease, interval_days, due)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            card.exercise_id,
            attempt_id,
            grade,
            reviewed_on,
            card.ease,
            card.interval_days,
            card.due,
        ),
    )
