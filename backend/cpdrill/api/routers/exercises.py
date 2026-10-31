from __future__ import annotations

from fastapi import APIRouter, status

from cpdrill.api.deps import ServicesDep
from cpdrill.core.languages.registry import REFERENCE_LANGUAGE
from cpdrill.services import exercises
from cpdrill.services.languages import resolve_language
from cpdrill.services.views import CustomTestRequest, CustomTestView, ExerciseDetail, ExerciseList

router = APIRouter(prefix="/api/exercises", tags=["exercises"])
custom_test_router = APIRouter(prefix="/api/custom-tests", tags=["exercises"])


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


@router.get("/{exercise_id}/custom-tests")
def custom_tests(exercise_id: str, services: ServicesDep) -> list[CustomTestView]:
    return services.custom_tests.for_exercise(exercise_id)


@router.post("/{exercise_id}/custom-tests", status_code=status.HTTP_201_CREATED)
def add_custom_test(
    exercise_id: str, body: CustomTestRequest, services: ServicesDep
) -> CustomTestView:
    """A hand-written test: Run judges it after the samples."""
    return services.custom_tests.add_manual(exercise_id, body)


@custom_test_router.delete("/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_custom_test(test_id: int, services: ServicesDep) -> None:
    services.custom_tests.delete(test_id)
