from __future__ import annotations

from fastapi import APIRouter

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import CodeRequest, DebugRequest, JudgeResult

router = APIRouter(prefix="/api/attempts/{attempt_id}", tags=["judge"])


@router.post("/run")
def run(attempt_id: int, body: CodeRequest, services: ServicesDep) -> JudgeResult:
    """Judge the sample tests."""
    return services.judging.run(attempt_id, body)


@router.post("/submit")
def submit(attempt_id: int, body: CodeRequest, services: ServicesDep) -> JudgeResult:
    """Judge samples, then hidden tests up to the first failure. AC ends the attempt."""
    return services.judging.submit(attempt_id, body)


@router.post("/debug")
def debug(attempt_id: int, body: DebugRequest, services: ServicesDep) -> JudgeResult:
    """Re-run one test with sanitizers."""
    return services.judging.debug(attempt_id, body)
