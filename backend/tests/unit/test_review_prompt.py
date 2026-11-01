"""AI review core: the prompt template, the per-mode schemas, the leak check and the API call.

The API is never called: `AnthropicReviewer` runs the real SDK against a mock HTTP transport.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest

from cpdrill.core.config import ReviewConfig
from cpdrill.core.review import (
    FALLBACK_BETA,
    SOCRATIC_MAX_ISSUES,
    AnthropicReviewer,
    FullReview,
    Prompt,
    Reference,
    ReviewFailed,
    ReviewPromptError,
    ReviewSubject,
    SocraticReview,
    build_prompt,
    code_fence_in,
    load_template,
    numbered,
    parse_stored,
)

SUBJECT = ReviewSubject(
    title="Warehouse totals",
    statement="Sum the boxes.",
    program="a complete program reading standard input and writing standard output",
    limits="500 ms CPU time, 16 MB memory",
    verdict="Run: wrong answer",
    code="int main() {\n    int s;\n}\n",
    reference=Reference(
        technique="SECRET-TECHNIQUE",
        solution="// SECRET-SOLUTION\n",
        debrief="SECRET-DEBRIEF",
    ),
)

SOCRATIC = {
    "summary": "What happens to s before it is printed?",
    "issues": [
        {
            "region": {"start_line": 2, "end_line": 2},
            "severity": "high",
            "question": "Is s ever given a value?",
        }
    ],
}
FULL = {
    "summary": "Correct, with one risk.",
    "issues": [
        {
            "region": {"start_line": 2, "end_line": 2},
            "severity": "medium",
            "explanation": "int overflows for large sums.",
            "fix": "long long s = 0;",
        }
    ],
    "complexity": "O(n) time, O(1) memory.",
    "edge_cases": [],
    "idioms": ["Use long long for sums."],
    "speed_tips": [],
}


def template() -> str:
    return load_template()


def test_the_shipped_template_builds_a_socratic_prompt_without_the_reference() -> None:
    prompt = build_prompt("socratic", SUBJECT, template())
    assert prompt.mode == "socratic"
    assert "has not solved this exercise yet" in prompt.system
    assert "only the one or two most important problems" in prompt.system
    assert "complete review is welcome" not in prompt.system
    assert "# Warehouse totals" in prompt.user
    assert "Last judged: Run: wrong answer" in prompt.user
    assert "2 |     int s;" in prompt.user
    everything = prompt.system + prompt.user
    assert "SECRET" not in everything
    assert "{{" not in everything


def test_a_full_prompt_includes_the_reference() -> None:
    prompt = build_prompt("full", SUBJECT, template())
    assert "complete review is welcome" in prompt.system
    assert "has not solved" not in prompt.system
    for secret in ("SECRET-TECHNIQUE", "// SECRET-SOLUTION", "SECRET-DEBRIEF"):
        assert secret in prompt.user
    assert prompt.user.index("The student's code") < prompt.user.index("Reference solution")


def test_a_reference_placeholder_outside_its_section_is_refused() -> None:
    leaky = template().replace("Last judged: {{verdict}}", "Last judged: {{verdict}} {{solution}}")
    with pytest.raises(ReviewPromptError, match=r"@exercise cannot use \['solution'\]"):
        build_prompt("socratic", SUBJECT, leaky)
    with pytest.raises(ReviewPromptError, match="@socratic cannot use"):
        build_prompt(
            "socratic", SUBJECT, template().replace("## @socratic\n", "## @socratic\n{{code}}\n")
        )


def test_a_missing_or_unknown_section_is_refused() -> None:
    with pytest.raises(ReviewPromptError, match=r"missing: \['full'\]"):
        build_prompt("socratic", SUBJECT, template().replace("## @full", "## @fulll"))


def test_an_unreadable_template_is_a_review_failure(tmp_path: Path) -> None:
    with pytest.raises(ReviewPromptError, match="cannot read"):
        load_template(tmp_path / "missing.md")


def test_code_is_numbered_for_regions() -> None:
    lines = [f"x{i}" for i in range(1, 11)]
    assert numbered("\n".join(lines) + "\n").split("\n")[:2] == [" 1 | x1", " 2 | x2"]
    assert numbered("\n".join(lines)).split("\n")[-1] == "10 | x10"


def test_the_socratic_schema_has_no_place_for_code_or_the_full_sections() -> None:
    schema = json.dumps(SocraticReview.model_json_schema())
    full = json.dumps(FullReview.model_json_schema())
    for field in ("fix", "explanation", "complexity", "edge_cases", "idioms", "speed_tips"):
        assert f'"{field}"' not in schema
        assert f'"{field}"' in full
    with pytest.raises(ValueError, match="complexity"):
        SocraticReview.model_validate({**SOCRATIC, "complexity": "O(n)?"})
    with pytest.raises(ValueError, match="fix"):
        SocraticReview.model_validate(
            {**SOCRATIC, "issues": [{**SOCRATIC["issues"][0], "fix": "x"}]}
        )


def test_a_code_fence_anywhere_in_a_review_is_found() -> None:
    assert code_fence_in(SocraticReview.model_validate(SOCRATIC)) is None
    fenced = {**SOCRATIC["issues"][0], "question": "Like this?\n```cpp\nint s = 0;\n```"}
    review = SocraticReview.model_validate({**SOCRATIC, "issues": [fenced]})
    assert code_fence_in(review) == fenced["question"]
    tilde = SocraticReview.model_validate({**SOCRATIC, "summary": "~~~\nauto x\n~~~"})
    assert code_fence_in(tilde) is not None


def test_a_socratic_review_keeps_only_its_most_important_issues() -> None:
    issues = [{**SOCRATIC["issues"][0], "question": f"Question {i}?"} for i in range(4)]
    review = SocraticReview.model_validate({**SOCRATIC, "issues": issues})
    assert SOCRATIC_MAX_ISSUES == 2
    assert [i.question for i in review.issues] == ["Question 0?", "Question 1?"]


def test_a_review_stored_with_sections_since_dropped_still_loads() -> None:
    older = {
        **SOCRATIC,
        "complexity": "O(n)?",
        "edge_cases": ["n = 1?"],
        "idioms": [],
        "speed_tips": [],
    }
    review = parse_stored("socratic", json.dumps(older))
    assert review == SocraticReview.model_validate(SOCRATIC)
    assert parse_stored("full", json.dumps(FULL)) == FullReview.model_validate(FULL)


# --- the API call, through the real SDK and a mock transport ----------------------------------

Handler = Callable[[httpx2.Request], httpx2.Response]


def message(
    body: dict[str, Any], *, model: str = "claude-sonnet-5-5", stop: str = "end_turn"
) -> dict[str, Any]:
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [{"type": "text", "text": json.dumps(body)}],
        "stop_reason": stop,
        "stop_sequence": None,
        "usage": {"input_tokens": 100, "output_tokens": 50},
    }


def reviewer(handler: Handler, config: ReviewConfig | None = None) -> AnthropicReviewer:
    client = anthropic.Anthropic(
        api_key="test-key",
        base_url="http://api.invalid",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler)),
    )
    return AnthropicReviewer(config or ReviewConfig(), client)


def answering(body: dict[str, Any], seen: list[httpx2.Request], **kwargs: Any) -> Handler:
    def handle(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=message(body, **kwargs))

    return handle


def test_a_socratic_review_requests_its_schema_and_is_parsed() -> None:
    seen: list[httpx2.Request] = []
    prompt = build_prompt("socratic", SUBJECT, template())
    result = reviewer(answering(SOCRATIC, seen)).review(prompt)

    assert isinstance(result.review, SocraticReview)
    assert result.review.issues[0].question == "Is s ever given a value?"
    assert result.model == "claude-sonnet-5-5"
    [request] = seen
    assert request.url.path == "/v1/messages"
    assert FALLBACK_BETA in request.headers["anthropic-beta"]
    body = json.loads(request.content)
    assert body["model"] == "claude-sonnet-5-5"
    assert body["system"] == prompt.system
    assert body["messages"] == [{"role": "user", "content": prompt.user}]
    assert body["fallbacks"] == "default"
    assert body["output_config"]["effort"] == "high"
    output_format = body["output_config"]["format"]
    assert output_format["type"] == "json_schema"
    assert "question" in json.dumps(output_format["schema"])
    assert '"fix"' not in json.dumps(output_format["schema"])
    assert '"complexity"' not in json.dumps(output_format["schema"])


def test_a_full_review_uses_the_full_schema_and_reports_the_answering_model() -> None:
    seen: list[httpx2.Request] = []
    config = ReviewConfig(model="claude-opus-5-5", effort="medium", fallback=False)
    handler = answering(FULL, seen, model="claude-sonnet-5")
    result = reviewer(handler, config).review(build_prompt("full", SUBJECT, template()))

    assert isinstance(result.review, FullReview)
    assert result.review.issues[0].fix == "long long s = 0;"
    assert result.model == "claude-sonnet-5"
    body = json.loads(seen[0].content)
    assert (body["model"], body["output_config"]["effort"]) == ("claude-opus-5-5", "medium")
    assert "fallbacks" not in body
    assert FALLBACK_BETA not in seen[0].headers.get("anthropic-beta", "")
    assert '"fix"' in json.dumps(body["output_config"]["format"]["schema"])


def socratic_prompt() -> Prompt:
    return build_prompt("socratic", SUBJECT, template())


def test_a_refusal_is_a_review_failure() -> None:
    def refuse(_: httpx2.Request) -> httpx2.Response:
        body = message(SOCRATIC, stop="refusal")
        body["content"] = []
        body["stop_details"] = {"type": "refusal", "category": "cyber", "explanation": None}
        return httpx2.Response(200, json=body)

    with pytest.raises(ReviewFailed, match=r"declined.*cyber"):
        reviewer(refuse).review(socratic_prompt())


def test_a_truncated_review_is_a_review_failure() -> None:
    def truncate(_: httpx2.Request) -> httpx2.Response:
        body = message(SOCRATIC, stop="max_tokens")
        body["content"] = [{"type": "text", "text": '{"summary": "Wh'}]
        return httpx2.Response(200, json=body)

    with pytest.raises(ReviewFailed, match="max_tokens"):
        reviewer(truncate).review(socratic_prompt())


def test_a_response_outside_the_schema_is_a_review_failure() -> None:
    seen: list[httpx2.Request] = []
    with pytest.raises(ReviewFailed, match="not a valid review"):
        reviewer(answering({"summary": "only this"}, seen)).review(socratic_prompt())


@pytest.mark.parametrize(
    ("status", "error", "expected"),
    [
        (401, "authentication_error", "rejected ANTHROPIC_API_KEY"),
        (429, "rate_limit_error", "rate limited"),
        (500, "api_error", "returned 500"),
    ],
)
def test_api_errors_are_review_failures(status: int, error: str, expected: str) -> None:
    def fail(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            status, json={"type": "error", "error": {"type": error, "message": "no"}}
        )

    with pytest.raises(ReviewFailed, match=expected):
        reviewer(fail).review(socratic_prompt())


def test_an_unreachable_api_is_a_review_failure() -> None:
    def unreachable(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused", request=request)

    with pytest.raises(ReviewFailed, match="cannot reach"):
        reviewer(unreachable).review(socratic_prompt())
