"""Personal test cases per exercise: found by stress testing or written by hand."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Literal

Source = Literal["stress", "manual"]


@dataclass(frozen=True)
class CustomTestRow:
    id: int
    exercise_id: str
    input: bytes
    expected: bytes
    source: Source
    seed: int | None
    created_at: str


def insert(
    conn: sqlite3.Connection,
    *,
    exercise_id: str,
    input: bytes,
    expected: bytes,
    source: Source,
    seed: int | None,
    at: str,
) -> CustomTestRow:
    cursor = conn.execute(
        "INSERT INTO custom_tests (exercise_id, input, expected, source, seed, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (exercise_id, input, expected, source, seed, at),
    )
    assert cursor.lastrowid is not None
    row = get(conn, cursor.lastrowid)
    assert row is not None
    return row


def get(conn: sqlite3.Connection, test_id: int) -> CustomTestRow | None:
    row = conn.execute("SELECT * FROM custom_tests WHERE id = ?", (test_id,)).fetchone()
    return None if row is None else CustomTestRow(**dict(row))


def for_exercise(conn: sqlite3.Connection, exercise_id: str) -> list[CustomTestRow]:
    rows = conn.execute(
        "SELECT * FROM custom_tests WHERE exercise_id = ? ORDER BY id", (exercise_id,)
    )
    return [CustomTestRow(**dict(row)) for row in rows]


def find(
    conn: sqlite3.Connection, exercise_id: str, input: bytes, expected: bytes
) -> CustomTestRow | None:
    row = conn.execute(
        "SELECT * FROM custom_tests WHERE exercise_id = ? AND input = ? AND expected = ?"
        " ORDER BY id LIMIT 1",
        (exercise_id, input, expected),
    ).fetchone()
    return None if row is None else CustomTestRow(**dict(row))


def delete(conn: sqlite3.Connection, test_id: int) -> bool:
    return conn.execute("DELETE FROM custom_tests WHERE id = ?", (test_id,)).rowcount == 1
