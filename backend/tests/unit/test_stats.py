from __future__ import annotations

from datetime import date, timedelta

from helpers import FIXTURES

from cpdrill.core.exercise import blank_rewrite_code
from cpdrill.core.loader import load_exercise
from cpdrill.core.stats import median_ms, streak

TODAY = date(2026, 3, 2)


def days(*offsets: int) -> list[date]:
    return [TODAY - timedelta(o) for o in offsets]


def test_streak() -> None:
    assert streak([], TODAY) == 0
    assert streak(days(0, 0, 1, 2, 4), TODAY) == 3
    assert streak(days(1, 2), TODAY) == 2  # today is not over yet
    assert streak(days(2, 3), TODAY) == 0


def test_median() -> None:
    assert median_ms([]) is None
    assert median_ms([5, 1, 9]) == 5
    assert median_ms([1000, 2001]) == 1500  # round half to even


def test_blank_rewrite_code() -> None:
    function = load_exercise(FIXTURES / "basics" / "fx-add").spec
    assert blank_rewrite_code(function) == "long long add(long long a, long long b) {\n}\n"
    assert blank_rewrite_code(load_exercise(FIXTURES / "basics" / "fx-sum").spec) == ""
