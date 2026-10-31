from __future__ import annotations

import shutil
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from helpers import FIXTURES

from cpdrill.core.config import INSTALL_ROOT, Config
from cpdrill.core.exercise import Exercise
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.loader import load_exercise
from cpdrill.db.database import Database

REAL_DATA = (INSTALL_ROOT / "var").resolve()


@pytest.fixture(autouse=True, scope="session")
def _never_the_real_database() -> Iterator[None]:
    """Tests use throwaway data dirs; opening the repository's var/ database fails (CLAUDE.md)."""
    original = Database.__init__

    def guarded(self: Database, path: Path) -> None:
        if path.resolve().is_relative_to(REAL_DATA):
            raise RuntimeError(f"tests must not open {path}; use a tmp_path data dir")
        original(self, path)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Database, "__init__", guarded)
        yield


@pytest.fixture(scope="session")
def config(tmp_path_factory: pytest.TempPathFactory) -> Config:
    return Config(root=tmp_path_factory.mktemp("cpdrill-root"))


@pytest.fixture(scope="session")
def cpp(config: Config) -> CppLanguage:
    language = CppLanguage(
        config.cpp,
        shim_dir=config.shim_include_dir,
        cache_dir=config.cache_dir,
        cache_limit_bytes=config.judge.cache_limit_mb * 1024 * 1024,
    )
    if not language.status().available:
        pytest.skip("no working C++ compiler")
    return language


@pytest.fixture
def fixture_exercise() -> Callable[[str], Exercise]:
    """Load a fixture exercise by `<track>/<id>` (read-only)."""
    return lambda name: load_exercise(FIXTURES / name)


@pytest.fixture
def copied_exercise(tmp_path: Path) -> Callable[[str], Exercise]:
    """A writable copy of a fixture exercise inside tmp_path, keeping its track folder."""

    def copy(name: str) -> Exercise:
        target = tmp_path / "exercises" / name
        shutil.copytree(FIXTURES / name, target)
        return load_exercise(target)

    return copy
