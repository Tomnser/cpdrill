"""FastAPI application factory: `uvicorn cpdrill.main:create_app --factory`."""

from __future__ import annotations

import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from cpdrill.api.routers import (
    attempts,
    drills,
    exercises,
    judge,
    library,
    meta,
    reviews,
    stats,
    stress,
)
from cpdrill.core.config import INSTALL_ROOT, Config, PathsConfig, load_config
from cpdrill.core.review import Reviewer, ReviewFailed
from cpdrill.services.attempts import AttemptConflict, AttemptNotFound, InvalidAnswer
from cpdrill.services.catalog import ExerciseNotFound
from cpdrill.services.clock import Clock, utc_now
from cpdrill.services.context import build_services
from cpdrill.services.custom_tests import CustomTestNotFound
from cpdrill.services.drills import DrillConflict, DrillNotFound, NoMatchingExercises
from cpdrill.services.judging import TestNotFound, TestsNotBuilt
from cpdrill.services.languages import LanguageUnavailable
from cpdrill.services.library import LibraryLocked
from cpdrill.services.reviews import ReviewUnavailable
from cpdrill.services.stress import Background, StressJobNotFound, StressUnavailable, in_thread

FRONTEND_DIST = INSTALL_ROOT / "frontend" / "dist"

ERROR_STATUS: dict[type[Exception], int] = {
    ExerciseNotFound: 404,
    AttemptNotFound: 404,
    AttemptConflict: 409,
    InvalidAnswer: 422,
    TestNotFound: 404,
    TestsNotBuilt: 409,
    LanguageUnavailable: 503,
    DrillNotFound: 404,
    DrillConflict: 409,
    NoMatchingExercises: 422,
    CustomTestNotFound: 404,
    LibraryLocked: 423,
    StressJobNotFound: 404,
    StressUnavailable: 409,
    ReviewUnavailable: 503,
    ReviewFailed: 502,
}


def create_app(
    config: Config | None = None,
    *,
    frontend: Path | None = FRONTEND_DIST,
    clock: Clock = utc_now,
    background: Background = in_thread,
    reviewer: Reviewer | None = None,
) -> FastAPI:
    """`background` runs stress jobs (a thread); tests pass one that runs them inline.
    `reviewer` answers AI reviews; tests pass a fake, else it comes from ANTHROPIC_API_KEY."""
    app = FastAPI(title="cpdrill", version="0.1.0")
    settings = config if config is not None else load_config()
    app.state.services = build_services(settings, clock, background, reviewer)
    routers = (meta, exercises, attempts, judge, drills, stats, library, stress, reviews)
    for router in (module.router for module in routers):
        app.include_router(router)
    app.include_router(exercises.custom_test_router)
    for error, status in ERROR_STATUS.items():
        app.add_exception_handler(error, _handler(status))
    if frontend is not None and (frontend / "index.html").is_file():
        _serve_frontend(app, frontend)
    return app


def openapi_schema() -> dict[str, Any]:
    """The API schema for `make api-types`, from an app on a throwaway data dir (an app opens
    and migrates its database, and this must never be the real one)."""
    config = load_config()
    with tempfile.TemporaryDirectory(prefix="cpdrill-openapi-") as data:
        paths = PathsConfig(exercises=config.paths.exercises, data=Path(data))
        app = create_app(config.model_copy(update={"paths": paths}), frontend=None)
        return app.openapi()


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
