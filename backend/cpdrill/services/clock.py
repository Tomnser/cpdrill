"""Time for the services: injectable, so tests can move it; stored as UTC, bucketed by local day."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime

Clock = Callable[[], datetime]
"""Returns an aware datetime."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def stamp(moment: datetime) -> str:
    """Stored form: UTC, milliseconds (the browser compares a draft's save time with its own)."""
    return moment.astimezone(UTC).isoformat(timespec="milliseconds")


def local_date(moment: datetime | str) -> date:
    """The calendar day on this machine: due dates and streaks follow the user's days."""
    parsed = datetime.fromisoformat(moment) if isinstance(moment, str) else moment
    return parsed.astimezone().date()


def elapsed_ms(start: str | None, end: str) -> int | None:
    if start is None:
        return None
    delta = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    return max(0, round(delta.total_seconds() * 1000))
