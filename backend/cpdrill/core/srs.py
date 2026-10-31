"""SM-2 scheduling, Anki-style with four grades (PLAN.md §1.2). Pure.

A card exists once an SRS exercise has finished its first attempt; until then it is new and
never due. `reps` counts consecutive successful reviews and picks the interval formula:

- again: back to a 1-day interval, ease down 0.20, a lapse is counted and `reps` restarts.
- first success: hard 1 day, good 1 day, easy 4 days.
- second success: good 6 days (classic SM-2), hard = interval * 1.2, easy = good * 1.3.
- later: good = interval * ease, hard = interval * 1.2, easy = good * 1.3.

Hard lowers ease by 0.15 and easy raises it by 0.15; ease never drops below 1.3. A success
always lengthens the interval by at least a day, hard never exceeds good, and easy always beats
good. Intervals are capped at a year.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta

from cpdrill.core.grading import Grade

INITIAL_EASE = 2.5
MIN_EASE = 1.3
HARD_FACTOR = 1.2
EASY_BONUS = 1.3
FIRST_EASY_DAYS = 4
SECOND_GOOD_DAYS = 6
MAX_INTERVAL_DAYS = 365

EASE_CHANGE: dict[Grade, float] = {
    Grade.AGAIN: -0.20,
    Grade.HARD: -0.15,
    Grade.GOOD: 0.0,
    Grade.EASY: 0.15,
}


@dataclass(frozen=True)
class Card:
    ease: float
    interval_days: int
    reps: int
    lapses: int
    due: date

    def is_due(self, today: date) -> bool:
        return self.due <= today


def new_card(today: date) -> Card:
    return Card(ease=INITIAL_EASE, interval_days=0, reps=0, lapses=0, due=today)


def schedule(card: Card | None, grade: Grade, today: date) -> Card:
    """The card after a review graded `grade` on `today`; `None` is a card never graded before."""
    current = card if card is not None else new_card(today)
    ease = max(MIN_EASE, round(current.ease + EASE_CHANGE[grade], 2))
    if grade is Grade.AGAIN:
        return Card(
            ease=ease, interval_days=1, reps=0, lapses=current.lapses + 1, due=today + timedelta(1)
        )
    interval = min(MAX_INTERVAL_DAYS, _interval(current, grade))
    return replace(
        current,
        ease=ease,
        interval_days=interval,
        reps=current.reps + 1,
        due=today + timedelta(interval),
    )


def _interval(card: Card, grade: Grade) -> int:
    previous = card.interval_days
    if card.reps == 0:
        good = 1
    elif card.reps == 1:
        good = max(previous + 1, SECOND_GOOD_DAYS)
    else:
        good = max(previous + 1, round(previous * card.ease))
    if grade is Grade.GOOD:
        return good
    if grade is Grade.HARD:
        return 1 if card.reps == 0 else min(good, max(previous + 1, round(previous * HARD_FACTOR)))
    if card.reps == 0:
        return FIRST_EASY_DAYS
    return max(good + 1, round(good * EASY_BONUS))
