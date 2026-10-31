from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from cpdrill.core.config import INSTALL_ROOT
from cpdrill.db import attempts, drafts, stats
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
        progress = stats.progress(conn)
        assert (progress["ex"].revealed, progress["ex"].open, progress["other"].revealed) == (
            True,
            True,
            False,
        )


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


def test_attempts_rebuild_keeps_history(tmp_path: Path) -> None:
    """Migration 0002 rebuilds `attempts`; rows that reference it must survive the drop."""
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    first = pending_migrations(0)[0]
    conn.executescript(f"{first[1]}\nPRAGMA user_version = {first[0]};")
    conn.executescript(
        "INSERT INTO attempts (id, exercise_id, mode, started_at, unlocked_at, ended_at, outcome,"
        " choice_order) VALUES (1, 'ex', 'practice', '2026-01-01T10:00:00.000+00:00',"
        " '2026-01-01T10:00:30.000+00:00', '2026-01-01T10:05:30.250+00:00', 'ac', '[]');"
        "INSERT INTO attempts (id, exercise_id, mode, started_at, choice_order)"
        " VALUES (2, 'other', 'review', 't', '[]');"
        "INSERT INTO reasoning_answers VALUES (1, 0, 1, 1, NULL, 't');"
        "INSERT INTO submissions VALUES (7, 1, 'submit', 'cpp', 'code', 'AC', 'g++', 't');"
        "INSERT INTO drafts VALUES (1, 'draft', 't');"
    )
    conn.close()

    db = Database(path)
    with db.transaction() as conn:
        row = attempts.get(conn, 1)
        assert row is not None
        assert (row.outcome, row.elapsed_ms, row.grade, row.drill_id) == ("ac", 300_250, None, None)
        review = attempts.get(conn, 2)
        assert review is not None
        assert (row.blank_rewrite, review.blank_rewrite) == (False, True)
        assert len(attempts.answers(conn, 1)) == 1
        assert conn.execute("SELECT COUNT(*) FROM submissions").fetchone()[0] == 1
        assert drafts.get(conn, 1) is not None
    # Foreign keys still point at the rebuilt table.
    with pytest.raises(sqlite3.IntegrityError), db.transaction() as conn:
        drafts.save(conn, 99, "x", "t")


def test_timeout_outcome_and_grade(tmp_path: Path) -> None:
    db = make(tmp_path)
    with db.transaction() as conn:
        row = new_attempt(conn)
        assert attempts.end(conn, row.id, "timeout", "2026-01-01T00:15:00+00:00", 900_000)
        assert not attempts.end(conn, row.id, "ac", "2026-01-01T00:16:00+00:00")
        attempts.set_grade(conn, row.id, "again")
        ended = attempts.get(conn, row.id)
        assert ended is not None
        assert (ended.outcome, ended.elapsed_ms, ended.grade) == ("timeout", 900_000, "again")
    with pytest.raises(sqlite3.IntegrityError), db.transaction() as conn:
        attempts.set_grade(conn, row.id, "perfect")


def test_tests_cannot_open_the_real_database() -> None:
    with pytest.raises(RuntimeError, match="must not open"):
        Database(INSTALL_ROOT / "var" / "cpdrill.db")
