"""Pydantic models for `exercise.yaml`. See PLAN.md §4 and AUTHORING.md for the field reference."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EXERCISE_ID_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class Track(StrEnum):
    BASICS = "basics"
    STL = "stl"
    ALGORITHMS = "algorithms"


class Kind(StrEnum):
    STDIO = "stdio"
    FUNCTION = "function"


class CheckerKind(StrEnum):
    EXACT = "exact"
    TOKENS = "tokens"
    FLOAT = "float"
    CUSTOM = "custom"


DEFAULT_TARGET_MINUTES: dict[Track, int] = {
    Track.BASICS: 5,
    Track.STL: 10,
    Track.ALGORITHMS: 20,
}
DEFAULT_SRS: dict[Track, bool] = {Track.BASICS: False, Track.STL: True, Track.ALGORITHMS: True}


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CheckerSpec(_Model):
    kind: CheckerKind
    eps: float | None = None

    @classmethod
    def parse(cls, text: str) -> CheckerSpec:
        """Parse `exact | tokens | custom | float:<eps>`."""
        name, sep, arg = text.strip().partition(":")
        if name == CheckerKind.FLOAT:
            if not sep:
                raise ValueError("float checker needs a tolerance, e.g. 'float:1e-6'")
            eps = float(arg)
            if not eps > 0:
                raise ValueError("float tolerance must be positive")
            return cls(kind=CheckerKind.FLOAT, eps=eps)
        if sep or name not in {k.value for k in CheckerKind}:
            raise ValueError(f"unknown checker {text!r}; use exact | tokens | float:<eps> | custom")
        return cls(kind=CheckerKind(name))

    def __str__(self) -> str:
        return f"float:{self.eps:g}" if self.kind is CheckerKind.FLOAT else self.kind.value


class Limits(_Model):
    time_ms: int = Field(1000, gt=0, le=60_000)
    memory_mb: int = Field(256, gt=0)


class ChoiceQuestion(_Model):
    prompt: str = Field(min_length=1)
    choices: list[str] = Field(min_length=2)
    answer: int = Field(ge=0)
    explain: str = ""

    @model_validator(mode="after")
    def _answer_in_range(self) -> Self:
        if self.answer >= len(self.choices):
            raise ValueError(f"answer {self.answer} out of range for {len(self.choices)} choices")
        return self


class FreeTextQuestion(_Model):
    prompt: str = Field(min_length=1)
    free_text: Literal[True]


Question = ChoiceQuestion | FreeTextQuestion


class Reasoning(_Model):
    require_before_coding: bool = False
    questions: list[Question] = []

    @model_validator(mode="after")
    def _gate_needs_questions(self) -> Self:
        if self.require_before_coding and not self.questions:
            raise ValueError("require_before_coding is set but there are no questions")
        return self


class FunctionSpec(_Model):
    signature: str = Field(min_length=1)


class LibrarySpec(_Model):
    name: str = Field(min_length=1)
    section: str = Field(min_length=1)


class GenerateSpec(_Model):
    args: list[str] = []
    count: int = Field(gt=0)


class TestsSpec(_Model):
    generate: list[GenerateSpec] = []


class StressSpec(_Model):
    generator: str = "gen.py"
    brute: str = "brute.cpp"
    gen_args: list[str] = []
    iterations: int = Field(300, gt=0)


class ExerciseSpec(_Model):
    id: str = Field(pattern=EXERCISE_ID_PATTERN)
    title: str = Field(min_length=1)
    track: Track
    kind: Kind = Kind.STDIO
    difficulty: int = Field(2, ge=1, le=5)
    tags: list[str] = []
    technique: str = Field(min_length=1)
    reveal_technique: bool = True
    target_minutes: int = Field(gt=0)
    limits: Limits = Limits()
    checker: CheckerSpec = CheckerSpec(kind=CheckerKind.TOKENS)
    srs: bool
    function: FunctionSpec | None = None
    reasoning: Reasoning = Reasoning()
    hints: list[str] = []
    library: LibrarySpec | None = None
    tests: TestsSpec = TestsSpec()
    stress: StressSpec | None = None

    @model_validator(mode="before")
    @classmethod
    def _track_defaults(cls, data: Any) -> Any:
        if not isinstance(data, dict) or data.get("track") not in {t.value for t in Track}:
            return data
        track = Track(data["track"])
        return {
            "target_minutes": DEFAULT_TARGET_MINUTES[track],
            "srs": DEFAULT_SRS[track],
            **data,
        }

    @field_validator("checker", mode="before")
    @classmethod
    def _parse_checker(cls, value: Any) -> Any:
        return CheckerSpec.parse(value) if isinstance(value, str) else value

    def disguised_words(self) -> list[str]:
        """What a disguised exercise must not say before it is revealed: the technique and the
        tags, also with their hyphens read as spaces (`binary-search` → `binary search`)."""
        spaced = [t.replace("-", " ") for t in self.tags if "-" in t]
        unique = {w.lower(): w for w in reversed([self.technique, *self.tags, *spaced])}
        return list(reversed(unique.values()))

    @model_validator(mode="after")
    def _consistency(self) -> Self:
        if (self.kind is Kind.FUNCTION) != (self.function is not None):
            raise ValueError("a 'function' block is required for kind: function and only then")
        if not self.reveal_technique:
            leaked = [w for w in self.disguised_words() if mentions(self.title, w)]
            if leaked:
                raise ValueError(f"disguised exercise title gives away {leaked!r}")
        return self


def mentions(text: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", text, flags=re.IGNORECASE) is not None
