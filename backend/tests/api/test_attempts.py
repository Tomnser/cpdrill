"""The reasoned flow over HTTP: gate, hints, give up, debrief, drafts, reveal."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES, call, make_client, open_attempt

pytestmark = pytest.mark.needs_compiler

SOLUTION = (FIXTURES / "stl" / "fx-gated" / "solution.cpp").read_text()


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    """A fresh database per test: attempt state must not leak between tests."""
    return make_client(tmp_path, FIXTURES)


def start(client: TestClient, exercise_id: str) -> dict[str, Any]:
    attempt: dict[str, Any] = call(
        client, "POST", f"/api/exercises/{exercise_id}/attempts", expect=201
    )
    return attempt


def answer(client: TestClient, attempt: int, question: int, expect: int = 200, **body: Any) -> Any:
    return call(client, "POST", f"/api/attempts/{attempt}/answers/{question}", expect, **body)


def pass_gate(client: TestClient) -> int:
    attempt = start(client, "fx-gated")["id"]
    answer(client, attempt, 0, choice=2)
    answer(client, attempt, 1, text="sum in long long")
    call(client, "POST", f"/api/attempts/{attempt}/unlock")
    return int(attempt)


def test_no_attempt_until_started(client: TestClient) -> None:
    assert call(client, "GET", "/api/exercises/fx-sum/attempt") is None
    attempt = start(client, "fx-sum")
    assert (attempt["status"], attempt["gate_required"]) == ("active", False)
    assert attempt["unlocked_at"] == attempt["started_at"]
    assert attempt["code"] == ""  # no starter.cpp
    assert call(client, "GET", "/api/exercises/fx-sum/attempt")["id"] == attempt["id"]
    call(client, "POST", "/api/exercises/fx-sum/attempts", expect=409)
    call(client, "GET", "/api/exercises/nope/attempt", expect=404)
    call(client, "POST", "/api/attempts/999/give-up", expect=404)


def test_gate_locks_coding_until_answered(client: TestClient) -> None:
    attempt = start(client, "fx-gated")
    aid = attempt["id"]
    assert (attempt["status"], attempt["gate_open"], attempt["unlocked_at"]) == (
        "locked",
        False,
        None,
    )
    assert attempt["code"].startswith("#include")  # the starter
    question = attempt["questions"][0]
    assert question["choices"] == ["int", "short", "long long"]
    assert question["correct_choice"] is question["explain"] is None  # no answer leaks

    call(client, "POST", f"/api/attempts/{aid}/run", 409, code=SOLUTION)
    call(client, "POST", f"/api/attempts/{aid}/hints", expect=409)
    call(client, "POST", f"/api/attempts/{aid}/unlock", expect=409)

    wrong = answer(client, aid, 0, choice=0)["questions"][0]
    assert (wrong["chosen"], wrong["correct"], wrong["correct_choice"]) == (0, False, 2)
    assert wrong["explain"] == "Sums reach 2e12."
    answer(client, aid, 0, expect=409, choice=2)  # committed answers are final

    answer(client, aid, 1, expect=422, text="   ")
    answer(client, aid, 5, expect=422, text="x")
    after = answer(client, aid, 1, text="  add in long long  ")
    assert after["questions"][1]["text"] == "add in long long"
    assert (after["gate_open"], after["status"]) == (True, "locked")

    unlocked = call(client, "POST", f"/api/attempts/{aid}/unlock")
    assert unlocked["status"] == "active"
    assert unlocked["unlocked_at"] is not None
    assert (
        call(client, "POST", f"/api/attempts/{aid}/unlock")["unlocked_at"]
        == unlocked["unlocked_at"]
    )
    assert call(client, "POST", f"/api/attempts/{aid}/run", code=SOLUTION)["verdict"] == "AC"


def test_invalid_choice(client: TestClient) -> None:
    aid = start(client, "fx-gated")["id"]
    answer(client, aid, 0, expect=422, choice=3)
    answer(client, aid, 0, expect=422)


def test_hints_unlock_one_at_a_time(client: TestClient) -> None:
    aid = pass_gate(client)
    first = call(client, "POST", f"/api/attempts/{aid}/hints")
    assert (first["hints"], first["hints_total"]) == (["First hint."], 2)
    second = call(client, "POST", f"/api/attempts/{aid}/hints")
    assert second["hints"] == ["First hint.", "Second hint."]
    call(client, "POST", f"/api/attempts/{aid}/hints", expect=409)


def test_accepted_submit_solves_and_opens_debrief(client: TestClient) -> None:
    aid = pass_gate(client)
    call(client, "GET", f"/api/attempts/{aid}/debrief", expect=409)
    call(client, "POST", f"/api/attempts/{aid}/submit", code="int main() {}")
    result = call(client, "POST", f"/api/attempts/{aid}/submit", code=SOLUTION)
    assert result["verdict"] == "AC"

    attempt = call(client, "GET", "/api/exercises/fx-gated/attempt")
    assert (attempt["status"], attempt["submits"], attempt["failed_submits"]) == ("solved", 2, 1)
    debrief = call(client, "GET", f"/api/attempts/{aid}/debrief")
    assert debrief["code"] == SOLUTION
    assert debrief["solution"] == SOLUTION
    assert debrief["debrief"] == "Use long long.\n"
    call(client, "POST", f"/api/attempts/{aid}/give-up", expect=409)

    # A finished attempt stays current until a new one is started; the new one is gated again.
    again = start(client, "fx-gated")
    assert (again["status"], again["questions"][0]["answered"]) == ("locked", False)


def test_give_up_ends_the_attempt(client: TestClient) -> None:
    aid = start(client, "fx-gated")["id"]
    gave_up = call(client, "POST", f"/api/attempts/{aid}/give-up")
    assert gave_up["status"] == "gave_up"
    assert call(client, "GET", f"/api/attempts/{aid}/debrief")["technique"] == "Arithmetic"
    answer(client, aid, 0, expect=409, choice=2)


def test_drafts_are_restored(client: TestClient) -> None:
    aid = open_attempt(client, "fx-sum")
    assert call(client, "GET", "/api/exercises/fx-sum/attempt")["draft_saved_at"] is None
    call(client, "PUT", f"/api/attempts/{aid}/draft", expect=204, code="int main() { /* wip */ }")
    attempt = call(client, "GET", "/api/exercises/fx-sum/attempt")
    assert attempt["code"] == "int main() { /* wip */ }"
    saved_at = datetime.fromisoformat(attempt["draft_saved_at"])
    assert saved_at.tzinfo is not None  # the browser compares it with its own clock
    assert attempt["draft_saved_at"].count(".") == 1  # millisecond precision


def test_disguised_technique_is_revealed_after_the_attempt(client: TestClient) -> None:
    def technique() -> Any:
        listing = call(client, "GET", "/api/exercises")["exercises"]
        return next(e for e in listing if e["id"] == "fx-disguised")["technique"]

    aid = open_attempt(client, "fx-disguised")
    assert technique() is None
    assert call(client, "GET", "/api/exercises/fx-disguised")["tags"] == []
    call(client, "POST", f"/api/attempts/{aid}/give-up")
    assert technique() == "Prefix sums"
    assert call(client, "GET", "/api/exercises/fx-disguised")["tags"] == ["prefix-sums"]
