from __future__ import annotations

from pathlib import Path

import pytest

from cpdrill.core.checkers import CheckerError, CheckResult, check
from cpdrill.core.schema import CheckerSpec


def run(spec: str, expected: bytes, actual: bytes, folder: Path = Path()) -> CheckResult:
    return check(
        CheckerSpec.parse(spec), input=b"", expected=expected, actual=actual, exercise_dir=folder
    )


def test_exact_ignores_trailing_whitespace_and_blank_lines() -> None:
    assert run("exact", b"1 2\n3\n", b"1 2   \r\n3\n\n\n").ok


def test_exact_is_strict_inside_lines() -> None:
    result = run("exact", b"1 2\n3\n", b"1  2\n3\n")
    assert not result.ok
    assert result.message == "line 1: expected '1 2', got '1  2'"


def test_exact_reports_missing_lines() -> None:
    assert run("exact", b"1\n2\n", b"1\n").message == "line 2: expected '2', got <end of output>"


def test_tokens_ignore_layout() -> None:
    assert run("tokens", b"1 2\n3\n", b"1\n2 3").ok
    assert run("tokens", b"1 2 3", b"1 2 4").message == "token 3: expected '3', got '4'"
    assert run("tokens", b"1 2", b"1 2 3").message == "expected 2 tokens, got 3"


@pytest.mark.parametrize(
    ("expected", "actual", "ok"),
    [
        (b"1.0", b"1.0000005", True),  # absolute error
        (b"1e9", b"1000000500", True),  # relative error
        (b"1.0", b"1.01", False),
        (b"YES 0.5", b"YES 0.5000001", True),
        (b"YES", b"NO", False),
        (b"1.0", b"nan", False),
    ],
)
def test_float_tolerance(expected: bytes, actual: bytes, ok: bool) -> None:
    assert run("float:1e-6", expected, actual).ok is ok


CHECKER = """
import sys
expected = open(sys.argv[2]).read().split()
actual = open(sys.argv[3]).read().split()
if actual == ["crash"]:
    raise SystemExit(5)
same = sorted(expected) == sorted(actual)
print("ok" if same else "different multiset")
sys.exit(0 if same else 1)
"""


def test_custom_checker(tmp_path: Path) -> None:
    (tmp_path / "checker.py").write_text(CHECKER, encoding="utf-8")
    assert run("custom", b"1 2 3", b"3 1 2", tmp_path) == CheckResult(True, "ok")
    assert run("custom", b"1 2 3", b"3 1 1", tmp_path) == CheckResult(False, "different multiset")
    with pytest.raises(CheckerError, match="exit 5"):
        run("custom", b"1", b"crash", tmp_path)
