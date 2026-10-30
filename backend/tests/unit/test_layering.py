"""Architecture rules from CLAUDE.md, enforced on the source tree."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from cpdrill.core.config import load_config
from cpdrill.core.loader import discover

PACKAGE = Path(__file__).parents[2] / "cpdrill"
CORE_FORBIDDEN = ("fastapi", "starlette", "cpdrill.db", "cpdrill.api", "cpdrill.services")
DB_FORBIDDEN = ("fastapi", "starlette", "cpdrill.api", "cpdrill.services")
API_FORBIDDEN = ("sqlite3", "cpdrill.db")


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


@pytest.mark.parametrize("path", sorted((PACKAGE / "core").rglob("*.py")), ids=lambda p: p.name)
def test_core_has_no_web_or_persistence_imports(path: Path) -> None:
    bad = {m for m in imported_modules(path) if m.startswith(CORE_FORBIDDEN)}
    assert not bad, f"{path.relative_to(PACKAGE)} imports {bad}"


@pytest.mark.parametrize("path", sorted((PACKAGE / "db").rglob("*.py")), ids=lambda p: p.name)
def test_db_is_below_services(path: Path) -> None:
    bad = {m for m in imported_modules(path) if m.startswith(DB_FORBIDDEN)}
    assert not bad, f"{path.relative_to(PACKAGE)} imports {bad}"


@pytest.mark.parametrize("path", sorted((PACKAGE / "api").rglob("*.py")), ids=lambda p: p.name)
def test_api_does_not_touch_persistence(path: Path) -> None:
    bad = {m for m in imported_modules(path) if m.startswith(API_FORBIDDEN)}
    assert not bad, f"{path.relative_to(PACKAGE)} imports {bad}"


def test_only_db_imports_sqlite() -> None:
    offenders = [
        path.relative_to(PACKAGE)
        for path in PACKAGE.rglob("*.py")
        if "sqlite3" in imported_modules(path) and path.parent.name != "db"
    ]
    assert offenders == []


def test_no_exercise_specific_logic_in_code() -> None:
    ids = {exercise.id for exercise in discover(load_config().exercises_dir).all()}
    assert ids, "expected seed exercises to exist"
    offenders = [
        (path.relative_to(PACKAGE), exercise_id)
        for path in PACKAGE.rglob("*")
        if path.is_file() and path.suffix in {".py", ".md", ".sql"}
        for exercise_id in ids
        if exercise_id in path.read_text(encoding="utf-8")
    ]
    assert not offenders
