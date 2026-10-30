from __future__ import annotations

from pathlib import Path

import pytest
from helpers import FIXTURES, write_exercise

from cpdrill.core.loader import ExerciseLoadError, discover, load_exercise
from cpdrill.core.schema import Track

MINIMAL = "title: T\ntechnique: X\n"


def test_id_and_track_come_from_folders(tmp_path: Path) -> None:
    exercise = load_exercise(write_exercise(tmp_path, "stl", "my-ex", MINIMAL))
    assert exercise.id == "my-ex"
    assert exercise.spec.track is Track.STL


def test_explicit_id_must_match_folder(tmp_path: Path) -> None:
    folder = write_exercise(tmp_path, "stl", "my-ex", MINIMAL + "id: other\n")
    with pytest.raises(ExerciseLoadError, match="does not match folder"):
        load_exercise(folder)


def test_parent_folder_must_be_a_track(tmp_path: Path) -> None:
    with pytest.raises(ExerciseLoadError, match="not a track"):
        load_exercise(write_exercise(tmp_path, "geometry", "ex", MINIMAL))


def test_schema_errors_name_the_field(tmp_path: Path) -> None:
    folder = write_exercise(tmp_path, "stl", "ex", MINIMAL + "difficulty: 9\n")
    with pytest.raises(ExerciseLoadError, match="difficulty"):
        load_exercise(folder)


def test_missing_referenced_files_are_listed(tmp_path: Path) -> None:
    folder = write_exercise(tmp_path, "stl", "ex", MINIMAL + "checker: custom\nstress: {}\n")
    with pytest.raises(ExerciseLoadError, match=r"checker\.py, gen\.py, brute\.cpp"):
        load_exercise(folder)


def test_function_kind_needs_harness_and_starter(tmp_path: Path) -> None:
    yaml_text = MINIMAL + "kind: function\nfunction: {signature: 'int f()'}\n"
    with pytest.raises(ExerciseLoadError, match=r"harness\.cpp, starter\.cpp"):
        load_exercise(write_exercise(tmp_path, "basics", "ex", yaml_text))


def test_sample_tests_are_required(tmp_path: Path) -> None:
    folder = write_exercise(tmp_path, "stl", "ex", MINIMAL)
    for path in (folder / "tests" / "sample").iterdir():
        path.unlink()
    with pytest.raises(ExerciseLoadError, match=r"no \.in files"):
        load_exercise(folder)


def test_discover_collects_errors_and_duplicates(tmp_path: Path) -> None:
    write_exercise(tmp_path, "stl", "good", MINIMAL)
    write_exercise(tmp_path, "algorithms", "good", MINIMAL)
    write_exercise(tmp_path, "basics", "broken", "title: T\n")
    registry = discover(tmp_path)
    assert [e.id for e in registry.all()] == ["good"]
    messages = sorted(err.message for err in registry.errors)
    assert len(messages) == 2
    assert any("duplicate id" in m for m in messages)
    assert any("technique" in m for m in messages)


def test_discover_accepts_a_single_exercise_folder() -> None:
    registry = discover(FIXTURES / "basics" / "fx-add")
    assert [e.id for e in registry.all()] == ["fx-add"]
    assert not registry.errors


def test_fixture_tree_loads_cleanly() -> None:
    registry = discover(FIXTURES)
    assert not registry.errors
    assert {e.id for e in registry.all()} == {"fx-sum", "fx-add", "fx-disguised", "fx-gated"}
