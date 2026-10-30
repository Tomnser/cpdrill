"""Discovers exercise folders under a root and validates them into a Registry.

A folder is an exercise when it contains `exercise.yaml`; its parent folder names the track.
Broken exercises are collected as LoadErrors instead of aborting discovery.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from cpdrill.core.exercise import (
    CHECKER,
    DEBRIEF,
    SPEC_FILE,
    STATEMENT,
    Exercise,
    Role,
)
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.schema import CheckerKind, ExerciseSpec, Kind, Track
from cpdrill.core.tests_io import TestGroup, group_dir, input_files

REFERENCE_EXT = CppLanguage.source_ext
"""Reference programs (solution, brute) are always C++, whatever language the user writes."""

GENERATOR_FOR_TESTS = "gen.py"


class ExerciseLoadError(Exception):
    pass


@dataclass(frozen=True)
class LoadError:
    path: Path
    message: str


@dataclass
class Registry:
    exercises: dict[str, Exercise] = field(default_factory=dict)
    errors: list[LoadError] = field(default_factory=list)

    def get(self, exercise_id: str) -> Exercise | None:
        return self.exercises.get(exercise_id)

    def all(self) -> list[Exercise]:
        return list(self.exercises.values())


def load_exercise(folder: Path) -> Exercise:
    folder = folder.resolve()
    spec_path = folder / SPEC_FILE
    try:
        raw: Any = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ExerciseLoadError(f"cannot read {SPEC_FILE}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ExerciseLoadError(f"{SPEC_FILE} must be a mapping")

    implied = {"id": folder.name, "track": folder.parent.name}
    for key, value in implied.items():
        if key in raw and raw[key] != value:
            raise ExerciseLoadError(f"{key} {raw[key]!r} does not match folder ({value!r})")
    if implied["track"] not in {t.value for t in Track}:
        raise ExerciseLoadError(f"parent folder {implied['track']!r} is not a track")

    try:
        spec = ExerciseSpec.model_validate({**implied, **raw})
    except ValidationError as exc:
        raise ExerciseLoadError(_format_validation_error(exc)) from exc

    exercise = Exercise(spec, folder)
    missing = [name for name in required_files(spec) if not exercise.path(name).is_file()]
    if missing:
        raise ExerciseLoadError(f"missing files: {', '.join(missing)}")
    if not input_files(group_dir(exercise, TestGroup.SAMPLE)):
        raise ExerciseLoadError("tests/sample/ has no .in files")
    return exercise


def required_files(spec: ExerciseSpec) -> list[str]:
    files = [STATEMENT, DEBRIEF, f"{Role.SOLUTION.value}{REFERENCE_EXT}"]
    if spec.kind is Kind.FUNCTION:
        files += [f"{Role.HARNESS.value}{REFERENCE_EXT}", f"{Role.STARTER.value}{REFERENCE_EXT}"]
    if spec.checker.kind is CheckerKind.CUSTOM:
        files.append(CHECKER)
    if spec.stress is not None:
        files += [spec.stress.generator, spec.stress.brute]
    if spec.tests.generate:
        files.append(GENERATOR_FOR_TESTS)
    return files


def discover(root: Path) -> Registry:
    """Load every exercise below `root` (an exercises root, a track folder, or one exercise)."""
    registry = Registry()
    spec_files = [root / SPEC_FILE] if (root / SPEC_FILE).is_file() else root.rglob(SPEC_FILE)
    for spec_path in sorted(spec_files):
        folder = spec_path.parent
        try:
            exercise = load_exercise(folder)
        except ExerciseLoadError as exc:
            registry.errors.append(LoadError(folder, str(exc)))
            continue
        clash = registry.exercises.get(exercise.id)
        if clash is not None:
            registry.errors.append(LoadError(folder, f"duplicate id (also at {clash.root})"))
            continue
        registry.exercises[exercise.id] = exercise
    return registry


def _format_validation_error(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors():
        location = ".".join(str(p) for p in err["loc"]) or SPEC_FILE
        parts.append(f"{location}: {err['msg']}")
    return "; ".join(parts)
