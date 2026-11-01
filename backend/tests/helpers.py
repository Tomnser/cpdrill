"""Shared test helpers (importable because pytest puts tests/ on the path)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from cpdrill.core.config import Config, PathsConfig
from cpdrill.core.review import Reviewer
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


class FakeClock:
    """A settable clock. It starts at local noon, so local dates do not depend on the time zone."""

    def __init__(self, start: datetime | None = None) -> None:
        self.now = start if start is not None else datetime(2026, 3, 2, 12, 0).astimezone()

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now += timedelta(**delta)


def inline(work: Callable[[], None]) -> None:
    """Runs a stress job to completion inside the request that starts it."""
    work()


def make_client(
    root: Path,
    exercises: Path,
    frontend: Path | None = None,
    clock: FakeClock | None = None,
    background: Callable[[Callable[[], None]], None] = inline,
    reviewer: Reviewer | None = None,
) -> TestClient:
    """An API client on its own data directory (fresh database, fresh build cache).

    Stress jobs run inline by default, so a test sees them finished without waiting. AI review
    is off unless a (fake) `reviewer` is passed: the session clears ANTHROPIC_API_KEY.
    """
    config = Config(root=root, paths=PathsConfig(exercises=exercises))
    options: dict[str, Any] = {"frontend": frontend, "background": background, "reviewer": reviewer}
    if clock is not None:
        options["clock"] = clock
    return TestClient(create_app(config, **options))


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
