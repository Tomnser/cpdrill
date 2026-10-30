from __future__ import annotations

import random

from helpers import FIXTURES

from cpdrill.core.loader import load_exercise
from cpdrill.core.reasoning import choice_order, displayed_order, gate_is_open

GATED = load_exercise(FIXTURES / "stl" / "fx-gated").spec
UNGATED = load_exercise(FIXTURES / "basics" / "fx-sum").spec


def test_identity_order_without_rng() -> None:
    assert choice_order(GATED, rng=None) == [[0, 1, 2], []]


def test_shuffled_order_is_a_reproducible_permutation() -> None:
    first = choice_order(GATED, rng=random.Random(7))
    assert sorted(first[0]) == [0, 1, 2]
    assert first[1] == []
    assert first == choice_order(GATED, rng=random.Random(7))


def test_stale_stored_order_falls_back_to_identity() -> None:
    question = GATED.reasoning.questions[0]
    assert displayed_order(question, [2, 0, 1]) == [2, 0, 1]
    assert displayed_order(question, [1, 0]) == [0, 1, 2]  # choices changed since stored
    assert displayed_order(GATED.reasoning.questions[1], [0]) == []


def test_gate() -> None:
    assert gate_is_open(UNGATED, set())
    assert not gate_is_open(GATED, {0})
    assert gate_is_open(GATED, {0, 1})
