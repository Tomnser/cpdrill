from __future__ import annotations

from fastapi import APIRouter, status

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import AnswerRequest, AttemptView, DebriefView, DraftRequest

router = APIRouter(prefix="/api", tags=["attempts"])


@router.get("/exercises/{exercise_id}/attempt")
def current_attempt(exercise_id: str, services: ServicesDep) -> AttemptView | None:
    """The open attempt, else the latest finished one, else null."""
    return services.attempts.current(exercise_id)


@router.post("/exercises/{exercise_id}/attempts", status_code=status.HTTP_201_CREATED)
def start_attempt(exercise_id: str, services: ServicesDep) -> AttemptView:
    return services.attempts.start(exercise_id)


@router.post("/attempts/{attempt_id}/answers/{question}")
def answer(
    attempt_id: int, question: int, body: AnswerRequest, services: ServicesDep
) -> AttemptView:
    """Commit an answer; for choice questions the response reveals correctness and explanation."""
    return services.attempts.answer(attempt_id, question, body)


@router.post("/attempts/{attempt_id}/unlock")
def unlock(attempt_id: int, services: ServicesDep) -> AttemptView:
    """Open the editor and start the timer once the gate is answered."""
    return services.attempts.unlock(attempt_id)


@router.post("/attempts/{attempt_id}/hints")
def unlock_hint(attempt_id: int, services: ServicesDep) -> AttemptView:
    return services.attempts.unlock_hint(attempt_id)


@router.post("/attempts/{attempt_id}/give-up")
def give_up(attempt_id: int, services: ServicesDep) -> AttemptView:
    return services.attempts.give_up(attempt_id)


@router.put("/attempts/{attempt_id}/draft", status_code=status.HTTP_204_NO_CONTENT)
def save_draft(attempt_id: int, body: DraftRequest, services: ServicesDep) -> None:
    services.attempts.save_draft(attempt_id, body.code)


@router.get("/attempts/{attempt_id}/debrief")
def debrief(attempt_id: int, services: ServicesDep) -> DebriefView:
    """Available after an accepted submit or giving up."""
    return services.attempts.debrief(attempt_id)
