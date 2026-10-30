"""Run / Submit / sanitizer re-run, and the policy for what a result may reveal.

- Run judges the sample tests.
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
from cpdrill.services.catalog import Catalog
from cpdrill.services.languages import resolve_language
from cpdrill.services.views import (
    CodeRequest,
    DebugRequest,
    JudgeKind,
    JudgeResult,
    TestResult,
)

SHOWN_BYTES = 64 * 1024


class TestsNotBuilt(Exception):
    __test__ = False


class TestNotFound(Exception):
    __test__ = False


class JudgingService:
    def __init__(
        self, catalog: Catalog, languages: Mapping[str, Language], config: JudgeConfig
    ) -> None:
        self._catalog = catalog
        self._languages = languages
        self._config = config

    def run(self, exercise_id: str, request: CodeRequest) -> JudgeResult:
        exercise, language = self._resolve(exercise_id, request.language, BuildProfile.RELEASE)
        samples = _cases(exercise, TestGroup.SAMPLE)
        report = judge(exercise, language, request.code, samples)
        return _view("run", exercise, language, report, _hidden_total(exercise))

    def submit(self, exercise_id: str, request: CodeRequest) -> JudgeResult:
        exercise, language = self._resolve(exercise_id, request.language, BuildProfile.RELEASE)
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
        return _view("submit", exercise, language, report, len(hidden))

    def debug(self, exercise_id: str, request: DebugRequest) -> JudgeResult:
        exercise, language = self._resolve(exercise_id, request.language, BuildProfile.DEBUG)
        group = TestGroup(request.group)
        matching = [case for case in _cases(exercise, group) if case.name == request.name]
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
        return _view("debug", exercise, language, report, _hidden_total(exercise))

    def _resolve(
        self, exercise_id: str, language_id: str, profile: BuildProfile
    ) -> tuple[Exercise, Language]:
        exercise = self._catalog.get(exercise_id)
        return exercise, resolve_language(self._languages, language_id, profile)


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
                input=_shown(case.input) if visible else None,
                expected=_shown(case.expected) if visible else None,
                actual=_shown(run.stdout) if visible else None,
                stderr=_shown(run.stderr) if visible or show_stderr else None,
            )
        )
    return results


def _message(outcome: TestOutcome, visible: bool) -> str:
    """A WA message quotes expected and actual tokens, so hidden tests drop it.

    TLE and RE messages (limit, signal, exit code) carry no test data and are kept.
    """
    return outcome.message if visible or outcome.verdict is not Verdict.WA else ""


def _shown(data: bytes) -> str:
    text = data[:SHOWN_BYTES].decode("utf-8", errors="replace")
    return text + "\n… (truncated)" if len(data) > SHOWN_BYTES else text
