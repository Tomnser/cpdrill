"""Stress testing: `gen.py` inputs, brute force as the oracle, stop at the first mismatch."""

from __future__ import annotations

import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from cpdrill.core.exercise import Exercise
from cpdrill.core.judge import Verdict, build_program, execute, run_case, time_limit_ms
from cpdrill.core.languages.base import BuildProfile, BuildResult, Language
from cpdrill.core.runner import run_process
from cpdrill.core.tests_io import TestCase, TestGroup

GENERATOR_KILL_AFTER_MS = 10_000
BRUTE_TIME_FACTOR = 10


class StressError(Exception):
    """The oracle side failed (generator, brute force); the candidate is not to blame."""


@dataclass(frozen=True)
class StressMismatch:
    seed: int
    input: bytes
    expected: bytes
    actual: bytes
    verdict: Verdict
    message: str


@dataclass(frozen=True)
class StressResult:
    iterations: int
    mismatch: StressMismatch | None
    candidate_build: BuildResult


def generate_input(exercise: Exercise, generator: str, seed: int, args: list[str]) -> bytes:
    with tempfile.TemporaryDirectory(prefix="cpdrill-gen-") as cwd:
        result = run_process(
            [sys.executable, str(exercise.path(generator)), str(seed), *args],
            b"",
            kill_after_ms=GENERATOR_KILL_AFTER_MS,
            cwd=Path(cwd),
        )
    if not result.ok:
        detail = result.stderr.decode("utf-8", errors="replace").strip()[-500:]
        raise StressError(f"{generator} failed for seed {seed}: {detail}")
    return result.stdout


def run_stress(
    exercise: Exercise,
    language: Language,
    candidate_code: str,
    brute: Language,
    *,
    iterations: int | None = None,
    on_built: Callable[[], None] | None = None,
    on_progress: Callable[[int], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
) -> StressResult:
    spec = exercise.spec.stress
    if spec is None:
        raise StressError(f"{exercise.id} has no stress block")
    total = iterations if iterations is not None else spec.iterations

    brute_build = build_program(
        exercise, brute, exercise.read_text(spec.brute), BuildProfile.RELEASE
    )
    if not brute_build.ok:
        raise StressError(f"{spec.brute} does not compile:\n{brute_build.log}")
    candidate = build_program(exercise, language, candidate_code, BuildProfile.RELEASE)
    if not candidate.ok:
        return StressResult(0, None, candidate)
    if on_built is not None:
        on_built()

    time_ms = time_limit_ms(exercise, 1)
    with tempfile.TemporaryDirectory(prefix="cpdrill-stress-") as tmp:
        cwd = Path(tmp)
        for seed in range(1, total + 1):
            if should_stop is not None and should_stop():
                return StressResult(seed - 1, None, candidate)
            data = generate_input(exercise, spec.generator, seed, spec.gen_args)
            oracle = execute(brute_build, data, time_ms=time_ms * BRUTE_TIME_FACTOR, cwd=cwd)
            if not oracle.ok:
                raise StressError(f"{spec.brute} failed on seed {seed} ({oracle.signal_name})")
            case = TestCase(f"seed-{seed}", TestGroup.CUSTOM, data, oracle.stdout)
            outcome = run_case(candidate, case, exercise=exercise, time_ms=time_ms, cwd=cwd)
            if on_progress is not None:
                on_progress(seed)
            if outcome.verdict is not Verdict.AC:
                mismatch = StressMismatch(
                    seed, data, oracle.stdout, outcome.run.stdout, outcome.verdict, outcome.message
                )
                return StressResult(seed, mismatch, candidate)
    return StressResult(total, None, candidate)
