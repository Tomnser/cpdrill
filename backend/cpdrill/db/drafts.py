"""Autosaved editor content, one draft per attempt."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class DraftRow:
    code: str
    updated_at: str


def save(conn: sqlite3.Connection, attempt_id: int, code: str, at: str) -> None:
    conn.execute(
        "INSERT INTO drafts (attempt_id, code, updated_at) VALUES (?, ?, ?)"
        " ON CONFLICT (attempt_id)"
        " DO UPDATE SET code = excluded.code, updated_at = excluded.updated_at",
        (attempt_id, code, at),
    )


def get(conn: sqlite3.Connection, attempt_id: int) -> DraftRow | None:
    row = conn.execute(
        "SELECT code, updated_at FROM drafts WHERE attempt_id = ?", (attempt_id,)
    ).fetchone()
    return None if row is None else DraftRow(code=row["code"], updated_at=row["updated_at"])
