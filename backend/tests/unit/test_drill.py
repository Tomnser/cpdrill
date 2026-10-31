from __future__ import annotations

import random

from cpdrill.core.drill import Candidate, DrillFilter, select_queue
from cpdrill.core.schema import Track


def candidate(
    exercise_id: str,
    *,
    track: Track = Track.STL,
    tags: tuple[str, ...] = (),
    due: bool = False,
    solved: bool = False,
    last: str | None = None,
) -> Candidate:
    return Candidate(exercise_id, track, frozenset(tags), due, solved, last)


POOL = [
    candidate("old", solved=True, last="2026-01-01T10:00:00+00:00"),
    candidate("recent", solved=True, last="2026-02-20T10:00:00+00:00"),
    candidate("new1"),
    candidate("due1", solved=True, due=True, last="2026-02-01T10:00:00+00:00"),
    candidate("tried", last="2026-02-25T10:00:00+00:00"),
    candidate("due2", due=True, last="2026-01-15T10:00:00+00:00"),
    candidate("algo", track=Track.ALGORITHMS, tags=("dsu",), solved=True, last="2025-12-01"),
]


def test_groups_in_order() -> None:
    for seed in range(20):
        queue = select_queue(POOL, DrillFilter(), 10, random.Random(seed))
        assert set(queue[:2]) == {"due1", "due2"}
        assert set(queue[2:4]) == {"new1", "tried"}
        assert queue[4:] == ["algo", "old", "recent"]


def test_random_inside_groups() -> None:
    firsts = {select_queue(POOL, DrillFilter(), 10, random.Random(s))[0] for s in range(30)}
    assert firsts == {"due1", "due2"}


def test_count_and_filters() -> None:
    rng = random.Random(1)
    assert len(select_queue(POOL, DrillFilter(), 3, rng)) == 3
    assert select_queue(POOL, DrillFilter(tracks=frozenset({Track.ALGORITHMS})), 5, rng) == ["algo"]
    assert select_queue(POOL, DrillFilter(tags=frozenset({"dsu", "x"})), 5, rng) == ["algo"]
    both = DrillFilter(tracks=frozenset({Track.STL}), tags=frozenset({"dsu"}))
    assert select_queue(POOL, both, 5, rng) == []
