"""build-tests, stress and validate: the authoring pipeline."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cpdrill.cli import app
from cpdrill.core.config import ROOT_ENV_VAR
from cpdrill.core.exercise import Exercise
from cpdrill.core.judge import Verdict
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.stress import run_stress
from cpdrill.core.testgen import build_tests
from cpdrill.core.validate import check_exercise

pytestmark = pytest.mark.needs_compiler

Load = Callable[[str], Exercise]

OFF_FOR_THREE = """#include <bits/stdc++.h>
using namespace std;
int main() {
    int n; cin >> n;
    long long s = 0, x;
    for (int i = 0; i < n; ++i) { cin >> x; s += x; }
    cout << s + (n == 3) << '\\n';
}
"""


def test_build_tests_is_deterministic_and_keeps_hand_written(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    hidden = exercise.root / "tests" / "hidden"
    (hidden / "gen-99.in").write_text("stale\n")

    report = build_tests(exercise, cpp)
    assert (report.generated, report.outputs) == (3, 4)
    names = sorted(p.name for p in hidden.iterdir())
    assert names == [
        "edge-01.in", "edge-01.out", "gen-01.in", "gen-01.out",
        "gen-02.in", "gen-02.out", "gen-03.in", "gen-03.out",
    ]  # fmt: skip
    first = {p.name: p.read_bytes() for p in hidden.iterdir()}
    build_tests(exercise, cpp)
    assert first == {p.name: p.read_bytes() for p in hidden.iterdir()}


def test_stress_finds_the_first_mismatch(fixture_exercise: Load, cpp: CppLanguage) -> None:
    exercise = fixture_exercise("basics/fx-sum")
    clean = run_stress(exercise, cpp, exercise.read_text("solution.cpp"), cpp)
    assert (clean.iterations, clean.mismatch) == (20, None)

    seen: list[int] = []
    result = run_stress(exercise, cpp, OFF_FOR_THREE, cpp, iterations=200, on_progress=seen.append)
    assert result.mismatch is not None
    assert result.mismatch.verdict is Verdict.WA
    assert result.mismatch.input.split()[0] == b"3"
    assert seen == list(range(1, result.mismatch.seed + 1))


def test_stress_can_be_stopped(fixture_exercise: Load, cpp: CppLanguage) -> None:
    exercise = fixture_exercise("basics/fx-sum")
    calls: list[int] = []
    result = run_stress(
        exercise,
        cpp,
        exercise.read_text("solution.cpp"),
        cpp,
        on_progress=calls.append,
        should_stop=lambda: len(calls) >= 5,
    )
    assert result.iterations == 5


def test_validate_accepts_good_exercises(fixture_exercise: Load, cpp: CppLanguage) -> None:
    for name in ("basics/fx-sum", "basics/fx-add"):
        issues = check_exercise(fixture_exercise(name), cpp)
        assert [i for i in issues if i.level == "error"] == [], name


def test_validate_reports_wrong_solution_and_brute_disagreement(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    exercise.path("solution.cpp").write_text(OFF_FOR_THREE)
    messages = [i.message for i in check_exercise(exercise, cpp) if i.level == "error"]
    assert any(m.startswith("solution gets WA on sample/01") for m in messages)
    assert any(m.startswith("stress: solution and brute disagree") for m in messages)


def test_validate_reports_missing_outputs_and_broken_starter(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-add")
    exercise.path("starter.cpp").write_text("long long add(long long a, long long b) {")
    messages = [i.message for i in check_exercise(exercise, cpp) if i.level == "error"]
    assert any(m.startswith("starter does not compile") for m in messages)

    (exercise.root / "tests" / "hidden" / "edge-01.out").unlink()
    (message,) = [i.message for i in check_exercise(exercise, cpp)]
    assert "build-tests" in message


def test_cli_new_then_validate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ROOT_ENV_VAR, str(tmp_path))
    cli = CliRunner()
    created = cli.invoke(app, ["new", "algorithms/demo"])
    assert created.exit_code == 0, created.output
    assert (tmp_path / "exercises" / "algorithms" / "demo" / "exercise.yaml").exists()

    built = cli.invoke(app, ["build-tests", "algorithms/demo"])
    assert built.exit_code == 0, built.output
    assert "10 generated, 11 outputs" in built.output

    checked = cli.invoke(app, ["validate"])
    assert checked.exit_code == 1
    assert "still contains the CPDRILL-PLACEHOLDER marker" in checked.output
