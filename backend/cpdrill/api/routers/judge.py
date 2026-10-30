from __future__ import annotations

from fastapi import APIRouter

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import CodeRequest, DebugRequest, JudgeResult

router = APIRouter(prefix="/api/exercises/{exercise_id}", tags=["judge"])


@router.post("/run")
def run(exercise_id: str, body: CodeRequest, services: ServicesDep) -> JudgeResult:
    """Judge the sample tests."""
    return services.judging.run(exercise_id, body)


@router.post("/submit")
def submit(exercise_id: str, body: CodeRequest, services: ServicesDep) -> JudgeResult:
    """Judge samples, then hidden tests up to the first failure."""
    return services.judging.submit(exercise_id, body)


@router.post("/debug")
def debug(exercise_id: str, body: DebugRequest, services: ServicesDep) -> JudgeResult:
    """Re-run one test with sanitizers."""
    return services.judging.debug(exercise_id, body)
