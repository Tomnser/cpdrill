from __future__ import annotations

from fastapi import APIRouter, status

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import CodeRequest, CustomTestView, StressJobView

router = APIRouter(prefix="/api", tags=["stress"])


@router.post("/attempts/{attempt_id}/stress", status_code=status.HTTP_201_CREATED)
def start_stress(attempt_id: int, body: CodeRequest, services: ServicesDep) -> StressJobView:
    """Start a stress test in the background (cancelling any other); poll it for progress."""
    return services.stress.start(attempt_id, body)


@router.get("/stress/{job_id}")
def stress_job(job_id: int, services: ServicesDep) -> StressJobView:
    return services.stress.get(job_id)


@router.post("/stress/{job_id}/cancel")
def cancel_stress(job_id: int, services: ServicesDep) -> StressJobView:
    return services.stress.cancel(job_id)


@router.post("/stress/{job_id}/custom-test", status_code=status.HTTP_201_CREATED)
def save_stress_case(job_id: int, services: ServicesDep) -> CustomTestView:
    """Save the failing case as a custom test (input and the brute force's output)."""
    return services.stress.save_mismatch(job_id)
