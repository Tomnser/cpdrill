"""Template library entries, each with a numbered version history."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class VersionRow:
    entry_id: int
    section: str
    name: str
    version: int
    code: str
    exercise_id: str
    attempt_id: int | None
    created_at: str


def add_version(
    conn: sqlite3.Connection,
    *,
    section: str,
    name: str,
    code: str,
    exercise_id: str,
    attempt_id: int | None,
    at: str,
) -> VersionRow:
    """Append a version to the entry, creating the entry on its first save."""
    conn.execute(
        "INSERT INTO library_entries (section, name) VALUES (?, ?)"
        " ON CONFLICT (section, name) DO NOTHING",
        (section, name),
    )
    entry_id = conn.execute(
        "SELECT id FROM library_entries WHERE section = ? AND name = ?", (section, name)
    ).fetchone()[0]
    version = conn.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 FROM library_versions WHERE entry_id = ?",
        (entry_id,),
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO library_versions"
        " (entry_id, version, code, exercise_id, attempt_id, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (entry_id, version, code, exercise_id, attempt_id, at),
    )
    return VersionRow(entry_id, section, name, version, code, exercise_id, attempt_id, at)


def latest_version(conn: sqlite3.Connection, section: str, name: str) -> VersionRow | None:
    row = conn.execute(
        f"{_SELECT} WHERE e.section = ? AND e.name = ? ORDER BY v.version DESC LIMIT 1",
        (section, name),
    ).fetchone()
    return None if row is None else VersionRow(**dict(row))


def versions(conn: sqlite3.Connection, section: str, name: str) -> list[VersionRow]:
    rows = conn.execute(
        f"{_SELECT} WHERE e.section = ? AND e.name = ? ORDER BY v.version", (section, name)
    )
    return [VersionRow(**dict(row)) for row in rows]


def all_versions(conn: sqlite3.Connection) -> list[VersionRow]:
    """Every version of every entry, by section, name and version."""
    rows = conn.execute(f"{_SELECT} ORDER BY e.section, e.name, v.version")
    return [VersionRow(**dict(row)) for row in rows]


_SELECT = (
    "SELECT v.entry_id, e.section, e.name, v.version, v.code, v.exercise_id, v.attempt_id,"
    " v.created_at FROM library_versions v JOIN library_entries e ON e.id = v.entry_id"
)
