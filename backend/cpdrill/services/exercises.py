"""Exercise listing and detail views, with disguised techniques withheld."""

from __future__ import annotations

from cpdrill.core.exercise import STATEMENT, Exercise, user_filename
from cpdrill.core.languages.base import Language
from cpdrill.core.tests_io import TestGroup, group_dir, input_files, load_cases
from cpdrill.services.catalog import Catalog
from cpdrill.services.stats import ExerciseProgress
from cpdrill.services.views import (
    ExerciseDetail,
    ExerciseList,
    ExerciseSummary,
    LibraryRef,
    LoadErrorView,
    SampleView,
)


def list_exercises(catalog: Catalog, progress: ExerciseProgress) -> ExerciseList:
    registry = catalog.refresh()
    return ExerciseList(
        exercises=[summarize(e, progress) for e in registry.all()],
        errors=[LoadErrorView(path=str(e.path), message=e.message) for e in registry.errors],
    )


def summarize(exercise: Exercise, progress: ExerciseProgress) -> ExerciseSummary:
    """A disguised technique is shown once the exercise has a finished attempt."""
    spec = exercise.spec
    shown = spec.reveal_technique or progress.revealed(spec.id)
    return ExerciseSummary(
        id=spec.id,
        title=spec.title,
        track=spec.track,
        kind=spec.kind,
        difficulty=spec.difficulty,
        disguised=not spec.reveal_technique,
        tags=list(spec.tags) if shown else [],
        technique=spec.technique if shown else None,
        status=progress.status(spec.id),
        due=progress.due(spec.id),
    )


def detail(exercise: Exercise, language: Language, progress: ExerciseProgress) -> ExerciseDetail:
    spec = exercise.spec
    summary = summarize(exercise, progress)
    # A library entry's name usually is the technique ("DSU"), so it is withheld with it.
    library = spec.library if summary.technique is not None else None
    samples = [
        SampleView(name=case.name, input=_text(case.input), output=_text(case.expected))
        for case in load_cases(exercise, TestGroup.SAMPLE)
    ]
    return ExerciseDetail(
        **summary.model_dump(),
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
        library=None if library is None else LibraryRef(section=library.section, name=library.name),
        stress_iterations=spec.stress.iterations if spec.stress is not None else None,
    )


def _text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")
