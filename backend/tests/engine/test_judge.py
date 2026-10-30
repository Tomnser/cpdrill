from __future__ import annotations

from collections.abc import Callable

import pytest

from cpdrill.core.exercise import Exercise
from cpdrill.core.judge import JudgeReport, Verdict, judge
from cpdrill.core.languages.base import BuildProfile
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.tests_io import TestGroup, load_cases

pytestmark = pytest.mark.needs_compiler

Load = Callable[[str], Exercise]

READ = "#include <bits/stdc++.h>\nusing namespace std;\nint main() {\n    int n; cin >> n;\n"


def submit(exercise: Exercise, cpp: CppLanguage, code: str, **kwargs: object) -> JudgeReport:
    cases = load_cases(exercise, TestGroup.SAMPLE) + load_cases(exercise, TestGroup.HIDDEN)
    return judge(exercise, cpp, code, cases, **kwargs)  # type: ignore[arg-type]


def test_reference_solution_is_accepted(fixture_exercise: Load, cpp: CppLanguage) -> None:
    exercise = fixture_exercise("basics/fx-sum")
    report = submit(exercise, cpp, exercise.read_text("solution.cpp"))
    assert report.verdict is Verdict.AC
    assert [o.case.name for o in report.outcomes] == ["01", "edge-01"]


def test_wrong_answer_names_the_token(fixture_exercise: Load, cpp: CppLanguage) -> None:
    code = READ + "    int s = 0, x; while (n--) { cin >> x; s += x; } cout << s;\n}\n"
    report = submit(fixture_exercise("basics/fx-sum"), cpp, code)
    assert report.verdict is Verdict.WA
    sample, hidden = report.outcomes
    assert sample.verdict is Verdict.AC
    assert hidden.verdict is Verdict.WA
    assert hidden.message.startswith("token 1: expected '2000000000000'")


def test_time_limit_exceeded(fixture_exercise: Load, cpp: CppLanguage) -> None:
    code = READ + "    volatile long long x = 0; while (true) x = x + 1;\n}\n"
    report = submit(fixture_exercise("basics/fx-sum"), cpp, code, stop_on_failure=True)
    assert report.verdict is Verdict.TLE
    assert len(report.outcomes) == 1


@pytest.mark.parametrize(
    ("body", "message"),
    [("    abort();\n", "SIGABRT"), ("    return 3;\n", "exit code 3")],
)
def test_runtime_errors(fixture_exercise: Load, cpp: CppLanguage, body: str, message: str) -> None:
    report = submit(fixture_exercise("basics/fx-sum"), cpp, READ + body + "}\n")
    assert report.verdict is Verdict.RE
    assert report.outcomes[0].message == message


def test_compile_error_has_markers(fixture_exercise: Load, cpp: CppLanguage) -> None:
    report = submit(fixture_exercise("basics/fx-sum"), cpp, READ + "    oops;\n}\n")
    assert report.verdict is Verdict.CE
    assert report.outcomes == ()
    assert [(d.file, d.line) for d in report.diagnostics if d.severity == "error"] == [
        ("main.cpp", 5)
    ]


def test_function_exercise_errors_point_into_user_code(
    fixture_exercise: Load, cpp: CppLanguage
) -> None:
    exercise = fixture_exercise("basics/fx-add")
    assert submit(exercise, cpp, exercise.read_text("solution.cpp")).verdict is Verdict.AC

    typo = "long long add(long long a, long long b) {\n    return a + c;\n}\n"
    report = submit(exercise, cpp, typo)
    assert report.verdict is Verdict.CE
    assert [(d.file, d.line) for d in report.diagnostics if d.severity == "error"] == [
        ("user.cpp", 2)
    ]

    wrong_name = "long long plus(long long a, long long b) { return a + b; }\n"
    report = submit(exercise, cpp, wrong_name)
    (error,) = [d for d in report.diagnostics if d.severity == "error"]
    assert (error.file, error.line) == ("user.cpp", 1)
    assert error.message.startswith("harness.cpp:")


def test_memory_limit_is_advisory(fixture_exercise: Load, cpp: CppLanguage) -> None:
    code = READ + (
        "    vector<char> big(64 << 20, 1); long long s = 0, x;\n"
        "    while (n--) { cin >> x; s += x; } cout << s + big[12345] - 1 << '\\n';\n}\n"
    )
    report = submit(fixture_exercise("basics/fx-sum"), cpp, code)
    assert report.verdict is Verdict.AC
    assert all(o.over_memory_limit for o in report.outcomes)


@pytest.mark.parametrize(
    ("access", "report_text"),
    [("v.data()[n + 5]", b"AddressSanitizer"), ("v[n + 5]", b"Assertion '__n < this->size()'")],
)
def test_debug_run_reports_memory_errors(
    fixture_exercise: Load, cpp: CppLanguage, access: str, report_text: bytes
) -> None:
    debug = cpp.toolchain.debug
    if debug is None or debug.family != "gcc":
        pytest.skip("needs GCC sanitizers and libstdc++ assertions")
    code = READ + f"    vector<int> v(n); cout << {access} << '\\n';\n}}\n"
    report = submit(
        fixture_exercise("basics/fx-sum"), cpp, code, profile=BuildProfile.DEBUG, time_factor=5
    )
    assert report.verdict is Verdict.RE
    assert report_text in report.outcomes[0].run.stderr
