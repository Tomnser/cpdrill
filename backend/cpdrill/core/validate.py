"""`cpdrill validate`: every check an exercise must pass before it is committed."""

from __future__ import annotations

import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from cpdrill.core.exercise import DEBRIEF, STATEMENT, WRONG_DIR, Exercise, Role
from cpdrill.core.judge import Verdict, build_program, judge
from cpdrill.core.languages.base import BuildProfile, Language
from cpdrill.core.loader import discover
from cpdrill.core.scaffold import PLACEHOLDER_MARKER
from cpdrill.core.schema import ChoiceQuestion, mentions
from cpdrill.core.stress import StressError, run_stress
from cpdrill.core.testgen import (
    MANIFEST,
    Drift,
    TestGenError,
    compute_drift,
    describe_files,
    differences,
    hash_files,
    install,
)
from cpdrill.core.tests_io import (
    MissingOutputError,
    TestCase,
    TestGroup,
    group_dir,
    load_cases,
)

Level = Literal["error", "warning", "info"]
"""`info` never fails an exercise; `cpdrill validate --verbose` prints it."""
TEXT_SUFFIXES = {".yaml", ".md", ".cpp", ".py", ".h"}
SLOW_FRACTION = 0.5
"""Warn when the reference solution needs more than this share of the time limit."""
MIN_WRONG_SOLUTIONS = 2
EXPECT_LINE = re.compile(r"// expect: ((?:WA|TLE|RE)(?:\|(?:WA|TLE|RE))*)")
"""First line of every `wrong/*.cpp`: the verdict(s) the tests must give it, e.g. `WA|RE`."""


@dataclass(frozen=True)
class Issue:
    level: Level
    message: str


@dataclass(frozen=True)
class Report:
    path: Path
    exercise_id: str | None
    issues: tuple[Issue, ...]

    @property
    def ok(self) -> bool:
        return all(issue.level != "error" for issue in self.issues)


def validate_tree(
    root: Path, reference: Language, *, jobs: int, accept: bool = False
) -> list[Report]:
    registry = discover(root)
    reports = [Report(err.path, None, (Issue("error", err.message),)) for err in registry.errors]

    def one(exercise: Exercise) -> Report:
        issues = check_exercise(exercise, reference, accept=accept)
        return Report(exercise.root, exercise.id, tuple(issues))

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        reports += pool.map(one, registry.all())
    return sorted(reports, key=lambda r: r.path)


def check_exercise(exercise: Exercise, reference: Language, *, accept: bool = False) -> list[Issue]:
    """Run every check. With `accept`, regenerated hidden tests that differ from the manifest
    are installed and recorded instead of being reported as an error."""
    issues = _content_issues(exercise) + _manifest_issues(exercise, reference, accept=accept)
    try:
        cases = load_cases(exercise, TestGroup.SAMPLE) + load_cases(exercise, TestGroup.HIDDEN)
    except MissingOutputError as exc:
        return [*issues, Issue("error", f"{exc}; run `cpdrill build-tests`")]
    if not any(case.group is TestGroup.HIDDEN for case in cases):
        issues.append(Issue("error", "tests/hidden/ is empty; add edge cases or tests.generate"))

    ext = reference.source_ext
    solution = exercise.source(Role.SOLUTION, ext).read_text(encoding="utf-8")
    report = judge(exercise, reference, solution, cases)
    if not report.build.ok:
        return [*issues, Issue("error", f"solution does not compile:\n{report.build.log}")]
    if any(d.severity == "warning" for d in report.diagnostics):
        issues.append(Issue("warning", f"solution compiles with warnings:\n{report.build.log}"))
    limit = exercise.spec.limits.time_ms
    for outcome in report.outcomes:
        case = outcome.case
        if outcome.verdict is not Verdict.AC:
            issues.append(
                Issue(
                    "error",
                    f"solution gets {outcome.verdict} on {case.group}/{case.name}: "
                    f"{outcome.message}",
                )
            )
        elif outcome.run.cpu_ms > SLOW_FRACTION * limit:
            issues.append(
                Issue(
                    "warning",
                    f"solution uses {outcome.run.cpu_ms} of {limit} ms on {case.group}/{case.name}",
                )
            )

    starter = exercise.source(Role.STARTER, ext)
    if starter.is_file():
        build = build_program(
            exercise, reference, starter.read_text(encoding="utf-8"), BuildProfile.RELEASE
        )
        if not build.ok:
            issues.append(Issue("error", f"starter does not compile:\n{build.log}"))

    issues += _wrong_solution_issues(exercise, reference, cases)
    if exercise.spec.stress is not None:
        issues += _stress_issues(exercise, reference, solution)
    return issues


def _wrong_solution_issues(
    exercise: Exercise, reference: Language, cases: list[TestCase]
) -> list[Issue]:
    """Every known-wrong solution in `wrong/` must be rejected by the hidden tests alone, with
    the verdict it declares.

    This is what proves the tests are strong: an overflow, off-by-one or too-slow solution that
    gets AC means a hidden test is missing. Samples do not count: they may show a trap to define
    the semantics, but the hidden set must catch it on its own.
    """
    hidden = [case for case in cases if case.group is TestGroup.HIDDEN]
    sources = sorted(exercise.path(WRONG_DIR).glob(f"*{reference.source_ext}"))
    if len(sources) < MIN_WRONG_SOLUTIONS:
        return [
            Issue(
                "error",
                f"{WRONG_DIR}/ has {len(sources)} known-wrong solution(s), at least "
                f"{MIN_WRONG_SOLUTIONS} are required: add the bugs the tests must catch "
                "(see AUTHORING.md)",
            )
        ]
    issues = []
    for path in sources:
        name = f"{WRONG_DIR}/{path.name}"
        code = path.read_text(encoding="utf-8")
        match = EXPECT_LINE.fullmatch(code.partition("\n")[0].rstrip())
        if match is None:
            issues.append(
                Issue(
                    "error",
                    f"{name} must start with a line like `// expect: WA` or `// expect: WA|RE`",
                )
            )
            continue
        expected = {Verdict(v) for v in match.group(1).split("|")}
        report = judge(exercise, reference, code, hidden, stop_on_failure=True)
        verdict = report.verdict
        if verdict is Verdict.CE:
            issues.append(Issue("error", f"{name} does not compile:\n{report.build.log}"))
        elif verdict is Verdict.AC:
            issues.append(Issue("error", f"{name} passes every hidden test: none catches this bug"))
        else:
            failed = report.outcomes[-1]
            where = f"{verdict} on {failed.case.group}/{failed.case.name}"
            if verdict in expected:
                issues.append(Issue("info", f"{name}: {where} ({failed.run.cpu_ms} ms)"))
            else:
                issues.append(
                    Issue(
                        "error",
                        f"{name} gets {where}, expected {match.group(1)}: {failed.message}",
                    )
                )
    return issues


def _content_issues(exercise: Exercise) -> list[Issue]:
    issues = []
    for path in sorted(exercise.root.rglob("*")):
        if path.suffix in TEXT_SUFFIXES and PLACEHOLDER_MARKER in path.read_text(encoding="utf-8"):
            rel = path.relative_to(exercise.root)
            issues.append(Issue("error", f"{rel} still contains the {PLACEHOLDER_MARKER} marker"))
    for name in (STATEMENT, DEBRIEF):
        if not exercise.read_text(name).strip():
            issues.append(Issue("error", f"{name} is empty"))
    for number, hint in enumerate(exercise.spec.hints, start=1):
        if "```" in hint:
            issues.append(
                Issue("error", f"hint {number} contains a code block; hints show no code")
            )
    if not exercise.spec.reveal_technique:
        issues += _disguise_leaks(exercise)
    return issues


def _disguise_leaks(exercise: Exercise) -> list[Issue]:
    """Statement, hints and gate are shown while a disguised technique is still hidden."""
    spec = exercise.spec
    shown = {STATEMENT: exercise.read_text(STATEMENT)}
    for number, hint in enumerate(spec.hints, start=1):
        shown[f"hint {number}"] = hint
    for number, question in enumerate(spec.reasoning.questions, start=1):
        parts = [question.prompt]
        if isinstance(question, ChoiceQuestion):
            parts += [*question.choices, question.explain]
        shown[f"question {number}"] = "\n".join(parts)
    return [
        Issue("error", f"disguised exercise: {where} names {word!r}")
        for where, text in shown.items()
        for word in spec.disguised_words()
        if mentions(text, word)
    ]


def _manifest_issues(exercise: Exercise, reference: Language, *, accept: bool) -> list[Issue]:
    """Regenerate the hidden tests from scratch and compare them with `tests/manifest.json`."""
    with tempfile.TemporaryDirectory(prefix="cpdrill-validate-") as tmp:
        try:
            drift = compute_drift(exercise, reference, Path(tmp))
        except TestGenError as exc:
            return [Issue("error", f"cannot regenerate hidden tests: {exc}")]
        problem = _drift_problem(drift, hash_files(group_dir(exercise, TestGroup.HIDDEN)))
        if problem is None:
            return []
        if accept:
            install(exercise, Path(tmp), drift)
            return [Issue("warning", f"accepted: {problem}; tests/{MANIFEST} updated")]
    return [Issue("error", f"{problem} (or rerun with --accept to record the regenerated tests)")]


def _drift_problem(drift: Drift, on_disk: dict[str, str]) -> str | None:
    if drift.manifest is None:
        return f"tests/{MANIFEST} is missing; run `cpdrill build-tests`"
    if drift.inputs_changed:
        return (
            "gen.py, the solution, the harness, tests.generate or a hand-written hidden input "
            f"changed since tests/{MANIFEST} was written; run `cpdrill build-tests`"
        )
    if drift.changed_files:
        return f"regenerated tests differ from the manifest ({describe_files(drift.changed_files)})"
    stale = sorted(differences(drift.manifest.files, on_disk))
    if stale:
        return (
            f"tests/hidden/ does not match the manifest ({describe_files(stale)}); "
            "run `cpdrill build-tests`"
        )
    return None


def _stress_issues(exercise: Exercise, reference: Language, solution: str) -> list[Issue]:
    try:
        result = run_stress(exercise, reference, solution, reference)
    except StressError as exc:
        return [Issue("error", f"stress: {exc}")]
    if result.mismatch is None:
        return []
    m = result.mismatch
    return [
        Issue(
            "error",
            f"stress: solution and brute disagree on seed {m.seed} ({m.verdict}: {m.message})\n"
            f"input:\n{m.input.decode(errors='replace')[:2000]}",
        )
    ]
