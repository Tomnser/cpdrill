"""The template library over HTTP: save on AC, version history, export, the review lock."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES, FakeClock, call, make_client, open_attempt

pytestmark = pytest.mark.needs_compiler

SUM_SOLUTION = (FIXTURES / "basics" / "fx-sum" / "solution.cpp").read_text()
GATED_SOLUTION = (FIXTURES / "stl" / "fx-gated" / "solution.cpp").read_text()
SUM_V2 = SUM_SOLUTION.replace("long long sum = 0;", "long long sum = 0;  // v2")


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def client(tmp_path: Path, clock: FakeClock) -> TestClient:
    return make_client(tmp_path, FIXTURES, clock=clock)


def solve(client: TestClient, exercise_id: str, code: str) -> int:
    attempt = open_attempt(client, exercise_id)
    result = call(client, "POST", f"/api/attempts/{attempt}/submit", code=code)
    assert result["verdict"] == "AC"
    return attempt


def save(client: TestClient, attempt: int, expect: int = 200) -> Any:
    return call(client, "POST", f"/api/attempts/{attempt}/library", expect)


def test_saving_an_accepted_attempt_adds_versions(client: TestClient, clock: FakeClock) -> None:
    assert call(client, "GET", "/api/library") == {"sections": []}
    first = solve(client, "fx-sum", SUM_SOLUTION)
    saved = save(client, first)
    assert (saved["version"], saved["created"]) == (1, True)
    assert (saved["entry"]["section"], saved["entry"]["name"]) == ("number-basics", "Running sum")

    # Saving the same code again keeps the current version.
    again = save(client, first)
    assert (again["version"], again["created"]) == (1, False)

    clock.advance(minutes=5)
    call(client, "POST", "/api/exercises/fx-sum/attempts", expect=201)
    second = solve(client, "fx-sum", SUM_V2)
    assert save(client, second)["version"] == 2

    library = call(client, "GET", "/api/library")
    [section] = library["sections"]
    assert (section["section"], section["title"]) == ("number-basics", "Number basics")
    [entry] = section["entries"]
    assert [v["version"] for v in entry["versions"]] == [1, 2]
    assert [v["code"] for v in entry["versions"]] == [SUM_SOLUTION, SUM_V2]
    assert entry["versions"][0]["exercise_title"] == "Fixture sum"


def test_only_accepted_attempts_with_an_entry_can_be_saved(client: TestClient) -> None:
    attempt = open_attempt(client, "fx-sum")
    call(client, "POST", f"/api/attempts/{attempt}/submit", code="int main() {}")
    save(client, attempt, expect=409)
    call(client, "POST", f"/api/attempts/{attempt}/give-up")
    save(client, attempt, expect=409)  # given up, not accepted

    no_entry = open_attempt(client, "fx-add")
    save(client, no_entry, expect=409)
    save(client, 999, expect=404)


def test_export_uses_the_current_versions(client: TestClient, clock: FakeClock) -> None:
    save(client, solve(client, "fx-sum", SUM_SOLUTION))
    clock.advance(minutes=5)
    call(client, "POST", "/api/exercises/fx-sum/attempts", expect=201)
    save(client, solve(client, "fx-sum", SUM_V2))

    markdown = client.get("/api/library/export.md")
    assert markdown.status_code == 200
    assert markdown.headers["content-type"].startswith("text/markdown")
    assert 'filename="cpdrill-notebook.md"' in markdown.headers["content-disposition"]
    assert "## Number basics\n\n### Running sum\n" in markdown.text
    assert "// v2" in markdown.text

    latex = client.get("/api/library/export.tex")
    assert latex.status_code == 200
    assert "\\subsection{Running sum}" in latex.text
    assert latex.text.count("\\begin{lstlisting}") == 1
    assert "// v2" in latex.text

    assert client.get("/api/library/export.pdf").status_code == 422


def test_the_library_is_locked_during_a_review(client: TestClient, clock: FakeClock) -> None:
    solved = solve(client, "fx-sum", SUM_SOLUTION)

    # fx-gated is an SRS exercise: giving up makes it due tomorrow.
    gated = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    call(client, "POST", f"/api/attempts/{gated['id']}/give-up")
    clock.advance(days=1)
    review = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    assert review["blank_rewrite"] is True

    locked = client.get("/api/library")
    assert locked.status_code == 423
    assert "Fixture gated sum" in locked.json()["detail"]
    assert client.get("/api/library/export.md").status_code == 423
    save(client, solved, expect=423)

    call(client, "POST", f"/api/attempts/{review['id']}/give-up")
    assert save(client, solved)["version"] == 1
    assert client.get("/api/library").status_code == 200


def test_a_drill_review_unlocks_the_library_at_its_deadline(
    client: TestClient, clock: FakeClock
) -> None:
    gated = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    call(client, "POST", f"/api/attempts/{gated['id']}/give-up")
    clock.advance(days=1)
    call(client, "POST", "/api/drills", expect=201, tracks=["stl"], count=1, minutes_each=5)
    assert client.get("/api/library").status_code == 423
    clock.advance(minutes=6)
    assert client.get("/api/library").status_code == 200


def test_library_entry_is_withheld_with_a_disguised_technique(client: TestClient) -> None:
    detail = call(client, "GET", "/api/exercises/fx-disguised")
    assert (detail["technique"], detail["library"]) == (None, None)
    attempt = open_attempt(client, "fx-disguised")
    call(client, "POST", f"/api/attempts/{attempt}/give-up")
    detail = call(client, "GET", "/api/exercises/fx-disguised")
    assert detail["library"] == {"section": "range-queries", "name": "Prefix table"}
    assert call(client, "GET", "/api/exercises/fx-sum")["library"]["name"] == "Running sum"


def test_an_accepted_review_unlocks_the_library(client: TestClient, clock: FakeClock) -> None:
    gated = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    call(client, "POST", f"/api/attempts/{gated['id']}/give-up")
    clock.advance(days=1)
    review = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    choices = review["questions"][0]["choices"]
    call(
        client, "POST", f"/api/attempts/{review['id']}/answers/0", choice=choices.index("long long")
    )
    call(client, "POST", f"/api/attempts/{review['id']}/answers/1", text="long long")
    call(client, "POST", f"/api/attempts/{review['id']}/unlock")
    assert client.get("/api/library").status_code == 423
    result = call(client, "POST", f"/api/attempts/{review['id']}/submit", code=GATED_SOLUTION)
    assert result["verdict"] == "AC"
    assert client.get("/api/library").status_code == 200
