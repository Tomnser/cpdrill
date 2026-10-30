"""FastAPI application factory: `uvicorn cpdrill.main:create_app --factory`."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from cpdrill.api.routers import attempts, exercises, judge, meta
from cpdrill.core.config import INSTALL_ROOT, Config, load_config
from cpdrill.services.attempts import AttemptConflict, AttemptNotFound, InvalidAnswer
from cpdrill.services.catalog import ExerciseNotFound
from cpdrill.services.context import build_services
from cpdrill.services.judging import TestNotFound, TestsNotBuilt
from cpdrill.services.languages import LanguageUnavailable

FRONTEND_DIST = INSTALL_ROOT / "frontend" / "dist"

ERROR_STATUS: dict[type[Exception], int] = {
    ExerciseNotFound: 404,
    AttemptNotFound: 404,
    AttemptConflict: 409,
    InvalidAnswer: 422,
    TestNotFound: 404,
    TestsNotBuilt: 409,
    LanguageUnavailable: 503,
}


def create_app(config: Config | None = None, *, frontend: Path | None = FRONTEND_DIST) -> FastAPI:
    app = FastAPI(title="cpdrill", version="0.1.0")
    app.state.services = build_services(config if config is not None else load_config())
    for router in (meta.router, exercises.router, attempts.router, judge.router):
        app.include_router(router)
    for error, status in ERROR_STATUS.items():
        app.add_exception_handler(error, _handler(status))
    if frontend is not None and (frontend / "index.html").is_file():
        _serve_frontend(app, frontend)
    return app


def _handler(status: int) -> Callable[[Request, Exception], Awaitable[JSONResponse]]:
    async def handle(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=status, content={"detail": str(exc)})

    return handle


def _serve_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built single-page app; unknown non-API paths fall back to index.html."""
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(status_code=404)
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(dist.resolve()):
            return FileResponse(candidate)
        return FileResponse(dist / "index.html")
