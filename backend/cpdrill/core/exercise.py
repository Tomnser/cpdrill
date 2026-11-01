"""A loaded exercise: its validated spec plus the folder that holds its files."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from cpdrill.core.schema import ExerciseSpec, Kind


class Role(StrEnum):
    """Per-language source files an exercise folder may contain (`<role><ext>`)."""

    STARTER = "starter"
    HARNESS = "harness"
    SOLUTION = "solution"


STATEMENT = "statement.md"
DEBRIEF = "debrief.md"
SPEC_FILE = "exercise.yaml"
CHECKER = "checker.py"
TESTS_DIR = "tests"
WRONG_DIR = "wrong"
"""Known-wrong solutions the tests must reject; see `validate._wrong_solution_issues`."""


@dataclass(frozen=True)
class Exercise:
    spec: ExerciseSpec
    root: Path

    @property
    def id(self) -> str:
        return self.spec.id

    def path(self, name: str) -> Path:
        return self.root / name

    def source(self, role: Role, ext: str) -> Path:
        return self.root / f"{role.value}{ext}"

    def read_text(self, name: str) -> str:
        return self.path(name).read_text(encoding="utf-8")


def user_filename(kind: Kind, ext: str) -> str:
    """Name of the file the user's code is written to inside the build directory.

    For function exercises the harness `#include`s this file, so compiler diagnostics
    already point at the user's own line numbers.
    """
    return f"{'user' if kind is Kind.FUNCTION else 'main'}{ext}"


def blank_rewrite_code(spec: ExerciseSpec) -> str:
    """What the editor starts with in a review attempt (PLAN.md §6, blank rewrite).

    stdio exercises start empty. Function exercises get only the signature with an empty body,
    built from `exercise.yaml` rather than `starter.cpp`, so nothing the starter explains leaks.
    """
    if spec.function is None:
        return ""
    return f"{spec.function.signature} {{\n}}\n"


def harness_filename(ext: str) -> str:
    return f"{Role.HARNESS.value}{ext}"
