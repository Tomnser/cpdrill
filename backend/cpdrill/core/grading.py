"""Attempt facts → review grade (PLAN.md §5). Pure; the first matching rule wins, worst first."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

Outcome = Literal["ac", "gave_up", "timeout"]


class Grade(StrEnum):
    AGAIN = "again"
    HARD = "hard"
    GOOD = "good"
    EASY = "easy"


@dataclass(frozen=True)
class AttemptFacts:
    outcome: Outcome
    hints_used: int
    socratic_reviews: int
    """AI reviews asked for before the end; each counts as one hint."""
    failed_submits: int
    """Submits with a non-AC verdict, CE included. Runs never count."""
    first_submit_ac: bool
    elapsed_ms: int | None
    """Wall time from unlock to the end; None if the editor was never unlocked."""
    target_minutes: int


def grade(facts: AttemptFacts) -> Grade:
    if facts.outcome != "ac":
        return Grade.AGAIN
    hints = facts.hints_used + facts.socratic_reviews
    if hints >= 2 or facts.failed_submits >= 2:
        return Grade.HARD
    in_time = facts.elapsed_ms is not None and facts.elapsed_ms <= facts.target_minutes * 60_000
    if facts.first_submit_ac and hints == 0 and in_time:
        return Grade.EASY
    return Grade.GOOD
