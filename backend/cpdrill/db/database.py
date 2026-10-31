"""SQLite access: one short-lived connection per unit of work, schema kept current by migrations.

This package is the only code that imports sqlite3. Migrations are `migrations/NNNN_name.sql`,
applied in order and tracked with `PRAGMA user_version`.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

Connection = sqlite3.Connection
"""Re-exported so that services can annotate a unit of work without importing sqlite3."""

MIGRATIONS = Path(__file__).parent / "migrations"
_MIGRATION_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


class Database:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Commit on success, roll back on any exception."""
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _migrate(self) -> None:
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            # Off while migrating, so that rebuilding a table (create, copy, drop, rename) does
            # not cascade the drop; the result is checked before committing instead.
            conn.execute("PRAGMA foreign_keys = OFF")
            current = conn.execute("PRAGMA user_version").fetchone()[0]
            for version, script in pending_migrations(current):
                # executescript commits first; the version bump runs inside the same transaction.
                conn.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {version};")
                violations = conn.execute("PRAGMA foreign_key_check").fetchall()
                if violations:
                    conn.rollback()
                    raise RuntimeError(f"migration {version} breaks foreign keys: {violations}")
                conn.commit()
        finally:
            conn.close()


def pending_migrations(current: int) -> list[tuple[int, str]]:
    found = []
    for path in sorted(MIGRATIONS.glob("*.sql")):
        match = _MIGRATION_NAME.match(path.name)
        if match is None:
            raise RuntimeError(f"badly named migration {path.name}")
        version = int(match[1])
        if version > current:
            found.append((version, path.read_text(encoding="utf-8")))
    return found
