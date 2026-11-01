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
UNREACHABLE_API = "http://127.0.0.1:9"
"""The discard port: an Anthropic client that was not given a mock transport fails locally."""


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


@pytest.fixture(autouse=True, scope="session")
def _never_the_real_api() -> Iterator[None]:
    """No test calls the Anthropic API: without a key the app has no reviewer (tests pass a
    fake one), and a client created anyway is pointed at a local port that refuses."""
    with pytest.MonkeyPatch.context() as patch:
        for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
            patch.delenv(name, raising=False)
        patch.setenv("ANTHROPIC_BASE_URL", UNREACHABLE_API)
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
