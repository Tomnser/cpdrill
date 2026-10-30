"""Build a submission, run it on a list of test cases, and assign verdicts.

TLE is decided on CPU time so that results are stable while other work runs in parallel;
a wall-clock kill switch at roughly twice the limit stops programs that sleep or hang.
"""

from __future__ import annotations

import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from cpdrill.core.checkers import check
from cpdrill.core.diagnostics import Diagnostic, attribute_to_user
from cpdrill.core.exercise import Exercise, harness_filename, user_filename
from cpdrill.core.languages.base import (
    BuildProfile,
    BuildRequest,
    BuildResult,
    Language,
    SourceFile,
)
from cpdrill.core.runner import RunResult, run_process
from cpdrill.core.schema import Kind
from cpdrill.core.tests_io import TestCase

MIB = 1024 * 1024


class Verdict(StrEnum):
    AC = "AC"
    WA = "WA"
    TLE = "TLE"
    RE = "RE"
    CE = "CE"


@dataclass(frozen=True)
class TestOutcome:
    __test__ = False

    case: TestCase
    verdict: Verdict
    run: RunResult
    message: str
    over_memory_limit: bool
    """Advisory only: macOS cannot enforce memory limits, so this never changes the verdict."""


@dataclass(frozen=True)
class JudgeReport:
    build: BuildResult
    diagnostics: tuple[Diagnostic, ...]
    """Compiler diagnostics mapped onto the user's file."""
    outcomes: tuple[TestOutcome, ...]

    @property
    def verdict(self) -> Verdict:
        if not self.build.ok:
            return Verdict.CE
        return next((o.verdict for o in self.outcomes if o.verdict is not Verdict.AC), Verdict.AC)


def build_program(
    exercise: Exercise, language: Language, code: str, profile: BuildProfile
) -> BuildResult:
    return language.build(build_request(exercise, language.source_ext, code, profile))


def build_request(exercise: Exercise, ext: str, code: str, profile: BuildProfile) -> BuildRequest:
    user = user_filename(exercise.spec.kind, ext)
    sources = [SourceFile(user, code.encode())]
    entry = user
    if exercise.spec.kind is Kind.FUNCTION:
        entry = harness_filename(ext)
        sources.append(SourceFile(entry, exercise.path(entry).read_bytes()))
    return BuildRequest(tuple(sources), entry, profile)


def time_limit_ms(exercise: Exercise, time_factor: int) -> int:
    return exercise.spec.limits.time_ms * time_factor


def kill_after_ms(time_ms: int) -> int:
    return 2 * time_ms + 500


def judge(
    exercise: Exercise,
    language: Language,
    code: str,
    cases: Sequence[TestCase],
    *,
    profile: BuildProfile = BuildProfile.RELEASE,
    time_factor: int = 1,
    stop_on_failure: bool = False,
) -> JudgeReport:
    build = build_program(exercise, language, code, profile)
    user_file = user_filename(exercise.spec.kind, language.source_ext)
    diagnostics = tuple(attribute_to_user(list(build.diagnostics), user_file))
    if not build.ok:
        return JudgeReport(build, diagnostics, ())
    time_ms = time_limit_ms(exercise, time_factor)
    outcomes: list[TestOutcome] = []
    with tempfile.TemporaryDirectory(prefix="cpdrill-run-") as cwd:
        for case in cases:
            outcome = run_case(build, case, exercise=exercise, time_ms=time_ms, cwd=Path(cwd))
            outcomes.append(outcome)
            if stop_on_failure and outcome.verdict is not Verdict.AC:
                break
    return JudgeReport(build, diagnostics, tuple(outcomes))


def execute(build: BuildResult, stdin: bytes, *, time_ms: int, cwd: Path) -> RunResult:
    return run_process(
        build.command, stdin, kill_after_ms=kill_after_ms(time_ms), cwd=cwd, extra_env=build.run_env
    )


def run_case(
    build: BuildResult, case: TestCase, *, exercise: Exercise, time_ms: int, cwd: Path
) -> TestOutcome:
    result = execute(build, case.input, time_ms=time_ms, cwd=cwd)
    verdict, message = _classify(result, time_ms)
    if verdict is None:
        checked = check(
            exercise.spec.checker,
            input=case.input,
            expected=case.expected,
            actual=result.stdout,
            exercise_dir=exercise.root,
        )
        verdict, message = (Verdict.AC if checked.ok else Verdict.WA), checked.message
    over_memory = result.peak_rss_bytes > exercise.spec.limits.memory_mb * MIB
    return TestOutcome(case, verdict, result, message, over_memory)


def _classify(result: RunResult, time_ms: int) -> tuple[Verdict | None, str]:
    """Verdict decided before looking at the output, or None if the output must be checked."""
    if result.killed_by_timeout or result.cpu_ms > time_ms:
        return Verdict.TLE, f"exceeded {time_ms} ms"
    if result.output_limit_exceeded:
        return Verdict.WA, "output limit exceeded"
    if result.signal is not None:
        return Verdict.RE, result.signal_name or "killed by a signal"
    if result.exit_code != 0:
        return Verdict.RE, f"exit code {result.exit_code}"
    return None, ""
