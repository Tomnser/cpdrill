from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from cpdrill.core.schema import CheckerKind, CheckerSpec, ExerciseSpec, Kind, Track


def spec(**overrides: Any) -> ExerciseSpec:
    data: dict[str, Any] = {"id": "x", "title": "T", "track": "algorithms", "technique": "DSU"}
    return ExerciseSpec.model_validate({**data, **overrides})


def test_track_dependent_defaults() -> None:
    assert spec(track="basics").srs is False
    assert spec(track="basics").target_minutes == 5
    assert spec(track="stl").srs is True
    algo = spec()
    assert (algo.srs, algo.target_minutes, algo.kind) == (True, 20, Kind.STDIO)
    assert algo.checker.kind is CheckerKind.TOKENS
    assert algo.limits.time_ms == 1000


def test_explicit_values_override_track_defaults() -> None:
    assert spec(track="basics", srs=True, target_minutes=3).srs is True


@pytest.mark.parametrize(
    ("text", "kind", "eps"),
    [("exact", CheckerKind.EXACT, None), ("float:1e-6", CheckerKind.FLOAT, 1e-6)],
)
def test_checker_parsing(text: str, kind: CheckerKind, eps: float | None) -> None:
    parsed = spec(checker=text).checker
    assert (parsed.kind, parsed.eps) == (kind, eps)
    assert CheckerSpec.parse(str(parsed)) == parsed


@pytest.mark.parametrize("text", ["float", "float:-1", "float:abc", "regex", "exact:1"])
def test_bad_checkers_are_rejected(text: str) -> None:
    with pytest.raises(ValueError):
        CheckerSpec.parse(text)


def test_choice_answer_must_be_in_range() -> None:
    question = {"prompt": "?", "choices": ["a", "b"], "answer": 2}
    with pytest.raises(ValidationError, match="out of range"):
        spec(reasoning={"questions": [question]})


def test_free_text_and_choice_questions() -> None:
    reasoning = {
        "require_before_coding": True,
        "questions": [
            {"prompt": "pick", "choices": ["a", "b"], "answer": 1},
            {"prompt": "plan?", "free_text": True},
        ],
    }
    assert len(spec(reasoning=reasoning).reasoning.questions) == 2


def test_gate_without_questions_is_rejected() -> None:
    with pytest.raises(ValidationError, match="no questions"):
        spec(reasoning={"require_before_coding": True})


def test_function_block_matches_kind() -> None:
    with pytest.raises(ValidationError, match="function"):
        spec(kind="function")
    with pytest.raises(ValidationError, match="function"):
        spec(function={"signature": "int f()"})
    assert spec(kind="function", function={"signature": "int f()"}).function is not None


def test_disguised_title_must_not_leak_technique_or_tags() -> None:
    with pytest.raises(ValidationError, match="gives away"):
        spec(reveal_technique=False, title="A DSU puzzle")
    with pytest.raises(ValidationError, match="gives away"):
        spec(reveal_technique=False, title="Graphs in town", tags=["graphs"])
    assert spec(reveal_technique=False, title="Server cluster links", tags=["graphs"])


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        spec(difficulty_level=3)


def test_invalid_id_and_track() -> None:
    with pytest.raises(ValidationError):
        spec(id="Bad_Id")
    with pytest.raises(ValidationError):
        spec(track="geometry")
    assert Track("stl") is Track.STL
