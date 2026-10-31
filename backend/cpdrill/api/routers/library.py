from __future__ import annotations

from fastapi import APIRouter, Response

from cpdrill.api.deps import ServicesDep
from cpdrill.services.library import ExportFormat
from cpdrill.services.views import LibrarySaved, LibraryView

router = APIRouter(prefix="/api", tags=["library"])


@router.get("/library")
def library(services: ServicesDep) -> LibraryView:
    """Every entry with its version history, by section. Locked during a review."""
    return services.library.view()


@router.post("/attempts/{attempt_id}/library")
def save_to_library(attempt_id: int, services: ServicesDep) -> LibrarySaved:
    """Save an accepted attempt's code as the next version of the exercise's library entry."""
    return services.library.save(attempt_id)


@router.get(
    "/library/export.{fmt}",
    response_class=Response,
    responses={200: {"content": {"text/markdown": {}, "application/x-tex": {}}}},
)
def export_library(fmt: ExportFormat, services: ServicesDep) -> Response:
    """The current version of every entry as a team notebook: Markdown or LaTeX."""
    exported = services.library.export(fmt)
    return Response(
        exported.content,
        media_type=exported.media_type,
        headers={"Content-Disposition": f'attachment; filename="{exported.filename}"'},
    )
