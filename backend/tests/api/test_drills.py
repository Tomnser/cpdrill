"""Drill mode over HTTP: queue, countdown and timeout, skip, next, end, summary."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES, FakeClock, call, make_client

SUM_SOLUTION = (FIXTURES / "basics" / "fx-sum" / "solution.cpp").read_text()


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def client(tmp_path: Path, clock: FakeClock) -> TestClient:
    return make_client(tmp_path, FIXTURES, clock=clock)


def start_drill(client: TestClient, expect: int = 201, **body: Any) -> Any:
    return call(client, "POST", "/api/drills", expect, **body)


def drill_call(client: TestClient, drill: dict[str, Any], action: str, expect: int = 200) -> Any:
    return call(client, "POST", f"/api/drills/{drill['id']}/{action}", expect)


def attempt(client: TestClient, exercise_id: str) -> Any:
    return call(client, "GET", f"/api/exercises/{exercise_id}/attempt")


def test_countdown_timeout_and_skip(client: TestClient, clock: FakeClock) -> None:
    assert call(client, "GET", "/api/drills/active") is None
    drill = start_drill(client, tracks=["basics"], count=5, minutes_each=10)
    assert {i["exercise_id"] for i in drill["items"]} == {"fx-add", "fx-sum"}
    assert drill["current"] == 0
    first, second = drill["items"]
    assert (first["status"], second["status"], second["attempt_id"]) == ("active", "pending", None)

    shown = attempt(client, first["exercise_id"])
    assert (shown["id"], shown["mode"], shown["drill_id"]) == (
        first["attempt_id"],
        "drill",
        drill["id"],
    )
    deadline = datetime.fromisoformat(shown["deadline_at"])
    assert deadline - datetime.fromisoformat(shown["started_at"]) == timedelta(minutes=10)

    assert call(client, "GET", "/api/drills/active")["id"] == drill["id"]
    start_drill(client, expect=409, count=1)
    drill_call(client, drill, "next", expect=409)  # still open: solve or skip

    clock.advance(minutes=10, seconds=1)
    timed_out = call(client, "GET", f"/api/drills/{drill['id']}")["items"][0]
    assert (timed_out["status"], timed_out["elapsed_ms"]) == ("timeout", 600_000)
    ended = attempt(client, first["exercise_id"])
    assert (ended["status"], ended["grade"], ended["ended_at"]) == (
        "timeout",
        "again",
        shown["deadline_at"],
    )
    call(client, "POST", f"/api/attempts/{ended['id']}/give-up", expect=409)

    moved = drill_call(client, drill, "next")
    assert (moved["current"], moved["items"][1]["status"]) == (1, "active")
    skipped = drill_call(client, drill, "skip")
    assert skipped["current"] is None
    assert skipped["ended_at"] is not None
    assert [i["status"] for i in skipped["items"]] == ["timeout", "gave_up"]
    assert skipped["solved"] == 0
    assert call(client, "GET", "/api/drills/active") is None
    drill_call(client, drill, "skip", expect=409)


def test_exercises_with_open_attempts_are_left_out(client: TestClient) -> None:
    call(client, "POST", "/api/exercises/fx-sum/attempts", expect=201)
    drill = start_drill(client, tracks=["basics"], count=5)
    assert [i["exercise_id"] for i in drill["items"]] == ["fx-add"]
    ended = drill_call(client, drill, "end")
    assert ended["items"][0]["status"] == "gave_up"
    # fx-sum is still open, so fx-add is again the only candidate.
    assert [i["exercise_id"] for i in start_drill(client, tracks=["basics"])["items"]] == ["fx-add"]


def test_drill_adopts_an_attempt_opened_meanwhile(client: TestClient) -> None:
    drill = start_drill(client, tracks=["basics"], count=2, minutes_each=5)
    later = drill["items"][1]["exercise_id"]
    opened = call(client, "POST", f"/api/exercises/{later}/attempts", expect=201)
    moved = drill_call(client, drill, "skip")
    assert moved["items"][1]["attempt_id"] == opened["id"]
    adopted = attempt(client, later)
    assert (adopted["mode"], adopted["drill_id"]) == ("practice", drill["id"])
    assert adopted["deadline_at"] is not None


def test_end_leaves_remaining_items_pending(client: TestClient) -> None:
    drill = start_drill(client, count=3)
    ended = drill_call(client, drill, "end")
    assert [i["status"] for i in ended["items"]] == ["gave_up", "pending", "pending"]
    assert ended["current"] is None


def test_invalid_drills(client: TestClient) -> None:
    start_drill(client, expect=422, tags=["no-such-tag"])
    start_drill(client, expect=422, count=0)
    start_drill(client, expect=422, tracks=["nope"])
    # A disguised exercise's tags are not usable as a filter until it is revealed.
    start_drill(client, expect=422, tags=["prefix-sums"])
    call(client, "GET", "/api/drills/99", expect=404)


@pytest.mark.needs_compiler
def test_solving_in_a_drill(client: TestClient, clock: FakeClock) -> None:
    call(client, "POST", "/api/exercises/fx-add/attempts", expect=201)  # keep fx-add out
    drill = start_drill(client, tracks=["basics"], count=2, minutes_each=10)
    assert [i["exercise_id"] for i in drill["items"]] == ["fx-sum"]
    pos = drill["current"]
    aid = drill["items"][pos]["attempt_id"]
    call(client, "POST", f"/api/attempts/{aid}/submit", code="int main() {}")
    clock.advance(minutes=4)
    call(client, "POST", f"/api/attempts/{aid}/submit", code=SUM_SOLUTION)
    item = call(client, "GET", f"/api/drills/{drill['id']}")["items"][pos]
    assert (item["status"], item["verdicts"], item["elapsed_ms"]) == (
        "solved",
        ["WA", "AC"],
        240_000,
    )
    finished = drill_call(client, drill, "next")
    assert (finished["solved"], finished["current"]) == (1, None)


@pytest.mark.needs_compiler
def test_submit_after_the_deadline_does_not_solve(client: TestClient, clock: FakeClock) -> None:
    call(client, "POST", "/api/exercises/fx-add/attempts", expect=201)  # keep fx-add out
    drill = start_drill(client, tracks=["basics"], count=1, minutes_each=1)
    aid = drill["items"][0]["attempt_id"]
    clock.advance(minutes=2)
    call(client, "POST", f"/api/attempts/{aid}/submit", code=SUM_SOLUTION)
    assert attempt(client, "fx-sum")["status"] == "timeout"


def test_due_exercise_follows_review_rules_in_a_drill(client: TestClient, clock: FakeClock) -> None:
    gave_up = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    call(client, "POST", f"/api/attempts/{gave_up['id']}/give-up")
    clock.advance(days=1)  # fx-gated is due

    drill = start_drill(client, tracks=["stl", "basics"], count=3)
    assert drill["items"][0]["exercise_id"] == "fx-gated"  # due first
    review = attempt(client, "fx-gated")
    assert (review["mode"], review["blank_rewrite"], review["code"]) == ("drill", True, "")
    assert review["questions"][0]["answered"] is False

    # Not due: practice rules, starter included.
    while (current := drill_call(client, drill, "skip"))["current"] is not None:
        item = current["items"][current["current"]]
        shown = attempt(client, item["exercise_id"])
        assert (shown["mode"], shown["blank_rewrite"]) == ("drill", False)
        if item["exercise_id"] == "fx-add":
            assert "return a - a" in shown["code"]


@pytest.mark.needs_compiler
def test_drill_grade_time_runs_from_start_coding(client: TestClient, clock: FakeClock) -> None:
    drill = start_drill(client, tracks=["stl"], minutes_each=30)
    gated = attempt(client, "fx-gated")
    assert gated["status"] == "locked"
    clock.advance(minutes=25)  # the countdown runs, the grading clock does not
    aid = gated["id"]
    call(client, "POST", f"/api/attempts/{aid}/answers/0", choice=2)
    call(client, "POST", f"/api/attempts/{aid}/answers/1", text="long long")
    call(client, "POST", f"/api/attempts/{aid}/unlock")
    clock.advance(minutes=2)
    solution = (FIXTURES / "stl" / "fx-gated" / "solution.cpp").read_text()
    call(client, "POST", f"/api/attempts/{aid}/submit", code=solution)
    solved = attempt(client, "fx-gated")
    assert (solved["elapsed_ms"], solved["grade"]) == (120_000, "easy")  # target is 10 minutes
    assert call(client, "GET", f"/api/drills/{drill['id']}")["items"][0]["elapsed_ms"] == 120_000
