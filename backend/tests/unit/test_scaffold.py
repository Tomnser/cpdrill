from __future__ import annotations

from pathlib import Path

import pytest

from cpdrill.core.loader import load_exercise
from cpdrill.core.scaffold import PLACEHOLDER_MARKER, ScaffoldError, create_exercise
from cpdrill.core.schema import Kind


@pytest.mark.parametrize("kind", list(Kind))
def test_scaffold_loads_and_is_marked(tmp_path: Path, kind: Kind) -> None:
    folder = create_exercise(tmp_path, "stl", "new-thing", kind)
    exercise = load_exercise(folder)
    assert exercise.spec.kind is kind
    assert exercise.spec.stress is not None
    assert PLACEHOLDER_MARKER in (folder / "exercise.yaml").read_text(encoding="utf-8")
    assert (folder / "harness.cpp").exists() is (kind is Kind.FUNCTION)


@pytest.mark.parametrize(
    ("track", "exercise_id", "message"),
    [("geometry", "x", "unknown track"), ("stl", "Bad_Name", "lowercase")],
)
def test_scaffold_rejects_bad_targets(
    tmp_path: Path, track: str, exercise_id: str, message: str
) -> None:
    with pytest.raises(ScaffoldError, match=message):
        create_exercise(tmp_path, track, exercise_id, Kind.STDIO)


def test_scaffold_never_overwrites(tmp_path: Path) -> None:
    create_exercise(tmp_path, "stl", "x", Kind.STDIO)
    with pytest.raises(ScaffoldError, match="already exists"):
        create_exercise(tmp_path, "stl", "x", Kind.STDIO)
