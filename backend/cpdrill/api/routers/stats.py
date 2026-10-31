from __future__ import annotations

from fastapi import APIRouter

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import DashboardView

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/dashboard")
def dashboard(services: ServicesDep) -> DashboardView:
    return services.stats.dashboard()
