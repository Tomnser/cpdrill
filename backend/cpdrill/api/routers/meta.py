from __future__ import annotations

from fastapi import APIRouter

from cpdrill.api.deps import ServicesDep
from cpdrill.services.toolchain import toolchain_views
from cpdrill.services.views import ToolchainView

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/toolchain")
def get_toolchain(services: ServicesDep) -> list[ToolchainView]:
    return toolchain_views(services.languages)
