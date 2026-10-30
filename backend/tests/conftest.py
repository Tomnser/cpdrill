from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from helpers import FIXTURES

from cpdrill.core.config import Config
from cpdrill.core.exercise import Exercise
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.loader import load_exercise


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
