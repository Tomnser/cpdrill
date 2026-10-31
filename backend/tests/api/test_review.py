"""SRS over HTTP: grading on end, the due-review rule, blank rewrite, timer, dashboard."""

from __future__ import annotations

import shutil
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES, FakeClock, call, make_client

GATED_SOLUTION = (FIXTURES / "stl" / "fx-gated" / "solution.cpp").read_text()
ADD_SIGNATURE = "long long add(long long a, long long b)"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def exercises(tmp_path: Path) -> Path:
    """The fixtures, with the function exercise turned into an SRS one."""
    root = tmp_path / "exercises"
    shutil.copytree(FIXTURES, root)
    spec = root / "basics" / "fx-add" / "exercise.yaml"
    spec.write_text(spec.read_text() + "srs: true\n")
    return root


@pytest.fixture
def client(tmp_path: Path, exercises: Path, clock: FakeClock) -> TestClient:
    return make_client(tmp_path, exercises, clock=clock)


def current(client: TestClient, exercise_id: str) -> Any:
    return call(client, "GET", f"/api/exercises/{exercise_id}/attempt")


def start(client: TestClient, exercise_id: str) -> dict[str, Any]:
    attempt: dict[str, Any] = call(
        client, "POST", f"/api/exercises/{exercise_id}/attempts", expect=201
    )
    return attempt


def give_up(client: TestClient, attempt_id: int) -> dict[str, Any]:
    result: dict[str, Any] = call(client, "POST", f"/api/attempts/{attempt_id}/give-up")
    return result


def summary(client: TestClient, exercise_id: str) -> dict[str, Any]:
    listing = call(client, "GET", "/api/exercises")["exercises"]
    found: dict[str, Any] = next(e for e in listing if e["id"] == exercise_id)
    return found


def pass_gate(client: TestClient, attempt: dict[str, Any]) -> None:
    """Answer fx-gated's questions correctly, whatever order the choices are shown in."""
    choices = attempt["questions"][0]["choices"]
    aid = attempt["id"]
    call(client, "POST", f"/api/attempts/{aid}/answers/0", choice=choices.index("long long"))
    call(client, "POST", f"/api/attempts/{aid}/answers/1", text="long long")
    call(client, "POST", f"/api/attempts/{aid}/unlock")


def test_giving_up_schedules_a_review_for_tomorrow(client: TestClient, clock: FakeClock) -> None:
    practice = start(client, "fx-gated")
    assert (practice["mode"], practice["blank_rewrite"]) == ("practice", False)
    assert practice["code"].startswith("#include")  # the starter
    ended = give_up(client, practice["id"])
    assert (ended["status"], ended["grade"]) == ("gave_up", "again")
    assert (summary(client, "fx-gated")["status"], summary(client, "fx-gated")["due"]) == (
        "attempted",
        False,
    )
    # Not due yet: the finished attempt stays current.
    assert current(client, "fx-gated")["id"] == practice["id"]

    clock.advance(days=1)
    assert summary(client, "fx-gated")["due"] is True
    assert current(client, "fx-gated") is None  # the finished attempt is not shown again
    review = start(client, "fx-gated")
    assert (review["mode"], review["blank_rewrite"], review["status"]) == ("review", True, "locked")
    assert review["code"] == ""  # stdio: an empty editor, not the starter
    question = review["questions"][0]
    assert sorted(question["choices"]) == ["int", "long long", "short"]
    assert question["answered"] is False

    pass_gate(client, review)
    graded = give_up(client, review["id"])
    assert graded["grade"] == "again"
    # Rescheduled for tomorrow, so today the finished review is shown.
    assert current(client, "fx-gated")["id"] == review["id"]
    assert summary(client, "fx-gated")["due"] is False


def test_review_shuffles_choices_and_maps_answers(client: TestClient, clock: FakeClock) -> None:
    give_up(client, start(client, "fx-gated")["id"])
    seen = set()
    for _ in range(12):
        clock.advance(days=1)
        review = start(client, "fx-gated")
        choices = review["questions"][0]["choices"]
        seen.add(tuple(choices))
        right = choices.index("long long")
        answered = call(client, "POST", f"/api/attempts/{review['id']}/answers/0", choice=right)
        assert answered["questions"][0]["correct"] is True
        assert answered["questions"][0]["correct_choice"] == right
        give_up(client, review["id"])
    assert len(seen) > 1


def test_function_review_starts_from_the_signature(client: TestClient, clock: FakeClock) -> None:
    practice = start(client, "fx-add")
    assert "return a - a" in practice["code"]  # starter.cpp
    give_up(client, practice["id"])
    clock.advance(days=1)
    review = start(client, "fx-add")
    assert review["mode"] == "review"
    assert review["code"] == f"{ADD_SIGNATURE} {{\n}}\n"
    # The draft wins once there is one.
    call(client, "PUT", f"/api/attempts/{review['id']}/draft", expect=204, code="wip")
    assert current(client, "fx-add")["code"] == "wip"


def test_open_attempt_on_a_due_exercise_is_kept(client: TestClient, clock: FakeClock) -> None:
    give_up(client, start(client, "fx-gated")["id"])
    practice = start(client, "fx-gated")  # same day: not due, so practice
    assert practice["mode"] == "practice"
    clock.advance(days=3)
    assert summary(client, "fx-gated")["due"] is True
    shown = current(client, "fx-gated")
    assert (shown["id"], shown["mode"]) == (practice["id"], "practice")
    call(client, "POST", "/api/exercises/fx-gated/attempts", expect=409)
    # Ending it grades it and reschedules the card.
    give_up(client, practice["id"])
    assert summary(client, "fx-gated")["due"] is False


def test_non_srs_exercise_is_never_due(client: TestClient, clock: FakeClock) -> None:
    give_up(client, start(client, "fx-sum")["id"])
    clock.advance(days=30)
    assert summary(client, "fx-sum")["due"] is False
    assert current(client, "fx-sum")["status"] == "gave_up"
    assert start(client, "fx-sum")["mode"] == "practice"


@pytest.mark.needs_compiler
def test_accepted_submit_grades_and_times_the_attempt(client: TestClient, clock: FakeClock) -> None:
    attempt = start(client, "fx-gated")
    clock.advance(minutes=2)  # reading the questions is not timed
    pass_gate(client, attempt)
    clock.advance(minutes=3)
    result = call(client, "POST", f"/api/attempts/{attempt['id']}/submit", code=GATED_SOLUTION)
    assert result["verdict"] == "AC"
    solved = current(client, "fx-gated")
    assert (solved["status"], solved["grade"], solved["elapsed_ms"]) == ("solved", "easy", 180_000)
    assert solved["target_minutes"] == 10
    assert summary(client, "fx-gated")["status"] == "solved"

    # Easy on a new card: due in 4 days.
    clock.advance(days=3)
    assert summary(client, "fx-gated")["due"] is False
    clock.advance(days=1)
    assert summary(client, "fx-gated")["due"] is True

    review = start(client, "fx-gated")
    pass_gate(client, review)
    for _ in range(2):
        call(client, "POST", f"/api/attempts/{review['id']}/submit", code="int main() {}")
    call(client, "POST", f"/api/attempts/{review['id']}/submit", code=GATED_SOLUTION)
    assert current(client, "fx-gated")["grade"] == "hard"


@pytest.mark.needs_compiler
def test_dashboard(client: TestClient, clock: FakeClock) -> None:
    empty = call(client, "GET", "/api/dashboard")
    assert (empty["due"], empty["streak_days"], empty["techniques"]) == ([], 0, [])
    assert [t["name"] for t in empty["tracks"]] == ["basics", "stl", "algorithms"]
    assert len(empty["upcoming"]) == 7

    # Day 1: solve fx-gated in 4 minutes (easy: due in 4 days), give up fx-disguised.
    attempt = start(client, "fx-gated")
    pass_gate(client, attempt)
    clock.advance(minutes=4)
    call(client, "POST", f"/api/attempts/{attempt['id']}/submit", code=GATED_SOLUTION)
    give_up(client, start(client, "fx-disguised")["id"])

    day1 = call(client, "GET", "/api/dashboard")
    assert day1["streak_days"] == 1
    assert day1["reasoning_correct"] == day1["reasoning_answered"] == 1
    assert day1["techniques"] == [{"technique": "Arithmetic", "solves": 1, "median_ms": 240_000}]
    upcoming = {d["date"]: d["count"] for d in day1["upcoming"]}
    assert list(upcoming.values()) == [1, 0, 0, 1, 0, 0, 0]  # disguised tomorrow, gated in 4 days
    stl = next(t for t in day1["tracks"] if t["name"] == "stl")
    assert (stl["total"], stl["attempted"], stl["solved"]) == (1, 1, 1)
    # The disguised exercise is revealed by giving up, so its tag now counts.
    tags = {t["name"]: (t["total"], t["attempted"], t["solved"]) for t in day1["tags"]}
    assert tags == {"prefix-sums": (1, 1, 0)}

    clock.advance(days=1)
    day2 = call(client, "GET", "/api/dashboard")
    assert [d["exercise_id"] for d in day2["due"]] == ["fx-disguised"]
    assert day2["streak_days"] == 1  # no AC yet today, but the day is not over
    clock.advance(days=1)
    assert call(client, "GET", "/api/dashboard")["streak_days"] == 0


def test_dashboard_hides_disguised_tags(client: TestClient) -> None:
    start(client, "fx-disguised")  # open, not finished: still disguised
    tags = call(client, "GET", "/api/dashboard")["tags"]
    assert tags == []


def card_due_on(client: TestClient, clock: FakeClock, exercise_id: str) -> int | None:
    """Days from today until the exercise is due (checked over the next 30 days)."""
    start_at = clock.now
    try:
        for days in range(31):
            clock.now = start_at + timedelta(days=days)
            if summary(client, exercise_id)["due"]:
                return days
        return None
    finally:
        clock.now = start_at


@pytest.mark.needs_compiler
def test_a_card_that_is_not_due_only_moves_earlier(client: TestClient, clock: FakeClock) -> None:
    first = start(client, "fx-gated")
    pass_gate(client, first)
    call(client, "POST", f"/api/attempts/{first['id']}/submit", code=GATED_SOLUTION)
    assert current(client, "fx-gated")["grade"] == "easy"
    assert card_due_on(client, clock, "fx-gated") == 4

    # Solving again early (easy) does not push the review back.
    clock.advance(days=1)
    again = start(client, "fx-gated")
    assert (again["mode"], again["blank_rewrite"]) == ("practice", False)
    pass_gate(client, again)
    call(client, "POST", f"/api/attempts/{again['id']}/submit", code=GATED_SOLUTION)
    assert current(client, "fx-gated")["grade"] == "easy"  # graded, but the card is unchanged
    assert card_due_on(client, clock, "fx-gated") == 3

    # Hard (two hints) early would push it to day 6; it is capped at the current due date.
    hard = start(client, "fx-gated")
    pass_gate(client, hard)
    for _ in range(2):
        call(client, "POST", f"/api/attempts/{hard['id']}/hints")
    call(client, "POST", f"/api/attempts/{hard['id']}/submit", code=GATED_SOLUTION)
    assert current(client, "fx-gated")["grade"] == "hard"
    assert card_due_on(client, clock, "fx-gated") == 3

    # Giving up early pulls it forward to tomorrow.
    give_up(client, start(client, "fx-gated")["id"])
    assert card_due_on(client, clock, "fx-gated") == 1


def test_a_new_card_is_created_whatever_the_grade(client: TestClient, clock: FakeClock) -> None:
    give_up(client, start(client, "fx-gated")["id"])
    assert card_due_on(client, clock, "fx-gated") == 1
