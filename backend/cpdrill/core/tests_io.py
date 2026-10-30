"""Discovery of stdin/stdout test cases inside an exercise's `tests/` folder."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import ClassVar

from cpdrill.core.exercise import TESTS_DIR, Exercise

GENERATED_PREFIX = "gen-"


class TestGroup(StrEnum):
    __test__: ClassVar[bool] = False

    SAMPLE = "sample"
    HIDDEN = "hidden"
    CUSTOM = "custom"


@dataclass(frozen=True)
class TestCase:
    __test__: ClassVar[bool] = False

    name: str
    group: TestGroup
    input: bytes
    expected: bytes


class MissingOutputError(Exception):
    pass


def group_dir(exercise: Exercise, group: TestGroup) -> Path:
    return exercise.root / TESTS_DIR / group.value


def natural_key(name: str) -> list[int | str]:
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]


def input_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(directory.glob("*.in"), key=lambda p: natural_key(p.stem))


def load_cases(exercise: Exercise, group: TestGroup) -> list[TestCase]:
    """Load the `.in`/`.out` pairs of one on-disk group. Raises if an output is missing."""
    cases = []
    for in_path in input_files(group_dir(exercise, group)):
        out_path = in_path.with_suffix(".out")
        if not out_path.exists():
            raise MissingOutputError(f"{group.value}/{in_path.name} has no .out file")
        cases.append(TestCase(in_path.stem, group, in_path.read_bytes(), out_path.read_bytes()))
    return cases
