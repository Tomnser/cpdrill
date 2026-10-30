"""Attempts, reasoning answers and hint unlocks."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Literal

Outcome = Literal["ac", "gave_up"]


@dataclass(frozen=True)
class AttemptRow:
    id: int
    exercise_id: str
    mode: str
    started_at: str
    unlocked_at: str | None
    ended_at: str | None
    outcome: Outcome | None
    choice_order: list[list[int]]


@dataclass(frozen=True)
class AnswerRow:
    question: int
    choice: int | None
    correct: bool | None
    text: str | None
    answered_at: str


def insert(
    conn: sqlite3.Connection,
    *,
    exercise_id: str,
    mode: str,
    started_at: str,
    unlocked_at: str | None,
    choice_order: list[list[int]],
) -> AttemptRow:
    cursor = conn.execute(
        "INSERT INTO attempts (exercise_id, mode, started_at, unlocked_at, choice_order)"
        " VALUES (?, ?, ?, ?, ?)",
        (exercise_id, mode, started_at, unlocked_at, json.dumps(choice_order)),
    )
    row = get(conn, _lastrowid(cursor))
    assert row is not None
    return row


def get(conn: sqlite3.Connection, attempt_id: int) -> AttemptRow | None:
    row = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
    return _attempt(row) if row is not None else None


def latest(conn: sqlite3.Connection, exercise_id: str) -> AttemptRow | None:
    row = conn.execute(
        "SELECT * FROM attempts WHERE exercise_id = ? ORDER BY id DESC LIMIT 1", (exercise_id,)
    ).fetchone()
    return _attempt(row) if row is not None else None


def set_unlocked(conn: sqlite3.Connection, attempt_id: int, at: str) -> None:
    conn.execute(
        "UPDATE attempts SET unlocked_at = ? WHERE id = ? AND unlocked_at IS NULL", (at, attempt_id)
    )


def end(conn: sqlite3.Connection, attempt_id: int, outcome: Outcome, at: str) -> None:
    conn.execute(
        "UPDATE attempts SET ended_at = ?, outcome = ? WHERE id = ? AND ended_at IS NULL",
        (at, outcome, attempt_id),
    )


def revealed_exercise_ids(conn: sqlite3.Connection) -> set[str]:
    """Exercises with a finished attempt: their disguised technique may be shown."""
    rows = conn.execute("SELECT DISTINCT exercise_id FROM attempts WHERE ended_at IS NOT NULL")
    return {str(row["exercise_id"]) for row in rows}


def answers(conn: sqlite3.Connection, attempt_id: int) -> list[AnswerRow]:
    rows = conn.execute(
        "SELECT * FROM reasoning_answers WHERE attempt_id = ? ORDER BY question", (attempt_id,)
    )
    return [
        AnswerRow(
            question=row["question"],
            choice=row["choice"],
            correct=None if row["correct"] is None else bool(row["correct"]),
            text=row["text"],
            answered_at=row["answered_at"],
        )
        for row in rows
    ]


def save_answer(
    conn: sqlite3.Connection,
    attempt_id: int,
    *,
    question: int,
    choice: int | None,
    correct: bool | None,
    text: str | None,
    at: str,
) -> None:
    conn.execute(
        "INSERT INTO reasoning_answers (attempt_id, question, choice, correct, text, answered_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (attempt_id, question, choice, None if correct is None else int(correct), text, at),
    )


def unlocked_hints(conn: sqlite3.Connection, attempt_id: int) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM hint_unlocks WHERE attempt_id = ?", (attempt_id,)
    ).fetchone()
    return int(row[0])


def unlock_hint(conn: sqlite3.Connection, attempt_id: int, hint: int, at: str) -> None:
    conn.execute(
        "INSERT INTO hint_unlocks (attempt_id, hint, unlocked_at) VALUES (?, ?, ?)",
        (attempt_id, hint, at),
    )


def _attempt(row: sqlite3.Row) -> AttemptRow:
    return AttemptRow(
        id=row["id"],
        exercise_id=row["exercise_id"],
        mode=row["mode"],
        started_at=row["started_at"],
        unlocked_at=row["unlocked_at"],
        ended_at=row["ended_at"],
        outcome=row["outcome"],
        choice_order=json.loads(row["choice_order"]),
    )


def _lastrowid(cursor: sqlite3.Cursor) -> int:
    assert cursor.lastrowid is not None
    return cursor.lastrowid
