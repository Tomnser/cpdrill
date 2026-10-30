"""`cpdrill validate`: every check an exercise must pass before it is committed."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from cpdrill.core.exercise import DEBRIEF, STATEMENT, Exercise, Role
from cpdrill.core.judge import Verdict, build_program, judge
from cpdrill.core.languages.base import BuildProfile, Language
from cpdrill.core.loader import discover
from cpdrill.core.scaffold import PLACEHOLDER_MARKER
from cpdrill.core.stress import StressError, run_stress
from cpdrill.core.tests_io import MissingOutputError, TestGroup, load_cases

Level = Literal["error", "warning"]
TEXT_SUFFIXES = {".yaml", ".md", ".cpp", ".py", ".h"}
SLOW_FRACTION = 0.5
"""Warn when the reference solution needs more than this share of the time limit."""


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


def validate_tree(root: Path, reference: Language, *, jobs: int) -> list[Report]:
    registry = discover(root)
    reports = [Report(err.path, None, (Issue("error", err.message),)) for err in registry.errors]

    def one(exercise: Exercise) -> Report:
        return Report(exercise.root, exercise.id, tuple(check_exercise(exercise, reference)))

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        reports += pool.map(one, registry.all())
    return sorted(reports, key=lambda r: r.path)


def check_exercise(exercise: Exercise, reference: Language) -> list[Issue]:
    issues = _content_issues(exercise)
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

    if exercise.spec.stress is not None:
        issues += _stress_issues(exercise, reference, solution)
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
    return issues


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
