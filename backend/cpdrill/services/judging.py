"""Run / Submit / sanitizer re-run for an attempt, and the policy for what a result may reveal.

- Run judges the sample tests, then the user's custom tests.
- Submit judges samples, then hidden tests up to the first failure.
- Debug re-runs one test with the sanitizer profile.

Hidden tests never expose their data: only index, verdict, timing and input size. The single
exception is stderr of a debug run, which carries the sanitizer report the user asked for.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from cpdrill.core.config import JudgeConfig
from cpdrill.core.exercise import Exercise, user_filename
from cpdrill.core.judge import JudgeReport, TestOutcome, Verdict, judge
from cpdrill.core.languages.base import BuildProfile, Language
from cpdrill.core.tests_io import (
    MissingOutputError,
    TestCase,
    TestGroup,
    group_dir,
    input_files,
    load_cases,
)
from cpdrill.services.attempts import AttemptService
from cpdrill.services.custom_tests import CustomTestService
from cpdrill.services.languages import resolve_language
from cpdrill.services.text import shown
from cpdrill.services.views import (
    CodeRequest,
    DebugRequest,
    JudgeKind,
    JudgeResult,
    TestResult,
)


class TestsNotBuilt(Exception):
    __test__ = False


class TestNotFound(Exception):
    __test__ = False


class JudgingService:
    """Judges code for an attempt and records every call in the attempt's history."""

    def __init__(
        self,
        attempts: AttemptService,
        custom_tests: CustomTestService,
        languages: Mapping[str, Language],
        config: JudgeConfig,
    ) -> None:
        self._attempts = attempts
        self._custom_tests = custom_tests
        self._languages = languages
        self._config = config

    def run(self, attempt_id: int, request: CodeRequest) -> JudgeResult:
        exercise, language = self._resolve(attempt_id, request.language, BuildProfile.RELEASE)
        cases = _cases(exercise, TestGroup.SAMPLE) + self._custom_tests.cases(exercise.id)
        report = judge(exercise, language, request.code, cases)
        return self._finish(attempt_id, "run", request, exercise, language, report)

    def submit(self, attempt_id: int, request: CodeRequest) -> JudgeResult:
        exercise, language = self._resolve(attempt_id, request.language, BuildProfile.RELEASE)
        samples = _cases(exercise, TestGroup.SAMPLE)
        hidden = _cases(exercise, TestGroup.HIDDEN)
        report = judge(exercise, language, request.code, samples)
        if report.build.ok and all(o.verdict is Verdict.AC for o in report.outcomes):
            # The second build is a cache hit: same sources, same flags.
            hidden_report = judge(exercise, language, request.code, hidden, stop_on_failure=True)
            # Keep the samples' build: it reports whether this code was freshly compiled.
            report = JudgeReport(
                report.build, report.diagnostics, report.outcomes + hidden_report.outcomes
            )
        return self._finish(attempt_id, "submit", request, exercise, language, report)

    def debug(self, attempt_id: int, request: DebugRequest) -> JudgeResult:
        exercise, language = self._resolve(attempt_id, request.language, BuildProfile.DEBUG)
        group = TestGroup(request.group)
        cases = (
            self._custom_tests.cases(exercise.id)
            if group is TestGroup.CUSTOM
            else _cases(exercise, group)
        )
        matching = [case for case in cases if case.name == request.name]
        if not matching:
            raise TestNotFound(f"{group.value}/{request.name}")
        report = judge(
            exercise,
            language,
            request.code,
            matching,
            profile=BuildProfile.DEBUG,
            time_factor=self._config.debug_time_factor,
        )
        return self._finish(attempt_id, "debug", request, exercise, language, report)

    def _resolve(
        self, attempt_id: int, language_id: str, profile: BuildProfile
    ) -> tuple[Exercise, Language]:
        exercise = self._attempts.exercise_for_judging(attempt_id)
        return exercise, resolve_language(self._languages, language_id, profile)

    def _finish(
        self,
        attempt_id: int,
        kind: JudgeKind,
        request: CodeRequest,
        exercise: Exercise,
        language: Language,
        report: JudgeReport,
    ) -> JudgeResult:
        self._attempts.record(
            attempt_id,
            kind=kind,
            language=language.id,
            code=request.code,
            verdict=report.verdict,
            compiler=report.build.compiler,
        )
        return _view(kind, exercise, language, report, _hidden_total(exercise))


def _cases(exercise: Exercise, group: TestGroup) -> list[TestCase]:
    try:
        return load_cases(exercise, group)
    except MissingOutputError as exc:
        raise TestsNotBuilt(f"{exercise.id}: {exc}; run `make build-tests`") from exc


def _hidden_total(exercise: Exercise) -> int:
    return len(input_files(group_dir(exercise, TestGroup.HIDDEN)))


def _view(
    kind: JudgeKind, exercise: Exercise, language: Language, report: JudgeReport, hidden_total: int
) -> JudgeResult:
    build = report.build
    return JudgeResult(
        kind=kind,
        verdict=report.verdict,
        language=language.id,
        compiler=build.compiler,
        flags=list(build.flags),
        cached=build.cached,
        compile_log=build.log,
        diagnostics=list(report.diagnostics),
        user_file=user_filename(exercise.spec.kind, language.source_ext),
        tests=_test_results(exercise, report.outcomes, show_stderr=kind == "debug"),
        hidden_total=hidden_total,
    )


def _test_results(
    exercise: Exercise, outcomes: Sequence[TestOutcome], *, show_stderr: bool
) -> list[TestResult]:
    positions = {
        (group, path.stem): index
        for group in (TestGroup.SAMPLE, TestGroup.HIDDEN)
        for index, path in enumerate(input_files(group_dir(exercise, group)), start=1)
    }
    results = []
    for outcome in outcomes:
        case, run = outcome.case, outcome.run
        visible = case.group is not TestGroup.HIDDEN
        results.append(
            TestResult(
                group=case.group,
                name=case.name,
                index=positions.get((case.group, case.name), 0),
                verdict=outcome.verdict,
                message=_message(outcome, visible),
                time_ms=run.cpu_ms,
                wall_ms=run.wall_ms,
                peak_memory_kb=run.peak_rss_bytes // 1024,
                over_memory_limit=outcome.over_memory_limit,
                signal=run.signal_name,
                exit_code=run.exit_code,
                input_lines=case.input.count(b"\n"),
                input_bytes=len(case.input),
                input=shown(case.input) if visible else None,
                expected=shown(case.expected) if visible else None,
                actual=shown(run.stdout) if visible else None,
                stderr=shown(run.stderr) if visible or show_stderr else None,
            )
        )
    return results


def _message(outcome: TestOutcome, visible: bool) -> str:
    """A WA message quotes expected and actual tokens, so hidden tests drop it.

    TLE and RE messages (limit, signal, exit code) carry no test data and are kept.
    """
    return outcome.message if visible or outcome.verdict is not Verdict.WA else ""
