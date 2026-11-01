from __future__ import annotations

from typing import Any

import pytest

from cpdrill.core.grading import AttemptFacts, Grade, grade

MINUTE = 60_000


def facts(**fields: Any) -> AttemptFacts:
    base: dict[str, Any] = {
        "outcome": "ac",
        "hints_used": 0,
        "socratic_reviews": 0,
        "failed_submits": 0,
        "first_submit_ac": True,
        "elapsed_ms": 5 * MINUTE,
        "target_minutes": 10,
    }
    return AttemptFacts(**{**base, **fields})


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({}, Grade.EASY),
        ({"elapsed_ms": 10 * MINUTE}, Grade.EASY),  # exactly on target still counts
        ({"elapsed_ms": 10 * MINUTE + 1}, Grade.GOOD),
        ({"hints_used": 1}, Grade.GOOD),
        ({"failed_submits": 1, "first_submit_ac": False}, Grade.GOOD),
        ({"hints_used": 2}, Grade.HARD),
        ({"failed_submits": 2, "first_submit_ac": False}, Grade.HARD),
        ({"hints_used": 1, "failed_submits": 1, "first_submit_ac": False}, Grade.GOOD),
        # A Socratic AI review counts as one hint.
        ({"socratic_reviews": 1}, Grade.GOOD),
        ({"socratic_reviews": 2}, Grade.HARD),
        ({"hints_used": 1, "socratic_reviews": 1}, Grade.HARD),
        ({"outcome": "gave_up"}, Grade.AGAIN),
        ({"outcome": "timeout", "hints_used": 0}, Grade.AGAIN),
        ({"outcome": "gave_up", "hints_used": 3}, Grade.AGAIN),  # worst rule wins
        ({"elapsed_ms": None}, Grade.GOOD),
    ],
)
def test_rules(fields: dict[str, Any], expected: Grade) -> None:
    assert grade(facts(**fields)) is expected
