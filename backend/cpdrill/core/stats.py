"""Dashboard arithmetic over plain values (PLAN.md §6). Pure."""

from __future__ import annotations

import statistics
from collections.abc import Iterable
from datetime import date, timedelta


def streak(ac_days: Iterable[date], today: date) -> int:
    """Consecutive local days with at least one AC, ending today.

    A day without an AC yet does not break the streak until it is over, so the count may end
    yesterday.
    """
    days = set(ac_days)
    day = today if today in days else today - timedelta(1)
    count = 0
    while day in days:
        count += 1
        day -= timedelta(1)
    return count


def median_ms(values: Iterable[int]) -> int | None:
    data = list(values)
    return round(statistics.median(data)) if data else None
