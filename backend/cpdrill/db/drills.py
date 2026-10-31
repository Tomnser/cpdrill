"""Drills and their queue of exercises."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class DrillRow:
    id: int
    tracks: list[str]
    tags: list[str]
    count: int
    minutes_each: int
    started_at: str
    ended_at: str | None


@dataclass(frozen=True)
class ItemRow:
    pos: int
    exercise_id: str
    attempt_id: int | None
    """None until the drill reaches this item."""


def insert(
    conn: sqlite3.Connection,
    *,
    tracks: list[str],
    tags: list[str],
    minutes_each: int,
    started_at: str,
    exercise_ids: list[str],
) -> int:
    cursor = conn.execute(
        "INSERT INTO drills (filter, count, minutes_each, started_at) VALUES (?, ?, ?, ?)",
        (json.dumps({"tracks": tracks, "tags": tags}), len(exercise_ids), minutes_each, started_at),
    )
    drill_id = cursor.lastrowid
    assert drill_id is not None
    conn.executemany(
        "INSERT INTO drill_items (drill_id, pos, exercise_id) VALUES (?, ?, ?)",
        [(drill_id, pos, exercise_id) for pos, exercise_id in enumerate(exercise_ids)],
    )
    return drill_id


def get(conn: sqlite3.Connection, drill_id: int) -> DrillRow | None:
    row = conn.execute("SELECT * FROM drills WHERE id = ?", (drill_id,)).fetchone()
    return None if row is None else _drill(row)


def active(conn: sqlite3.Connection) -> DrillRow | None:
    row = conn.execute(
        "SELECT * FROM drills WHERE ended_at IS NULL ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return None if row is None else _drill(row)


def items(conn: sqlite3.Connection, drill_id: int) -> list[ItemRow]:
    rows = conn.execute(
        "SELECT pos, exercise_id, attempt_id FROM drill_items WHERE drill_id = ? ORDER BY pos",
        (drill_id,),
    )
    return [ItemRow(**dict(row)) for row in rows]


def set_item_attempt(conn: sqlite3.Connection, drill_id: int, pos: int, attempt_id: int) -> None:
    conn.execute(
        "UPDATE drill_items SET attempt_id = ? WHERE drill_id = ? AND pos = ?",
        (attempt_id, drill_id, pos),
    )


def end(conn: sqlite3.Connection, drill_id: int, at: str) -> None:
    conn.execute("UPDATE drills SET ended_at = ? WHERE id = ? AND ended_at IS NULL", (at, drill_id))


def _drill(row: sqlite3.Row) -> DrillRow:
    spec = json.loads(row["filter"])
    return DrillRow(
        id=row["id"],
        tracks=spec["tracks"],
        tags=spec["tags"],
        count=row["count"],
        minutes_each=row["minutes_each"],
        started_at=row["started_at"],
        ended_at=row["ended_at"],
    )
