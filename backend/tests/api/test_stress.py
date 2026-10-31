"""Stress jobs and custom tests over HTTP."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES, call, make_client, open_attempt

from cpdrill.services.stress import in_thread

pytestmark = pytest.mark.needs_compiler

SOLUTION = (FIXTURES / "basics" / "fx-sum" / "solution.cpp").read_text()
OFF_FOR_THREE = SOLUTION.replace("cout << sum", "cout << sum + (n == 3)")
CRASH_FOR_THREE = SOLUTION.replace("cout << sum", "if (n == 3) abort();\n    cout << sum")


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return make_client(tmp_path, FIXTURES)


def stress(client: TestClient, attempt: int, code: str, expect: int = 201) -> Any:
    return call(client, "POST", f"/api/attempts/{attempt}/stress", expect, code=code)


def test_a_correct_solution_passes_every_iteration(client: TestClient) -> None:
    attempt = open_attempt(client, "fx-sum")
    assert call(client, "GET", "/api/exercises/fx-sum")["stress_iterations"] == 20
    job = stress(client, attempt, SOLUTION)
    assert (job["status"], job["done"], job["total"], job["mismatch"]) == ("passed", 20, 20, None)
    assert call(client, "GET", f"/api/stress/{job['id']}") == job


def test_a_mismatch_is_shown_and_can_become_a_custom_test(client: TestClient) -> None:
    attempt = open_attempt(client, "fx-sum")
    job = stress(client, attempt, OFF_FOR_THREE)
    assert job["status"] == "failed"
    mismatch = job["mismatch"]
    assert mismatch["verdict"] == "WA"
    assert mismatch["input"].split()[0] == "3"
    assert int(mismatch["actual"]) == int(mismatch["expected"]) + 1
    assert job["done"] == mismatch["seed"]

    saved = call(client, "POST", f"/api/stress/{job['id']}/custom-test", expect=201)
    assert (saved["source"], saved["seed"]) == ("stress", mismatch["seed"])
    assert saved["input"] == mismatch["input"]
    assert saved["expected"] == mismatch["expected"]
    assert call(client, "GET", f"/api/stress/{job['id']}")["saved_test_id"] == saved["id"]
    # Saving the same case twice keeps one copy.
    assert call(client, "POST", f"/api/stress/{job['id']}/custom-test", expect=201) == saved
    assert call(client, "GET", "/api/exercises/fx-sum/custom-tests") == [saved]

    # Run now judges the samples and the saved case, with its data shown.
    run = call(client, "POST", f"/api/attempts/{attempt}/run", code=OFF_FOR_THREE)
    assert run["verdict"] == "WA"
    custom = [t for t in run["tests"] if t["group"] == "custom"]
    assert [(t["name"], t["verdict"]) for t in custom] == [(str(saved["id"]), "WA")]
    assert custom[0]["input"] == saved["input"]
    assert call(client, "POST", f"/api/attempts/{attempt}/run", code=SOLUTION)["verdict"] == "AC"
    # Submit is unchanged: samples and hidden tests only.
    submit = call(client, "POST", f"/api/attempts/{attempt}/submit", code=SOLUTION)
    assert {t["group"] for t in submit["tests"]} == {"sample", "hidden"}


def test_a_crash_can_be_rerun_with_sanitizers(client: TestClient) -> None:
    attempt = open_attempt(client, "fx-sum")
    job = stress(client, attempt, CRASH_FOR_THREE)
    assert (job["status"], job["mismatch"]["verdict"]) == ("failed", "RE")
    saved = call(client, "POST", f"/api/stress/{job['id']}/custom-test", expect=201)
    debug = call(
        client,
        "POST",
        f"/api/attempts/{attempt}/debug",
        code=CRASH_FOR_THREE,
        group="custom",
        name=str(saved["id"]),
    )
    assert [(t["group"], t["verdict"]) for t in debug["tests"]] == [("custom", "RE")]


def test_compile_errors_are_reported(client: TestClient) -> None:
    attempt = open_attempt(client, "fx-sum")
    job = stress(client, attempt, "int main() { return x; }")
    assert (job["status"], job["done"]) == ("ce", 0)
    assert job["user_file"] == "main.cpp"
    assert any(d["severity"] == "error" for d in job["diagnostics"])
    assert "error" in job["compile_log"]
    call(client, "POST", f"/api/stress/{job['id']}/custom-test", expect=409)


def test_stress_needs_a_stress_block_and_an_open_gate(client: TestClient) -> None:
    stress(client, open_attempt(client, "fx-add"), "x", expect=409)
    gated = call(client, "POST", "/api/exercises/fx-gated/attempts", expect=201)
    stress(client, gated["id"], SOLUTION, expect=409)
    call(client, "GET", "/api/stress/999", expect=404)


def test_cancelling_stops_the_job(tmp_path: Path) -> None:
    """The job is started, cancelled before it runs, and then reports `cancelled`."""
    queued: list[Callable[[], None]] = []
    client = make_client(tmp_path, FIXTURES, background=queued.append)
    attempt = open_attempt(client, "fx-sum")
    job = stress(client, attempt, SOLUTION)
    assert (job["status"], job["done"]) == ("building", 0)
    assert call(client, "POST", f"/api/stress/{job['id']}/cancel")["id"] == job["id"]
    queued.pop()()
    assert call(client, "GET", f"/api/stress/{job['id']}")["status"] == "cancelled"


def test_a_new_job_cancels_the_running_one(tmp_path: Path) -> None:
    queued: list[Callable[[], None]] = []
    client = make_client(tmp_path, FIXTURES, background=queued.append)
    attempt = open_attempt(client, "fx-sum")
    first = stress(client, attempt, SOLUTION)
    second = stress(client, attempt, SOLUTION)
    for work in queued:
        work()
    assert call(client, "GET", f"/api/stress/{first['id']}")["status"] == "cancelled"
    assert call(client, "GET", f"/api/stress/{second['id']}")["status"] == "passed"


def test_jobs_run_in_a_background_thread(tmp_path: Path) -> None:
    """The default runner: the start request returns at once and polling shows progress."""
    client = make_client(tmp_path, FIXTURES, background=in_thread)
    attempt = open_attempt(client, "fx-sum")
    job = stress(client, attempt, SOLUTION)
    assert job["status"] in ("building", "running", "passed")
    deadline = time.monotonic() + 60
    while job["status"] in ("building", "running"):
        assert time.monotonic() < deadline, job
        time.sleep(0.05)
        job = call(client, "GET", f"/api/stress/{job['id']}")
    assert (job["status"], job["done"]) == ("passed", 20)


def test_manual_custom_tests(client: TestClient) -> None:
    added = call(
        client,
        "POST",
        "/api/exercises/fx-sum/custom-tests",
        expect=201,
        input="2\n1 2",
        expected="3",
    )
    assert (added["source"], added["seed"]) == ("manual", None)
    assert (added["input"], added["expected"], added["input_bytes"]) == ("2\n1 2\n", "3\n", 6)
    assert call(client, "GET", "/api/exercises/fx-sum/custom-tests") == [added]
    assert call(client, "GET", "/api/exercises/fx-add/custom-tests") == []

    attempt = open_attempt(client, "fx-sum")
    run = call(client, "POST", f"/api/attempts/{attempt}/run", code=SOLUTION)
    assert [(t["group"], t["verdict"]) for t in run["tests"]] == [
        ("sample", "AC"),
        ("custom", "AC"),
    ]

    call(client, "DELETE", f"/api/custom-tests/{added['id']}", expect=204)
    call(client, "DELETE", f"/api/custom-tests/{added['id']}", expect=404)
    assert call(client, "GET", "/api/exercises/fx-sum/custom-tests") == []
    call(client, "GET", "/api/exercises/nope/custom-tests", expect=404)
