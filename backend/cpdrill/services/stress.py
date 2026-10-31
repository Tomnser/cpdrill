"""Stress-test jobs: generator → brute force vs the user's code, in a background thread.

One job runs at a time: starting a new one cancels the one in progress. Jobs live in memory
(a restart forgets them) and the browser polls `GET /api/stress/{job}` for progress. A mismatch
can be saved as a custom test; the data is taken from the job, never sent back by the client,
so what is saved is the full input rather than the truncated copy on screen.
"""

from __future__ import annotations

import itertools
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from cpdrill.core.diagnostics import Diagnostic, attribute_to_user
from cpdrill.core.exercise import Exercise, user_filename
from cpdrill.core.languages.base import BuildProfile, BuildResult, Language
from cpdrill.core.languages.registry import REFERENCE_LANGUAGE
from cpdrill.core.stress import StressError, StressMismatch, run_stress
from cpdrill.services.attempts import AttemptService
from cpdrill.services.custom_tests import CustomTestService
from cpdrill.services.languages import resolve_language
from cpdrill.services.text import shown
from cpdrill.services.views import (
    CodeRequest,
    CustomTestView,
    StressJobView,
    StressMismatchView,
    StressStatus,
)

KEPT_JOBS = 20
"""Finished jobs are forgotten beyond this many."""

Background = Callable[[Callable[[], None]], None]


def in_thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, name="cpdrill-stress", daemon=True).start()


class StressJobNotFound(Exception):
    pass


class StressUnavailable(Exception):
    """The exercise has no stress block, or the job has nothing to save."""


@dataclass
class _Job:
    id: int
    attempt_id: int
    exercise: Exercise
    user_file: str
    total: int
    status: StressStatus = "building"
    done: int = 0
    error: str | None = None
    build: BuildResult | None = None
    diagnostics: tuple[Diagnostic, ...] = ()
    mismatch: StressMismatch | None = None
    saved_test_id: int | None = None
    cancel: threading.Event = field(default_factory=threading.Event)

    @property
    def finished(self) -> bool:
        return self.status not in ("building", "running")


class StressService:
    def __init__(
        self,
        attempts: AttemptService,
        custom_tests: CustomTestService,
        languages: Mapping[str, Language],
        background: Background = in_thread,
    ) -> None:
        self._attempts = attempts
        self._custom_tests = custom_tests
        self._languages = languages
        self._background = background
        self._lock = threading.Lock()
        self._jobs: dict[int, _Job] = {}
        self._ids = itertools.count(1)

    def start(self, attempt_id: int, request: CodeRequest) -> StressJobView:
        exercise = self._attempts.exercise_for_judging(attempt_id)
        spec = exercise.spec.stress
        if spec is None:
            raise StressUnavailable(f"{exercise.id} has no stress test")
        language = resolve_language(self._languages, request.language, BuildProfile.RELEASE)
        brute = resolve_language(self._languages, REFERENCE_LANGUAGE, BuildProfile.RELEASE)
        with self._lock:
            for running in self._jobs.values():
                running.cancel.set()
            job = _Job(
                id=next(self._ids),
                attempt_id=attempt_id,
                exercise=exercise,
                user_file=user_filename(exercise.spec.kind, language.source_ext),
                total=spec.iterations,
            )
            self._jobs[job.id] = job
            self._forget_old()
        self._background(lambda: self._work(job, language, brute, request.code))
        return self.get(job.id)

    def get(self, job_id: int) -> StressJobView:
        with self._lock:
            return _view(self._job(job_id))

    def cancel(self, job_id: int) -> StressJobView:
        """Stops after the current iteration; the job then reports `cancelled`."""
        with self._lock:
            job = self._job(job_id)
            job.cancel.set()
            return _view(job)

    def save_mismatch(self, job_id: int) -> CustomTestView:
        with self._lock:
            job = self._job(job_id)
            mismatch = job.mismatch
        if mismatch is None:
            raise StressUnavailable(f"stress job {job_id} found no failing case")
        saved = self._custom_tests.add_found(
            job.exercise.id, input=mismatch.input, expected=mismatch.expected, seed=mismatch.seed
        )
        with self._lock:
            job.saved_test_id = saved.id
        return saved

    def _work(self, job: _Job, language: Language, brute: Language, code: str) -> None:
        def built() -> None:
            with self._lock:
                job.status = "running"

        def progress(done: int) -> None:
            with self._lock:
                job.done = done

        try:
            result = run_stress(
                job.exercise,
                language,
                code,
                brute,
                on_built=built,
                on_progress=progress,
                should_stop=job.cancel.is_set,
            )
        except StressError as exc:
            self._finish(job, "error", error=str(exc))
        except Exception as exc:  # a crashed thread would leave the job "running" forever
            self._finish(job, "error", error=f"internal error: {exc!r}")
        else:
            build = result.candidate_build
            with self._lock:
                job.build = build
                job.done = result.iterations
                job.diagnostics = tuple(attribute_to_user(list(build.diagnostics), job.user_file))
                job.mismatch = result.mismatch
            if not build.ok:
                self._finish(job, "ce")
            elif result.mismatch is not None:
                self._finish(job, "failed")
            elif result.iterations < job.total:
                self._finish(job, "cancelled")
            else:
                self._finish(job, "passed")

    def _finish(self, job: _Job, status: StressStatus, *, error: str | None = None) -> None:
        with self._lock:
            job.status = status
            job.error = error

    def _job(self, job_id: int) -> _Job:
        job = self._jobs.get(job_id)
        if job is None:
            raise StressJobNotFound(f"stress job {job_id}")
        return job

    def _forget_old(self) -> None:
        finished = [job_id for job_id, job in self._jobs.items() if job.finished]
        for job_id in finished[: max(0, len(self._jobs) - KEPT_JOBS)]:
            del self._jobs[job_id]


def _view(job: _Job) -> StressJobView:
    mismatch = job.mismatch
    return StressJobView(
        id=job.id,
        attempt_id=job.attempt_id,
        exercise_id=job.exercise.id,
        status=job.status,
        done=job.done,
        total=job.total,
        error=job.error,
        compile_log=job.build.log if job.build is not None else "",
        diagnostics=list(job.diagnostics),
        user_file=job.user_file,
        mismatch=None
        if mismatch is None
        else StressMismatchView(
            seed=mismatch.seed,
            verdict=mismatch.verdict,
            message=mismatch.message,
            input=shown(mismatch.input),
            expected=shown(mismatch.expected),
            actual=shown(mismatch.actual),
            input_lines=mismatch.input.count(b"\n"),
            input_bytes=len(mismatch.input),
        ),
        saved_test_id=job.saved_test_id,
    )
