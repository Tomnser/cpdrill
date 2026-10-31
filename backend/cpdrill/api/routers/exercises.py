from __future__ import annotations

from fastapi import APIRouter

from cpdrill.api.deps import ServicesDep
from cpdrill.core.languages.registry import REFERENCE_LANGUAGE
from cpdrill.services import exercises
from cpdrill.services.languages import resolve_language
from cpdrill.services.views import ExerciseDetail, ExerciseList

router = APIRouter(prefix="/api/exercises", tags=["exercises"])


@router.get("")
def list_exercises(services: ServicesDep) -> ExerciseList:
    return exercises.list_exercises(services.catalog, services.stats.progress())


@router.get("/{exercise_id}")
def get_exercise(
    exercise_id: str, services: ServicesDep, language: str = REFERENCE_LANGUAGE
) -> ExerciseDetail:
    exercise = services.catalog.get(exercise_id)
    return exercises.detail(
        exercise, resolve_language(services.languages, language), services.stats.progress()
    )
