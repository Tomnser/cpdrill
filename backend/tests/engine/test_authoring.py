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
from cpdrill.core.loader import load_exercise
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


def test_validate_accepts_good_exercises(copied_exercise: Load, cpp: CppLanguage) -> None:
    for name in ("basics/fx-sum", "basics/fx-add"):
        exercise = copied_exercise(name)
        build_tests(exercise, cpp)
        issues = check_exercise(exercise, cpp)
        assert [i for i in issues if i.level == "error"] == [], name


def test_validate_reports_wrong_solution_and_brute_disagreement(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    exercise.path("solution.cpp").write_text(OFF_FOR_THREE)
    messages = [i.message for i in check_exercise(exercise, cpp) if i.level == "error"]
    assert any(m.startswith("gen.py, the solution") for m in messages)
    assert any(m.startswith("solution gets WA on sample/01") for m in messages)
    assert any(m.startswith("stress: solution and brute disagree") for m in messages)


def test_validate_reports_missing_outputs_and_broken_starter(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-add")
    build_tests(exercise, cpp)
    exercise.path("starter.cpp").write_text("long long add(long long a, long long b) {")
    messages = [i.message for i in check_exercise(exercise, cpp) if i.level == "error"]
    assert any(m.startswith("starter does not compile") for m in messages)

    (exercise.root / "tests" / "hidden" / "edge-01.out").unlink()
    messages = [i.message for i in check_exercise(exercise, cpp)]
    assert any("does not match the manifest (edge-01.out)" in m for m in messages)
    assert any("edge-01.in has no .out file; run `cpdrill build-tests`" in m for m in messages)


def test_cli_new_then_validate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ROOT_ENV_VAR, str(tmp_path))
    cli = CliRunner()
    created = cli.invoke(app, ["new", "algorithms/demo"])
    assert created.exit_code == 0, created.output
    assert (tmp_path / "exercises" / "algorithms" / "demo" / "exercise.yaml").exists()

    built = cli.invoke(app, ["build-tests", "algorithms/demo"])
    assert built.exit_code == 0, built.output
    assert "demo: rebuilt (22 files)" in built.output
    again = cli.invoke(app, ["build-tests"])
    assert "demo: up to date (22 files)" in again.output

    checked = cli.invoke(app, ["validate"])
    assert checked.exit_code == 1
    assert "still contains the CPDRILL-PLACEHOLDER marker" in checked.output


def test_validate_requires_wrong_solutions_to_be_rejected(
    copied_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = copied_exercise("basics/fx-sum")
    build_tests(exercise, cpp)
    wrong = exercise.root / "wrong"
    (wrong / "int-sum.cpp").rename(wrong / "int-sum.txt")
    messages = [i.message for i in check_exercise(exercise, cpp) if i.level == "error"]
    assert any(m.startswith("wrong/ has 1 known-wrong solution(s), at least 2") for m in messages)

    # OFF_FOR_THREE fails sample/01 (n = 3) but no hidden test: samples do not count.
    (wrong / "accepted.cpp").write_text("// expect: WA\n" + OFF_FOR_THREE)
    (wrong / "no-header.cpp").write_text(OFF_FOR_THREE)
    off_by_one = exercise.read_text("solution.cpp").replace("sum <<", "sum + 1 <<")
    (wrong / "other-verdict.cpp").write_text("// expect: TLE\n" + off_by_one)
    (wrong / "broken.cpp").write_text("// expect: WA|RE\nint main() {")
    (wrong / "off-by-one.cpp").write_text("// expect: RE|WA\n" + off_by_one)
    messages = sorted(i.message for i in check_exercise(exercise, cpp) if i.level == "error")
    assert [m.split(" ")[0] for m in messages] == [
        "wrong/accepted.cpp", "wrong/broken.cpp", "wrong/no-header.cpp", "wrong/other-verdict.cpp",
    ]  # fmt: skip
    assert messages[0].endswith("passes every hidden test: none catches this bug")
    assert messages[1].startswith("wrong/broken.cpp does not compile")
    assert "must start with a line like `// expect: WA`" in messages[2]
    assert messages[3].startswith("wrong/other-verdict.cpp gets WA on hidden/edge-01, expected TLE")
    infos = [i.message for i in check_exercise(exercise, cpp) if i.level == "info"]
    assert [m.partition(" (")[0] for m in infos] == [
        "wrong/off-by-one.cpp: WA on hidden/edge-01",
        "wrong/skips-last.cpp: WA on hidden/edge-01",
    ]


def test_validate_reports_disguise_leaks(copied_exercise: Load, cpp: CppLanguage) -> None:
    exercise = copied_exercise("algorithms/fx-disguised")
    build_tests(exercise, cpp)
    messages = [i.message for i in check_exercise(exercise, cpp) if "disguised" in i.message]
    assert messages == []

    spec = exercise.path("exercise.yaml")
    spec.write_text(spec.read_text() + 'hints: ["Precompute the prefix sums once."]\n')
    exercise.path("statement.md").write_text("Use prefix-sums.\n")
    messages = [i.message for i in check_exercise(load_exercise(exercise.root), cpp)]
    assert "disguised exercise: statement.md names 'prefix-sums'" in messages
    assert [m for m in messages if m.startswith("disguised exercise: hint")] == [
        "disguised exercise: hint 1 names 'Prefix sums'"
    ]
