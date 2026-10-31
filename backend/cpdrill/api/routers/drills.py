from __future__ import annotations

from fastapi import APIRouter, status

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import DrillRequest, DrillView

router = APIRouter(prefix="/api/drills", tags=["drills"])


@router.post("", status_code=status.HTTP_201_CREATED)
def start_drill(body: DrillRequest, services: ServicesDep) -> DrillView:
    """Pick the queue and start its first exercise. Only one drill runs at a time."""
    return services.drills.start(body)


@router.get("/active")
def active_drill(services: ServicesDep) -> DrillView | None:
    return services.drills.active()


@router.get("/{drill_id}")
def get_drill(drill_id: int, services: ServicesDep) -> DrillView:
    return services.drills.get(drill_id)


@router.post("/{drill_id}/next")
def next_exercise(drill_id: int, services: ServicesDep) -> DrillView:
    """Move on once the current exercise is solved, given up or past its deadline."""
    return services.drills.next(drill_id)


@router.post("/{drill_id}/skip")
def skip_exercise(drill_id: int, services: ServicesDep) -> DrillView:
    """Give up the current exercise and move on."""
    return services.drills.skip(drill_id)


@router.post("/{drill_id}/end")
def end_drill(drill_id: int, services: ServicesDep) -> DrillView:
    return services.drills.end(drill_id)
