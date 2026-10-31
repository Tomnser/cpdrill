from __future__ import annotations

from datetime import date, timedelta

import pytest

from cpdrill.core.grading import Grade
from cpdrill.core.srs import MAX_INTERVAL_DAYS, MIN_EASE, Card, schedule

TODAY = date(2026, 3, 2)


def card(**fields: object) -> Card:
    base: dict[str, object] = {
        "ease": 2.5,
        "interval_days": 10,
        "reps": 3,
        "lapses": 0,
        "due": TODAY,
    }
    return Card(**{**base, **fields})  # type: ignore[arg-type]


def test_first_review_intervals() -> None:
    assert [schedule(None, g, TODAY).interval_days for g in Grade] == [1, 1, 1, 4]
    first = schedule(None, Grade.GOOD, TODAY)
    assert first == Card(ease=2.5, interval_days=1, reps=1, lapses=0, due=TODAY + timedelta(1))
    assert schedule(None, Grade.AGAIN, TODAY).lapses == 1


def test_second_review_uses_six_days() -> None:
    second = schedule(schedule(None, Grade.GOOD, TODAY), Grade.GOOD, TODAY + timedelta(1))
    assert (second.interval_days, second.reps) == (6, 2)
    assert second.due == TODAY + timedelta(7)


def test_later_reviews_multiply_by_ease() -> None:
    assert schedule(card(), Grade.GOOD, TODAY).interval_days == 25
    assert schedule(card(), Grade.HARD, TODAY).interval_days == 12
    assert schedule(card(), Grade.EASY, TODAY).interval_days == 32  # round(25 * 1.3)


def test_ease_changes_and_floor() -> None:
    assert schedule(card(), Grade.HARD, TODAY).ease == 2.35
    assert schedule(card(), Grade.EASY, TODAY).ease == 2.65
    assert schedule(card(), Grade.GOOD, TODAY).ease == 2.5
    assert schedule(card(ease=1.35), Grade.AGAIN, TODAY).ease == MIN_EASE


def test_again_resets() -> None:
    lapsed = schedule(card(lapses=2), Grade.AGAIN, TODAY)
    assert lapsed == Card(ease=2.3, interval_days=1, reps=0, lapses=3, due=TODAY + timedelta(1))


@pytest.mark.parametrize("reps", [0, 1, 2, 5])
@pytest.mark.parametrize("interval", [1, 2, 6, 40])
@pytest.mark.parametrize("ease", [1.3, 2.5, 3.1])
def test_grades_are_ordered(reps: int, interval: int, ease: float) -> None:
    before = card(reps=reps, interval_days=interval, ease=ease)
    hard, good, easy = (schedule(before, g, TODAY).interval_days for g in Grade if g != "again")
    assert hard <= good < easy
    if reps > 0:
        assert hard > interval  # a success always lengthens the interval


def test_interval_is_capped() -> None:
    assert schedule(card(interval_days=300), Grade.EASY, TODAY).interval_days == MAX_INTERVAL_DAYS


def test_is_due() -> None:
    assert card(due=TODAY).is_due(TODAY)
    assert card(due=TODAY - timedelta(3)).is_due(TODAY)
    assert not card(due=TODAY + timedelta(1)).is_due(TODAY)
