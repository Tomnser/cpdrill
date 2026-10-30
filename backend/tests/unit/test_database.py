from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from cpdrill.db import attempts, drafts
from cpdrill.db.database import Database, pending_migrations


def make(tmp_path: Path) -> Database:
    return Database(tmp_path / "var" / "test.db")


def test_migrations_apply_once(tmp_path: Path) -> None:
    make(tmp_path)
    latest = pending_migrations(0)[-1][0]
    db = make(tmp_path)  # reopening must not re-run anything
    with db.transaction() as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == latest
    assert pending_migrations(latest) == []


def new_attempt(conn: sqlite3.Connection, exercise_id: str = "ex") -> attempts.AttemptRow:
    return attempts.insert(
        conn,
        exercise_id=exercise_id,
        mode="practice",
        started_at="2026-01-01T00:00:00+00:00",
        unlocked_at=None,
        choice_order=[[1, 0], []],
    )


def test_only_one_open_attempt_per_exercise(tmp_path: Path) -> None:
    db = make(tmp_path)
    with db.transaction() as conn:
        first = new_attempt(conn)
        assert first.choice_order == [[1, 0], []]
        new_attempt(conn, "other")
    with pytest.raises(sqlite3.IntegrityError), db.transaction() as conn:
        new_attempt(conn)
    with db.transaction() as conn:
        attempts.end(conn, first.id, "gave_up", "2026-01-01T00:05:00+00:00")
        second = new_attempt(conn)
        assert attempts.latest(conn, "ex") == second
        assert attempts.revealed_exercise_ids(conn) == {"ex"}


def test_failed_transaction_rolls_back(tmp_path: Path) -> None:
    db = make(tmp_path)
    with pytest.raises(RuntimeError), db.transaction() as conn:
        new_attempt(conn)
        raise RuntimeError
    with db.transaction() as conn:
        assert attempts.latest(conn, "ex") is None


def test_drafts_upsert(tmp_path: Path) -> None:
    db = make(tmp_path)
    with db.transaction() as conn:
        row = new_attempt(conn)
        assert drafts.get(conn, row.id) is None
        drafts.save(conn, row.id, "a", "t1")
        drafts.save(conn, row.id, "b", "t2")
        assert drafts.get(conn, row.id) == drafts.DraftRow(code="b", updated_at="t2")
