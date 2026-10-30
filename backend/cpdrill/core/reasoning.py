"""Reasoning-gate rules, as pure functions over the exercise spec.

Choices may be shown shuffled (review attempts shuffle them so that position is not memorised).
An attempt stores, per question, the displayed order as a list of original choice indices;
free-text questions get an empty list. Answers are always stored as original indices.
"""

from __future__ import annotations

import random

from cpdrill.core.schema import ChoiceQuestion, ExerciseSpec, Question


def choice_order(spec: ExerciseSpec, rng: random.Random | None) -> list[list[int]]:
    """Display order for every question; identity when `rng` is None."""
    order = []
    for question in spec.reasoning.questions:
        if isinstance(question, ChoiceQuestion):
            indices = list(range(len(question.choices)))
            if rng is not None:
                rng.shuffle(indices)
            order.append(indices)
        else:
            order.append([])
    return order


def displayed_order(question: Question, stored: list[int]) -> list[int]:
    """The stored order, or identity if the exercise's choices changed since it was stored."""
    if not isinstance(question, ChoiceQuestion):
        return []
    if sorted(stored) == list(range(len(question.choices))):
        return stored
    return list(range(len(question.choices)))


def gate_is_open(spec: ExerciseSpec, answered: set[int]) -> bool:
    """Coding may start when there is no gate or every question has an answer."""
    reasoning = spec.reasoning
    if not reasoning.require_before_coding:
        return True
    return answered >= set(range(len(reasoning.questions)))
