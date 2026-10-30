"""Shared test helpers (importable because pytest puts tests/ on the path)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from cpdrill.core.config import Config, PathsConfig
from cpdrill.main import create_app

FIXTURES = Path(__file__).parent / "fixtures" / "exercises"


def write_exercise(root: Path, track: str, exercise_id: str, yaml_text: str) -> Path:
    """Create a minimal stdio exercise folder with the given exercise.yaml."""
    folder = root / track / exercise_id
    (folder / "tests" / "sample").mkdir(parents=True)
    (folder / "exercise.yaml").write_text(yaml_text, encoding="utf-8")
    for name in ("statement.md", "debrief.md", "solution.cpp"):
        (folder / name).write_text("x\n", encoding="utf-8")
    (folder / "tests" / "sample" / "01.in").write_text("1\n", encoding="utf-8")
    (folder / "tests" / "sample" / "01.out").write_text("1\n", encoding="utf-8")
    return folder


def make_client(root: Path, exercises: Path, frontend: Path | None = None) -> TestClient:
    """An API client on its own data directory (fresh database, fresh build cache)."""
    config = Config(root=root, paths=PathsConfig(exercises=exercises))
    return TestClient(create_app(config, frontend=frontend))


def call(client: TestClient, method: str, path: str, expect: int = 200, **body: Any) -> Any:
    response = client.request(method, path, json=body if body else None)
    assert response.status_code == expect, response.text
    return response.json() if response.content else None


def open_attempt(client: TestClient, exercise_id: str) -> int:
    """The id of an open attempt on an ungated exercise, starting one if needed."""
    current = call(client, "GET", f"/api/exercises/{exercise_id}/attempt")
    if current is None or current["ended_at"] is not None:
        current = call(client, "POST", f"/api/exercises/{exercise_id}/attempts", expect=201)
    return int(current["id"])
