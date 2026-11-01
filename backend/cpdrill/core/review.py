"""AI code review: the response schema, prompt building and the API call (PLAN.md §6).

Two modes. **Socratic** reviews an attempt that is still open: only the one or two most important
problems with the current code, each as a question; the schema has no field for code or for the
other sections, and a response containing a fenced code block is rejected, so a fix cannot leak
structurally as well as by the prompt. The prompt gets neither the reference solution nor the
technique. **Full** reviews an attempt that has ended: explanations with an optional fix, plus
complexity, edge cases, idioms and speed tips, and the prompt includes the reference.

The prompt template is `prompts/review.md`, read again for every review so that it can be edited
while the app runs. The response is constrained to the mode's JSON schema by the API's structured
outputs and parsed with Pydantic.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

import anthropic
from pydantic import BaseModel, ConfigDict, Field, field_validator

from cpdrill.core.config import ReviewConfig

ReviewMode = Literal["socratic", "full"]
Severity = Literal["high", "medium", "low"]

PROMPT_FILE = Path(__file__).parent / "prompts" / "review.md"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
TIMEOUT_SECONDS = 180.0
SOCRATIC_MAX_ISSUES = 2


class ReviewFailed(Exception):
    """No usable review: the API failed or declined, or the response broke the mode's rules."""


class ReviewPromptError(ReviewFailed):
    """The prompt template is malformed."""


# --- response schema --------------------------------------------------------------------------


class _Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Region(_Schema):
    start_line: int = Field(description="First line of the region, as numbered in the code")
    end_line: int = Field(description="Last line of the region (equal to start_line for one line)")


class SocraticIssue(_Schema):
    region: Region
    severity: Severity
    question: str = Field(
        description="A question that leads the user to find the problem in this region"
        " themselves. No code, no corrected version, no named algorithm."
    )


class FullIssue(_Schema):
    region: Region
    severity: Severity
    explanation: str = Field(description="What is wrong or risky here, and why")
    fix: str = Field(
        description="Replacement C++ for the region, without Markdown fences; empty if a fix"
        " is not a matter of a few lines"
    )


class SocraticReview(_Schema):
    summary: str = Field(
        description="One sentence leading into the questions, raising nothing beyond them"
    )
    issues: list[SocraticIssue] = Field(
        description="The one or two most important problems, most important first"
    )

    @field_validator("issues")
    @classmethod
    def _most_important(cls, issues: list[SocraticIssue]) -> list[SocraticIssue]:
        """The schema cannot bound the list, so extra issues are dropped here."""
        return issues[:SOCRATIC_MAX_ISSUES]


class FullReview(_Schema):
    summary: str
    issues: list[FullIssue]
    complexity: str = Field(description="Time and memory complexity, against the limits")
    edge_cases: list[str] = Field(
        description="Inputs the code mishandles or that are worth testing"
    )
    idioms: list[str] = Field(description="More idiomatic or safer C++ for contests")
    speed_tips: list[str] = Field(description="Constant-factor and I/O improvements")


Review = SocraticReview | FullReview
SCHEMAS: dict[ReviewMode, type[SocraticReview] | type[FullReview]] = {
    "socratic": SocraticReview,
    "full": FullReview,
}

_FENCE = re.compile(r"```|~~~")


def code_fence_in(review: Review) -> str | None:
    """The first text of the review that contains a Markdown code fence, if any."""
    for text in _texts(review.model_dump()):
        if _FENCE.search(text):
            return text
    return None


def _texts(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in _texts(item)]
    if isinstance(value, list):
        return [text for item in value for text in _texts(item)]
    return []


def parse_stored(mode: ReviewMode, response: str) -> Review:
    """A stored review; fields its schema has since dropped (the Socratic review lost its
    complexity and list sections in M6) are ignored."""
    schema = SCHEMAS[mode]
    data = json.loads(response)
    return schema.model_validate({k: v for k, v in data.items() if k in schema.model_fields})


# --- prompt -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ReviewSubject:
    """What the prompt is built from; `reference` only in full mode."""

    title: str
    statement: str
    program: str
    """How the code is run: a whole program on stdin, or one function called by a harness."""
    limits: str
    verdict: str
    code: str
    reference: Reference | None = None


@dataclass(frozen=True)
class Reference:
    technique: str
    solution: str
    debrief: str


@dataclass(frozen=True)
class Prompt:
    mode: ReviewMode
    system: str
    user: str


_SECTION = re.compile(r"^## @([a-z]+)[ \t]*$", re.MULTILINE)
_PLACEHOLDER = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")
SECTIONS = ("system", "socratic", "full", "exercise", "reference")
EXERCISE_FIELDS = ("title", "statement", "program", "limits", "verdict", "code")
REFERENCE_FIELDS = ("technique", "solution", "debrief")


def build_prompt(mode: ReviewMode, subject: ReviewSubject, template: str) -> Prompt:
    """Fill the template's sections. A placeholder outside its section is an error, so the
    reference cannot end up in a Socratic prompt by editing the template."""
    sections = _sections(template)
    exercise = _fill(sections, "exercise", _exercise_values(subject))
    system = f"{sections['system'].strip()}\n\n{sections[mode].strip()}"
    if mode == "socratic":
        return Prompt(mode, system, exercise)
    if subject.reference is None:
        raise ValueError("a full review needs the reference")
    reference = _fill(
        sections,
        "reference",
        {
            "technique": subject.reference.technique,
            "solution": subject.reference.solution.rstrip(),
            "debrief": subject.reference.debrief.strip(),
        },
    )
    return Prompt(mode, system, f"{exercise}\n\n{reference}")


def load_template(path: Path = PROMPT_FILE) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise ReviewPromptError(f"cannot read the review prompt {path}: {error}") from error


def numbered(code: str) -> str:
    """The code with line numbers, which the review's regions refer to."""
    lines = code.rstrip("\n").split("\n")
    width = len(str(len(lines)))
    return "\n".join(f"{n:>{width}} | {line}" for n, line in enumerate(lines, 1))


def _exercise_values(subject: ReviewSubject) -> dict[str, str]:
    return {
        "title": subject.title,
        "statement": subject.statement.strip(),
        "program": subject.program,
        "limits": subject.limits,
        "verdict": subject.verdict,
        "code": numbered(subject.code),
    }


def _sections(template: str) -> dict[str, str]:
    parts = _SECTION.split(template)
    found = dict(zip(parts[1::2], parts[2::2], strict=True))
    unknown = sorted(set(found) - set(SECTIONS))
    missing = [name for name in SECTIONS if name not in found]
    if unknown or missing:
        raise ReviewPromptError(
            f"review prompt: expected sections {', '.join('@' + s for s in SECTIONS)}"
            f" (missing: {missing or 'none'}, unknown: {unknown or 'none'})"
        )
    for name, body in found.items():
        allowed = {"exercise": EXERCISE_FIELDS, "reference": REFERENCE_FIELDS}.get(name, ())
        stray = sorted({m for m in _PLACEHOLDER.findall(body) if m not in allowed})
        if stray:
            raise ReviewPromptError(f"review prompt: @{name} cannot use {stray}")
    return found


def _fill(sections: dict[str, str], name: str, values: dict[str, str]) -> str:
    return _PLACEHOLDER.sub(lambda m: values[m[1]], sections[name].strip())


# --- the API call -------------------------------------------------------------------------------


@dataclass(frozen=True)
class ReviewResult:
    model: str
    """The model that answered (a fallback model if the configured one declined)."""
    review: Review


class Reviewer(Protocol):
    @property
    def model(self) -> str: ...

    def review(self, prompt: Prompt) -> ReviewResult: ...


class AnthropicReviewer:
    """Calls the Messages API with the mode's schema as the structured output format."""

    def __init__(self, config: ReviewConfig, client: anthropic.Anthropic) -> None:
        self._config = config
        self._client = client

    @classmethod
    def from_key(cls, config: ReviewConfig, api_key: str) -> AnthropicReviewer:
        return cls(config, anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_SECONDS))

    @property
    def model(self) -> str:
        return self._config.model

    def review(self, prompt: Prompt) -> ReviewResult:
        config = self._config
        try:
            response = self._client.beta.messages.parse(
                model=config.model,
                max_tokens=config.max_tokens,
                system=prompt.system,
                messages=[{"role": "user", "content": prompt.user}],
                output_config={"effort": config.effort},
                output_format=SCHEMAS[prompt.mode],
                betas=[FALLBACK_BETA] if config.fallback else anthropic.omit,
                fallbacks="default" if config.fallback else anthropic.omit,
            )
        except anthropic.AuthenticationError as error:
            raise ReviewFailed("the API rejected ANTHROPIC_API_KEY") from error
        except anthropic.RateLimitError as error:
            raise ReviewFailed("rate limited by the API; try again in a minute") from error
        except anthropic.APIStatusError as error:
            raise ReviewFailed(f"the API returned {error.status_code}: {error.message}") from error
        except anthropic.APIConnectionError as error:
            raise ReviewFailed(f"cannot reach the API: {error}") from error
        except ValueError as error:  # the SDK parses the text while building the response
            raise ReviewFailed(
                "the response was not a valid review (if it was cut off, raise [review]"
                f" max_tokens in config.toml): {error}"
            ) from error
        if response.stop_reason == "refusal":
            details = response.stop_details
            category = details.category if details is not None else None
            raise ReviewFailed(f"the model declined to review this ({category or 'no category'})")
        if response.stop_reason == "max_tokens":
            raise ReviewFailed("the review was cut off; raise [review] max_tokens in config.toml")
        parsed = response.parsed_output
        if not isinstance(parsed, SCHEMAS[prompt.mode]):
            raise ReviewFailed("the response did not contain a review")
        return ReviewResult(model=response.model, review=parsed)
