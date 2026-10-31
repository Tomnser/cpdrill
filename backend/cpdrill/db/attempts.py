"""Attempts, reasoning answers and hint unlocks."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Literal

Outcome = Literal["ac", "gave_up", "timeout"]


@dataclass(frozen=True)
class AttemptRow:
    id: int
    exercise_id: str
    mode: str
    drill_id: int | None
    started_at: str
    unlocked_at: str | None
    deadline_at: str | None
    ended_at: str | None
    outcome: Outcome | None
    elapsed_ms: int | None
    grade: str | None
    blank_rewrite: bool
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
    blank_rewrite: bool = False,
    drill_id: int | None = None,
    deadline_at: str | None = None,
) -> AttemptRow:
    cursor = conn.execute(
        "INSERT INTO attempts (exercise_id, mode, blank_rewrite, drill_id, started_at,"
        " unlocked_at, deadline_at, choice_order) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            exercise_id,
            mode,
            int(blank_rewrite),
            drill_id,
            started_at,
            unlocked_at,
            deadline_at,
            json.dumps(choice_order),
        ),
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


def open_with_blank_rewrite(conn: sqlite3.Connection) -> list[AttemptRow]:
    """Open attempts under review rules, oldest first (their deadlines may have passed)."""
    rows = conn.execute(
        "SELECT * FROM attempts WHERE ended_at IS NULL AND blank_rewrite = 1 ORDER BY id"
    )
    return [_attempt(row) for row in rows]


def set_unlocked(conn: sqlite3.Connection, attempt_id: int, at: str) -> None:
    conn.execute(
        "UPDATE attempts SET unlocked_at = ? WHERE id = ? AND unlocked_at IS NULL", (at, attempt_id)
    )


def end(
    conn: sqlite3.Connection,
    attempt_id: int,
    outcome: Outcome,
    at: str,
    elapsed_ms: int | None = None,
) -> bool:
    """Finish an open attempt; False if it had already ended."""
    cursor = conn.execute(
        "UPDATE attempts SET ended_at = ?, outcome = ?, elapsed_ms = ?"
        " WHERE id = ? AND ended_at IS NULL",
        (at, outcome, elapsed_ms, attempt_id),
    )
    return cursor.rowcount == 1


def attach_to_drill(
    conn: sqlite3.Connection, attempt_id: int, drill_id: int, deadline_at: str
) -> None:
    conn.execute(
        "UPDATE attempts SET drill_id = ?, deadline_at = ? WHERE id = ? AND ended_at IS NULL",
        (drill_id, deadline_at, attempt_id),
    )


def set_grade(conn: sqlite3.Connection, attempt_id: int, grade: str) -> None:
    conn.execute("UPDATE attempts SET grade = ? WHERE id = ?", (grade, attempt_id))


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
        drill_id=row["drill_id"],
        started_at=row["started_at"],
        unlocked_at=row["unlocked_at"],
        deadline_at=row["deadline_at"],
        ended_at=row["ended_at"],
        outcome=row["outcome"],
        elapsed_ms=row["elapsed_ms"],
        grade=row["grade"],
        blank_rewrite=bool(row["blank_rewrite"]),
        choice_order=json.loads(row["choice_order"]),
    )


def _lastrowid(cursor: sqlite3.Cursor) -> int:
    assert cursor.lastrowid is not None
    return cursor.lastrowid
