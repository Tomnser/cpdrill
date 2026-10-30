"""Every Run / Submit / sanitizer re-run, with the code that was judged."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class SubmissionRow:
    id: int
    attempt_id: int
    kind: str
    language: str
    code: str
    verdict: str
    compiler: str
    created_at: str


def insert(
    conn: sqlite3.Connection,
    *,
    attempt_id: int,
    kind: str,
    language: str,
    code: str,
    verdict: str,
    compiler: str,
    at: str,
) -> None:
    conn.execute(
        "INSERT INTO submissions (attempt_id, kind, language, code, verdict, compiler, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (attempt_id, kind, language, code, verdict, compiler, at),
    )


def for_attempt(conn: sqlite3.Connection, attempt_id: int) -> list[SubmissionRow]:
    rows = conn.execute("SELECT * FROM submissions WHERE attempt_id = ? ORDER BY id", (attempt_id,))
    return [SubmissionRow(**dict(row)) for row in rows]
