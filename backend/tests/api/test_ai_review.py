"""AI review over HTTP, with a fake reviewer: no test calls the Anthropic API.

Socratic while the attempt is open (no reference in the prompt, code in the answer rejected,
counted as a hint), full once it has ended; reviews are stored per attempt; the feature is off
without a key.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES, call, make_client, open_attempt

from cpdrill.core.review import FullReview, Prompt, ReviewResult, SocraticReview

pytestmark = pytest.mark.needs_compiler

DISGUISED = FIXTURES / "algorithms" / "fx-disguised"
SOLUTION = (DISGUISED / "solution.cpp").read_text()
WRONG = SOLUTION.replace("long long sum = 0;", "int sum = 1;")
ISSUE = {"region": {"start_line": 7, "end_line": 7}, "severity": "high"}


class FakeReviewer:
    """Answers with canned reviews and records every prompt it was sent."""

    model = "fake-model"

    def __init__(self) -> None:
        self.prompts: list[Prompt] = []
        self.socratic_question = "What is sum before the first box is added?"

    def review(self, prompt: Prompt) -> ReviewResult:
        self.prompts.append(prompt)
        if prompt.mode == "socratic":
            review: SocraticReview | FullReview = SocraticReview.model_validate(
                {
                    "summary": "Look at how sum starts.",
                    "issues": [{**ISSUE, "question": self.socratic_question}],
                }
            )
        else:
            review = FullReview.model_validate(
                {
                    "summary": "Accepted and clean.",
                    "issues": [
                        {
                            "region": {"start_line": 40, "end_line": 0},
                            "severity": "low",
                            "explanation": "Out-of-range region, clamped by the server.",
                            "fix": "\nlong long sum = 0;\n",
                        }
                    ],
                    "complexity": "O(n).",
                    "edge_cases": [],
                    "idioms": ["Fine."],
                    "speed_tips": ["Untie cin from cout."],
                }
            )
        return ReviewResult(model="fake-model-served", review=review)


@pytest.fixture
def reviewer() -> FakeReviewer:
    return FakeReviewer()


@pytest.fixture
def client(tmp_path: Path, reviewer: FakeReviewer) -> TestClient:
    return make_client(tmp_path, FIXTURES, reviewer=reviewer)


def review(client: TestClient, attempt: int, expect: int = 201) -> Any:
    return call(client, "POST", f"/api/attempts/{attempt}/reviews", expect)


def judged(client: TestClient, code: str, action: str = "run") -> int:
    attempt = open_attempt(client, "fx-disguised")
    call(client, "POST", f"/api/attempts/{attempt}/{action}", code=code)
    return attempt


def test_without_a_key_the_review_is_off(tmp_path: Path) -> None:
    client = make_client(tmp_path, FIXTURES)
    assert call(client, "GET", "/api/review/status") == {"enabled": False, "model": None}
    attempt = judged(client, WRONG)
    assert "ANTHROPIC_API_KEY" in review(client, attempt, 503)["detail"]


def test_with_a_key_the_review_is_on_with_the_configured_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-never-sent")
    client = make_client(tmp_path, FIXTURES)
    assert call(client, "GET", "/api/review/status") == {
        "enabled": True,
        "model": "claude-sonnet-5-5",
    }


def test_there_is_nothing_to_review_before_running_code(client: TestClient) -> None:
    attempt = open_attempt(client, "fx-disguised")
    assert "Run or Submit" in review(client, attempt, 409)["detail"]
    assert call(client, "GET", "/api/attempts/999/reviews", 404)
    assert review(client, 999, 404)


def test_an_open_attempt_gets_a_socratic_review_without_the_reference(
    client: TestClient, reviewer: FakeReviewer
) -> None:
    assert call(client, "GET", "/api/review/status") == {"enabled": True, "model": "fake-model"}
    attempt = judged(client, WRONG)
    got = review(client, attempt)

    assert (got["mode"], got["model"], got["attempt_id"]) == (
        "socratic",
        "fake-model-served",
        attempt,
    )
    assert (got["submission_kind"], got["verdict"], got["code"]) == ("run", "WA", WRONG)
    [issue] = got["issues"]
    assert issue == {
        "start_line": 7,
        "end_line": 7,
        "severity": "high",
        "question": reviewer.socratic_question,
        "explanation": None,
        "fix": None,
    }
    assert got["summary"] == "Look at how sum starts."
    assert got["complexity"] is None
    assert got["edge_cases"] == got["idioms"] == got["speed_tips"] == []

    [prompt] = reviewer.prompts
    assert prompt.mode == "socratic"
    sent = prompt.system + prompt.user
    assert "Fixture warehouse totals" in sent
    assert "int sum = 1;" in sent
    assert "Run (the samples and the student's own tests): wrong answer" in sent
    # Disguised: neither the technique, its tags, the reference solution nor the debrief.
    for withheld in ("Prefix sums", "prefix-sums", "long long sum = 0;", "Use long long."):
        assert withheld not in sent

    assert call(client, "GET", f"/api/attempts/{attempt}/reviews") == [got]
    # The exercise is still disguised and the attempt still open.
    assert call(client, "GET", "/api/exercises/fx-disguised")["technique"] is None
    assert call(client, "GET", "/api/exercises/fx-disguised/attempt")["ended_at"] is None


def test_the_same_submission_is_reviewed_once(client: TestClient, reviewer: FakeReviewer) -> None:
    attempt = judged(client, WRONG)
    first = review(client, attempt)
    assert review(client, attempt) == first
    assert len(reviewer.prompts) == 1

    call(client, "POST", f"/api/attempts/{attempt}/run", code=WRONG + "\n")
    second = review(client, attempt)
    assert second["id"] != first["id"]
    assert len(reviewer.prompts) == 2
    listed = call(client, "GET", f"/api/attempts/{attempt}/reviews")
    assert [r["id"] for r in listed] == [second["id"], first["id"]]


def test_a_socratic_review_containing_code_is_discarded(
    client: TestClient, reviewer: FakeReviewer
) -> None:
    attempt = judged(client, WRONG)
    reviewer.socratic_question = "Did you mean\n```cpp\nlong long sum = 0;\n```"
    assert "contained code" in review(client, attempt, 502)["detail"]
    assert call(client, "GET", f"/api/attempts/{attempt}/reviews") == []


def test_an_accepted_attempt_gets_a_full_review_of_the_accepted_code(
    client: TestClient, reviewer: FakeReviewer
) -> None:
    attempt = judged(client, WRONG)
    socratic = review(client, attempt)
    call(client, "POST", f"/api/attempts/{attempt}/submit", code=SOLUTION)
    call(client, "POST", f"/api/attempts/{attempt}/run", code=WRONG)  # after AC: not reviewed

    full = review(client, attempt)
    assert (full["mode"], full["submission_kind"], full["verdict"]) == ("full", "submit", "AC")
    assert full["code"] == SOLUTION
    [issue] = full["issues"]
    last_line = SOLUTION.rstrip("\n").count("\n") + 1
    assert (issue["start_line"], issue["end_line"]) == (1, last_line)
    assert (issue["question"], issue["fix"]) == (None, "long long sum = 0;")
    assert issue["explanation"].startswith("Out-of-range")

    prompt = reviewer.prompts[-1]
    assert prompt.mode == "full"
    for reference in ("Intended technique: Prefix sums", "Use long long.", "long long sum = 0;"):
        assert reference in prompt.user
    listed = call(client, "GET", f"/api/attempts/{attempt}/reviews")
    assert [r["mode"] for r in listed] == ["full", "socratic"]
    assert listed[1] == socratic


def test_giving_up_allows_a_full_review_of_the_last_code(
    client: TestClient, reviewer: FakeReviewer
) -> None:
    attempt = judged(client, WRONG, action="submit")
    call(client, "POST", f"/api/attempts/{attempt}/give-up")
    got = review(client, attempt)
    assert (got["mode"], got["submission_kind"], got["verdict"]) == ("full", "submit", "WA")
    assert got["code"] == WRONG
    assert reviewer.prompts[-1].mode == "full"


def grade_after_ac(client: TestClient, attempt: int) -> str:
    call(client, "POST", f"/api/attempts/{attempt}/submit", code=SOLUTION)
    ended = call(client, "GET", "/api/exercises/fx-disguised/attempt")
    assert (ended["id"], ended["status"]) == (attempt, "solved")
    return str(ended["grade"])


def test_without_a_review_a_quick_first_submit_is_easy(client: TestClient) -> None:
    assert grade_after_ac(client, judged(client, WRONG)) == "easy"


def test_a_socratic_review_counts_as_one_hint(client: TestClient) -> None:
    attempt = judged(client, WRONG)
    review(client, attempt)
    review(client, attempt)  # the stored review again: not a second hint
    assert grade_after_ac(client, attempt) == "good"


def test_two_socratic_reviews_count_as_two_hints(client: TestClient) -> None:
    attempt = judged(client, WRONG)
    review(client, attempt)
    call(client, "POST", f"/api/attempts/{attempt}/run", code=WRONG + "\n")
    review(client, attempt)
    assert grade_after_ac(client, attempt) == "hard"


def test_a_review_and_a_hint_together_are_two_hints(client: TestClient) -> None:
    gated = FIXTURES / "stl" / "fx-gated" / "solution.cpp"
    attempt = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)["id"]
    call(client, "POST", f"/api/attempts/{attempt}/answers/0", choice=2)
    call(client, "POST", f"/api/attempts/{attempt}/answers/1", text="Add them up.")
    call(client, "POST", f"/api/attempts/{attempt}/unlock")
    call(client, "POST", f"/api/attempts/{attempt}/hints")
    call(client, "POST", f"/api/attempts/{attempt}/run", code="int main() {}\n")
    review(client, attempt)
    call(client, "POST", f"/api/attempts/{attempt}/submit", code=gated.read_text())
    assert call(client, "GET", "/api/exercises/fx-gated/attempt")["grade"] == "hard"


def test_a_discarded_review_is_not_a_hint(client: TestClient, reviewer: FakeReviewer) -> None:
    attempt = judged(client, WRONG)
    reviewer.socratic_question = "```"
    review(client, attempt, 502)
    assert grade_after_ac(client, attempt) == "easy"
