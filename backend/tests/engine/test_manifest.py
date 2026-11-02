"""tests/manifest.json: skipping unchanged exercises and detecting drift."""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest

from cpdrill.core.exercise import Exercise
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.loader import load_exercise
from cpdrill.core.testgen import (
    BuildStatus,
    TestGenError,
    build_tests,
    inputs_hash,
    manifest_path,
    read_manifest,
)
from cpdrill.core.validate import check_exercise

pytestmark = pytest.mark.needs_compiler

Load = Callable[[str], Exercise]


def hidden_files(exercise: Exercise) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in (exercise.root / "tests" / "hidden").iterdir()}


def errors(exercise: Exercise, cpp: CppLanguage, *, accept: bool = False) -> list[str]:
    issues = check_exercise(exercise, cpp, accept=accept)
    return [i.message for i in issues if i.level == "error"]


def tamper_manifest(exercise: Exercise, name: str) -> None:
    path = manifest_path(exercise)
    data = json.loads(path.read_text())
    data["files"][name] = "0" * 64
    path.write_text(json.dumps(data))


def test_build_writes_manifest_and_keeps_hand_written(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    (exercise.root / "tests" / "hidden" / "gen-99.in").write_text("stale\n")

    report = build_tests(exercise, cpp)
    assert (report.status, report.files) == (BuildStatus.REBUILT, 8)
    assert sorted(hidden_files(exercise)) == [
        "edge-01.in", "edge-01.out", "gen-01.in", "gen-01.out",
        "gen-02.in", "gen-02.out", "gen-03.in", "gen-03.out",
    ]  # fmt: skip
    manifest = read_manifest(exercise)
    assert manifest is not None
    assert manifest.inputs == inputs_hash(exercise, cpp)
    assert sorted(manifest.files) == sorted(hidden_files(exercise))


def test_unchanged_inputs_are_skipped(copied_exercise: Load, cpp: CppLanguage) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    before = manifest_path(exercise).read_bytes()
    assert build_tests(exercise, cpp).status is BuildStatus.UP_TO_DATE
    assert manifest_path(exercise).read_bytes() == before


def test_missing_generated_files_are_restored_identically(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    first = hidden_files(exercise)
    for path in (exercise.root / "tests" / "hidden").glob("gen-*"):
        path.unlink()
    assert build_tests(exercise, cpp).status is BuildStatus.RESTORED
    assert hidden_files(exercise) == first


@pytest.mark.parametrize(
    "change",
    [
        lambda ex: ex.path("gen.py").write_text(ex.read_text("gen.py") + "print(0)\n"),
        lambda ex: ex.path("solution.cpp").write_text(ex.read_text("solution.cpp") + "\n"),
        lambda ex: (ex.root / "tests/hidden/edge-02.in").write_text("1\n5\n"),
        lambda ex: ex.path("exercise.yaml").write_text(
            ex.read_text("exercise.yaml").replace("count: 3", "count: 4")
        ),
    ],
    ids=["gen.py", "solution", "hand-written input", "seeds"],
)
def test_changed_inputs_trigger_a_rebuild(
    copied_exercise: Load, cpp: CppLanguage, change: Callable[[Exercise], object]
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    old = read_manifest(exercise)
    change(exercise)
    exercise = load_exercise(exercise.root)  # re-read exercise.yaml
    assert build_tests(exercise, cpp).status is BuildStatus.REBUILT
    new = read_manifest(exercise)
    assert old is not None and new is not None
    assert new.inputs != old.inputs


def test_build_refuses_drift_with_unchanged_inputs(copied_exercise: Load, cpp: CppLanguage) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    tamper_manifest(exercise, "gen-02.out")
    with pytest.raises(TestGenError, match=r"differ from the manifest .*gen-02\.out"):
        build_tests(exercise, cpp)


def test_validate_requires_a_manifest(copied_exercise: Load, cpp: CppLanguage) -> None:
    exercise = copied_exercise("basics/fx-sum")
    assert any("manifest.json is missing" in m for m in errors(exercise, cpp))
    build_tests(exercise, cpp)
    assert errors(exercise, cpp) == []


def test_validate_fails_on_drift_unless_accepted(copied_exercise: Load, cpp: CppLanguage) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    tamper_manifest(exercise, "gen-01.in")

    messages = errors(exercise, cpp)
    assert any("regenerated tests differ from the manifest (gen-01.in)" in m for m in messages)

    accepted = [i for i in check_exercise(exercise, cpp, accept=True) if i.level != "info"]
    assert [i.level for i in accepted] == ["warning"]
    assert "manifest.json updated" in accepted[0].message
    assert errors(exercise, cpp) == []


def test_validate_detects_edited_files_on_disk(copied_exercise: Load, cpp: CppLanguage) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    (exercise.root / "tests" / "hidden" / "gen-03.out").write_text("999\n")
    messages = errors(exercise, cpp)
    assert any("tests/hidden/ does not match the manifest (gen-03.out)" in m for m in messages)
