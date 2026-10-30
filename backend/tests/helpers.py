"""Shared test helpers (importable because pytest puts tests/ on the path)."""

from __future__ import annotations

from pathlib import Path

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
