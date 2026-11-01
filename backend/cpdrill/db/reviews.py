"""Stored AI reviews, one per (submission, mode) request."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Literal

Mode = Literal["socratic", "full"]


@dataclass(frozen=True)
class ReviewRow:
    id: int
    attempt_id: int
    submission_id: int
    mode: Mode
    model: str
    response: str
    created_at: str


def insert(
    conn: sqlite3.Connection,
    *,
    attempt_id: int,
    submission_id: int,
    mode: Mode,
    model: str,
    response: str,
    at: str,
) -> ReviewRow:
    cursor = conn.execute(
        "INSERT INTO ai_reviews (attempt_id, submission_id, mode, model, response, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (attempt_id, submission_id, mode, model, response, at),
    )
    assert cursor.lastrowid is not None
    row = conn.execute("SELECT * FROM ai_reviews WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return ReviewRow(**dict(row))


def for_attempt(conn: sqlite3.Connection, attempt_id: int) -> list[ReviewRow]:
    rows = conn.execute("SELECT * FROM ai_reviews WHERE attempt_id = ? ORDER BY id", (attempt_id,))
    return [ReviewRow(**dict(row)) for row in rows]


def socratic_count(conn: sqlite3.Connection, attempt_id: int) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM ai_reviews WHERE attempt_id = ? AND mode = 'socratic'", (attempt_id,)
    ).fetchone()
    return int(row[0])


def find(conn: sqlite3.Connection, submission_id: int, mode: Mode) -> ReviewRow | None:
    row = conn.execute(
        "SELECT * FROM ai_reviews WHERE submission_id = ? AND mode = ? ORDER BY id LIMIT 1",
        (submission_id, mode),
    ).fetchone()
    return None if row is None else ReviewRow(**dict(row))
