"""HTTP API end to end, on the fixture exercises."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import FIXTURES

from cpdrill.core.config import Config, PathsConfig
from cpdrill.main import create_app

pytestmark = pytest.mark.needs_compiler

SUM_HEAD = "#include <bits/stdc++.h>\nusing namespace std;\nint main() {\n    int n; cin >> n;\n"
INT_SUM = SUM_HEAD + "    int s = 0, x; while (n--) { cin >> x; s += x; } cout << s << '\\n';\n}\n"


def make_client(root: Path, exercises: Path, frontend: Path | None = None) -> TestClient:
    config = Config(root=root, paths=PathsConfig(exercises=exercises))
    return TestClient(create_app(config, frontend=frontend))


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> TestClient:
    return make_client(tmp_path_factory.mktemp("api-root"), FIXTURES)


def post(client: TestClient, path: str, **body: Any) -> dict[str, Any]:
    response = client.post(path, json=body)
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    return data


def solution(name: str) -> str:
    return (FIXTURES / name / "solution.cpp").read_text()


def test_toolchain(client: TestClient) -> None:
    by_language = {t["language"]: t for t in client.get("/api/toolchain").json()}
    assert by_language["cpp"]["available"] is True
    assert by_language["cpp"]["release"]["compiler"]
    assert by_language["python"]["available"] is False


def test_list_withholds_disguised_techniques(client: TestClient) -> None:
    listing = client.get("/api/exercises").json()
    assert listing["errors"] == []
    by_id = {e["id"]: e for e in listing["exercises"]}
    assert set(by_id) == {"fx-sum", "fx-add", "fx-disguised"}
    assert by_id["fx-sum"]["technique"] == "Arithmetic"
    disguised = by_id["fx-disguised"]
    assert (disguised["disguised"], disguised["technique"], disguised["tags"]) == (True, None, [])


def test_detail(client: TestClient) -> None:
    detail = client.get("/api/exercises/fx-add").json()
    assert detail["signature"] == "long long add(long long a, long long b)"
    assert detail["user_file"] == "user.cpp"
    assert detail["starter"].startswith("long long add(")
    assert detail["samples"] == [{"name": "01", "input": "1 2\n", "output": "3\n"}]
    assert detail["hidden_count"] == 1
    assert client.get("/api/exercises/fx-sum").json()["starter"] == ""


def test_unknown_exercise_and_language(client: TestClient) -> None:
    assert client.get("/api/exercises/nope").status_code == 404
    response = client.post("/api/exercises/fx-sum/run", json={"code": "", "language": "python"})
    assert response.status_code == 503
    assert "not implemented" in response.json()["detail"]


def test_run_judges_samples_with_full_data(client: TestClient) -> None:
    result = post(client, "/api/exercises/fx-sum/run", code=solution("basics/fx-sum"))
    assert (result["kind"], result["verdict"]) == ("run", "AC")
    (test,) = result["tests"]
    assert (test["group"], test["index"], test["input"], test["actual"]) == (
        "sample",
        1,
        "3\n1 2 3\n",
        "6\n",
    )
    assert result["hidden_total"] == 1
    assert "g++" in result["compiler"] or "clang" in result["compiler"]


def test_submit_hides_hidden_data(client: TestClient) -> None:
    fresh = solution("basics/fx-sum") + "// submit-cache-check\n"
    accepted = post(client, "/api/exercises/fx-sum/submit", code=fresh)
    assert accepted["verdict"] == "AC"
    assert accepted["cached"] is False
    assert [t["group"] for t in accepted["tests"]] == ["sample", "hidden"]

    wrong = post(client, "/api/exercises/fx-sum/submit", code=INT_SUM)
    assert wrong["verdict"] == "WA"
    hidden = wrong["tests"][-1]
    assert (hidden["group"], hidden["index"], hidden["verdict"]) == ("hidden", 1, "WA")
    assert hidden["input"] is hidden["expected"] is hidden["actual"] is hidden["stderr"] is None
    assert hidden["message"] == ""  # a WA message would quote the expected output
    assert hidden["input_bytes"] > 0
    assert hidden["input_lines"] == 2


def test_submit_stops_before_hidden_when_a_sample_fails(client: TestClient) -> None:
    result = post(client, "/api/exercises/fx-sum/submit", code=SUM_HEAD + "    cout << 0;\n}\n")
    assert result["verdict"] == "WA"
    assert [t["group"] for t in result["tests"]] == ["sample"]


def test_compile_errors_point_into_user_code(client: TestClient) -> None:
    code = "long long add(long long a, long long b) {\n    return a + c;\n}\n"
    result = post(client, "/api/exercises/fx-add/run", code=code)
    assert result["verdict"] == "CE"
    assert result["tests"] == []
    errors = [d for d in result["diagnostics"] if d["severity"] == "error"]
    assert [(d["file"], d["line"]) for d in errors] == [("user.cpp", 2)]
    assert "'c' was not declared" in result["compile_log"]


def test_debug_rerun_shows_sanitizer_output_for_hidden_test(client: TestClient) -> None:
    code = SUM_HEAD + "    vector<int> v(n); cout << v.data()[n + 7] << '\\n';\n}\n"
    result = post(client, "/api/exercises/fx-sum/debug", code=code, group="hidden", name="edge-01")
    (test,) = result["tests"]
    assert (result["kind"], test["verdict"], test["input"]) == ("debug", "RE", None)
    assert "AddressSanitizer" in test["stderr"]


def test_debug_on_unknown_test(client: TestClient) -> None:
    response = client.post(
        "/api/exercises/fx-sum/debug", json={"code": "", "group": "sample", "name": "99"}
    )
    assert response.status_code == 404


def test_missing_outputs_are_reported(tmp_path: Path) -> None:
    exercises = tmp_path / "exercises"
    shutil.copytree(FIXTURES / "basics" / "fx-sum", exercises / "basics" / "fx-sum")
    (exercises / "basics" / "fx-sum" / "tests" / "hidden" / "edge-01.out").unlink()
    client = make_client(tmp_path, exercises)
    response = client.post("/api/exercises/fx-sum/submit", json={"code": INT_SUM})
    assert response.status_code == 409
    assert "make build-tests" in response.json()["detail"]


def test_frontend_is_served_with_spa_fallback(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>app</html>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    client = make_client(tmp_path, FIXTURES, frontend=dist)
    assert client.get("/").text == "<html>app</html>"
    assert client.get("/exercises/fx-sum").text == "<html>app</html>"
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/api/unknown").status_code == 404
