"""Exercise listing and detail views, with disguised techniques withheld."""

from __future__ import annotations

from cpdrill.core.exercise import STATEMENT, Exercise, user_filename
from cpdrill.core.languages.base import Language
from cpdrill.core.tests_io import TestGroup, group_dir, input_files, load_cases
from cpdrill.services.catalog import Catalog
from cpdrill.services.views import (
    ExerciseDetail,
    ExerciseList,
    ExerciseSummary,
    LoadErrorView,
    SampleView,
)


def list_exercises(catalog: Catalog, revealed: set[str]) -> ExerciseList:
    """`revealed`: exercises with a finished attempt, whose disguised technique may be shown."""
    registry = catalog.refresh()
    return ExerciseList(
        exercises=[summarize(e, revealed=e.id in revealed) for e in registry.all()],
        errors=[LoadErrorView(path=str(e.path), message=e.message) for e in registry.errors],
    )


def summarize(exercise: Exercise, *, revealed: bool) -> ExerciseSummary:
    spec = exercise.spec
    shown = spec.reveal_technique or revealed
    return ExerciseSummary(
        id=spec.id,
        title=spec.title,
        track=spec.track,
        kind=spec.kind,
        difficulty=spec.difficulty,
        disguised=not spec.reveal_technique,
        tags=list(spec.tags) if shown else [],
        technique=spec.technique if shown else None,
    )


def detail(exercise: Exercise, language: Language, *, revealed: bool) -> ExerciseDetail:
    spec = exercise.spec
    samples = [
        SampleView(name=case.name, input=_text(case.input), output=_text(case.expected))
        for case in load_cases(exercise, TestGroup.SAMPLE)
    ]
    return ExerciseDetail(
        **summarize(exercise, revealed=revealed).model_dump(),
        statement=exercise.read_text(STATEMENT),
        signature=spec.function.signature if spec.function is not None else None,
        user_file=user_filename(spec.kind, language.source_ext),
        language=language.id,
        time_ms=spec.limits.time_ms,
        memory_mb=spec.limits.memory_mb,
        checker=str(spec.checker),
        target_minutes=spec.target_minutes,
        samples=samples,
        hidden_count=len(input_files(group_dir(exercise, TestGroup.HIDDEN))),
    )


def _text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")
