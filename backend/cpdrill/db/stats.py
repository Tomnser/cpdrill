"""Aggregate queries for progress, the dashboard and drill selection."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressRow:
    exercise_id: str
    attempts: int
    solved: bool
    """At least one attempt ended with AC."""
    revealed: bool
    """At least one attempt has ended (AC, give-up or timeout)."""
    open: bool
    last_practised: str
    """Start time of the latest attempt."""


@dataclass(frozen=True)
class SolveRow:
    exercise_id: str
    ended_at: str
    elapsed_ms: int | None


def progress(conn: sqlite3.Connection) -> dict[str, ProgressRow]:
    rows = conn.execute(
        "SELECT exercise_id, COUNT(*) AS attempts,"
        " MAX(outcome = 'ac') AS solved,"
        " MAX(ended_at IS NOT NULL) AS revealed,"
        " MAX(ended_at IS NULL) AS open,"
        " MAX(started_at) AS last_practised"
        " FROM attempts GROUP BY exercise_id"
    )
    return {
        row["exercise_id"]: ProgressRow(
            exercise_id=row["exercise_id"],
            attempts=row["attempts"],
            solved=bool(row["solved"]),
            revealed=bool(row["revealed"]),
            open=bool(row["open"]),
            last_practised=row["last_practised"],
        )
        for row in rows
    }


def solves(conn: sqlite3.Connection) -> list[SolveRow]:
    """Every accepted attempt, oldest first."""
    rows = conn.execute(
        "SELECT exercise_id, ended_at, elapsed_ms FROM attempts WHERE outcome = 'ac' ORDER BY id"
    )
    return [SolveRow(**dict(row)) for row in rows]


def reasoning_accuracy(conn: sqlite3.Connection) -> tuple[int, int]:
    """(correct, answered) over every multiple-choice answer ever committed."""
    row = conn.execute(
        "SELECT COALESCE(SUM(correct), 0), COUNT(*) FROM reasoning_answers"
        " WHERE correct IS NOT NULL"
    ).fetchone()
    return int(row[0]), int(row[1])
