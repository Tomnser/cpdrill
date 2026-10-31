"""Drill queue selection (PLAN.md §6). Pure.

Exercises matching the filter are ordered in three groups: due reviews, then never-solved
exercises, then the rest from least to most recently practised. Order inside the first two
groups is random; in the third, ties in practice time are broken at random.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass

from cpdrill.core.schema import Track


@dataclass(frozen=True)
class DrillFilter:
    tracks: frozenset[Track] = frozenset()
    """Empty: every track."""
    tags: frozenset[str] = frozenset()
    """Empty: no tag filter; otherwise an exercise needs at least one of these tags."""


@dataclass(frozen=True)
class Candidate:
    exercise_id: str
    track: Track
    tags: frozenset[str]
    """Only the tags the user may see: a disguised exercise has none until it is revealed."""
    due: bool
    solved: bool
    last_practised: str | None
    """ISO timestamp of the latest attempt's start; None if never practised."""


def matches(candidate: Candidate, drill_filter: DrillFilter) -> bool:
    if drill_filter.tracks and candidate.track not in drill_filter.tracks:
        return False
    return not drill_filter.tags or bool(candidate.tags & drill_filter.tags)


def select_queue(
    candidates: Sequence[Candidate], drill_filter: DrillFilter, count: int, rng: random.Random
) -> list[str]:
    """Up to `count` exercise ids, in drill order."""
    pool = [c for c in candidates if matches(c, drill_filter)]
    rng.shuffle(pool)
    due = [c for c in pool if c.due]
    unsolved = [c for c in pool if not c.due and not c.solved]
    rest = sorted(
        (c for c in pool if not c.due and c.solved),
        key=lambda c: c.last_practised or "",  # stable sort keeps the shuffled order for ties
    )
    return [c.exercise_id for c in (*due, *unsolved, *rest)][:count]
