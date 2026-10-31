"""What the outside world sees: request bodies and response views built by the services.

Services apply policy (hidden test data never leaves the server, disguised techniques are
withheld) while building these, so the API layer only has to return them.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from cpdrill.core.diagnostics import Diagnostic
from cpdrill.core.grading import Grade
from cpdrill.core.judge import Verdict
from cpdrill.core.schema import Kind, Track
from cpdrill.core.tests_io import TestGroup

JudgeKind = Literal["run", "submit", "debug"]
ExerciseStatus = Literal["new", "attempted", "solved"]


class ProfileView(BaseModel):
    available: bool
    compiler: str | None
    note: str


class ToolchainView(BaseModel):
    language: str
    display_name: str
    available: bool
    release: ProfileView
    debug: ProfileView
    warnings: list[str]


class ExerciseSummary(BaseModel):
    id: str
    title: str
    track: Track
    kind: Kind
    difficulty: int
    disguised: bool
    tags: list[str]
    """Empty while a disguised exercise's technique is withheld."""
    technique: str | None
    """None while a disguised exercise's technique is withheld."""
    status: ExerciseStatus
    """solved: some attempt was accepted; attempted: attempts exist but none was accepted."""
    due: bool
    """An SRS review is due today or earlier."""


class LoadErrorView(BaseModel):
    path: str
    message: str


class ExerciseList(BaseModel):
    exercises: list[ExerciseSummary]
    errors: list[LoadErrorView]


class SampleView(BaseModel):
    name: str
    input: str
    output: str


class ExerciseDetail(ExerciseSummary):
    statement: str
    signature: str | None
    user_file: str
    """File name the code is compiled as; compiler diagnostics refer to it."""
    language: str
    time_ms: int
    memory_mb: int
    checker: str
    target_minutes: int
    samples: list[SampleView]
    hidden_count: int


AttemptStatus = Literal["locked", "active", "solved", "gave_up", "timeout"]
AttemptMode = Literal["practice", "review", "drill"]


class QuestionView(BaseModel):
    index: int
    prompt: str
    kind: Literal["choice", "free_text"]
    choices: list[str]
    """In the order shown for this attempt (shuffled in review attempts)."""
    answered: bool
    chosen: int | None
    """Displayed position of the committed choice."""
    correct: bool | None
    correct_choice: int | None
    """Displayed position of the right choice; withheld until this question is answered."""
    explain: str | None
    """Withheld until this question is answered."""
    text: str | None


class AttemptView(BaseModel):
    id: int
    exercise_id: str
    mode: AttemptMode
    blank_rewrite: bool
    """Review rules: blank editor (or bare signature), shuffled choices, library blocked."""
    status: AttemptStatus
    started_at: str
    unlocked_at: str | None
    """The timer runs from here to `ended_at`."""
    ended_at: str | None
    deadline_at: str | None
    """Drill attempts end with a timeout at this time."""
    drill_id: int | None
    elapsed_ms: int | None
    """Unlock to end, once ended (null if the editor was never unlocked)."""
    target_minutes: int
    grade: Grade | None
    """The review grade derived when the attempt ended."""
    gate_required: bool
    gate_open: bool
    """All required answers are in; `unlock` may be called."""
    questions: list[QuestionView]
    hints: list[str]
    """The hints unlocked so far, in order."""
    hints_total: int
    code: str
    """What the editor should show: the autosaved draft, else the starter (practice, drill) or
    the blank-rewrite start (review)."""
    draft_saved_at: str | None
    """When the server saved `code` (ISO 8601, milliseconds); null when `code` is the starter."""
    submits: int
    failed_submits: int


class AnswerRequest(BaseModel):
    choice: int | None = None
    """Displayed position, for choice questions."""
    text: str | None = Field(default=None, max_length=5000)
    """For free-text questions."""


class DraftRequest(BaseModel):
    code: str = Field(max_length=1_000_000)


class DebriefView(BaseModel):
    debrief: str
    technique: str
    tags: list[str]
    solution: str
    """The reference solution, shown next to the user's code."""
    code: str
    """The user's last submitted code (else the draft)."""


class CodeRequest(BaseModel):
    code: str = Field(max_length=1_000_000)
    language: str = "cpp"


class DebugRequest(CodeRequest):
    group: Literal[TestGroup.SAMPLE, TestGroup.HIDDEN]
    name: str


class TestResult(BaseModel):
    group: TestGroup
    name: str
    index: int
    """1-based position within its group: hidden tests are shown as "hidden #index"."""
    verdict: Verdict
    message: str
    time_ms: int
    """CPU time; the verdict compares it with the limit."""
    wall_ms: int
    peak_memory_kb: int
    over_memory_limit: bool
    """Advisory: macOS cannot enforce memory limits, so this never changes the verdict."""
    signal: str | None
    exit_code: int | None
    input_lines: int
    input_bytes: int
    input: str | None
    """None for hidden tests, whose data is never shown."""
    expected: str | None
    actual: str | None
    stderr: str | None


class JudgeResult(BaseModel):
    kind: JudgeKind
    verdict: Verdict
    language: str
    compiler: str
    flags: list[str]
    cached: bool
    compile_log: str
    diagnostics: list[Diagnostic]
    user_file: str
    tests: list[TestResult]
    hidden_total: int
    """How many hidden tests exist (a submit stops at the first failing one)."""


class DrillRequest(BaseModel):
    tracks: list[Track] = []
    """Empty: every track."""
    tags: list[str] = []
    """Empty: no tag filter; otherwise exercises with at least one of these tags."""
    count: int = Field(5, ge=1, le=50)
    minutes_each: int = Field(15, ge=1, le=180)


DrillItemStatus = Literal["pending", "locked", "active", "solved", "gave_up", "timeout"]


class DrillItemView(BaseModel):
    pos: int
    exercise_id: str
    title: str
    track: Track | None
    """None if the exercise has since been removed from disk."""
    attempt_id: int | None
    status: DrillItemStatus
    started_at: str | None
    deadline_at: str | None
    elapsed_ms: int | None
    verdicts: list[Verdict]
    """Every Submit verdict, in order."""


class DrillView(BaseModel):
    id: int
    tracks: list[str]
    tags: list[str]
    minutes_each: int
    started_at: str
    ended_at: str | None
    current: int | None
    """Position of the item in play; null once the drill has ended."""
    items: list[DrillItemView]
    solved: int


class DueView(BaseModel):
    exercise_id: str
    title: str
    track: Track
    due: str
    """Local date the review fell due."""


class DayCount(BaseModel):
    date: str
    count: int


class ProgressCount(BaseModel):
    name: str
    total: int
    attempted: int
    """Has at least one attempt (solved included)."""
    solved: int


class TechniqueTime(BaseModel):
    technique: str
    solves: int
    median_ms: int


class DashboardView(BaseModel):
    today: str
    due: list[DueView]
    upcoming: list[DayCount]
    """One entry per day for the next 7 days (tomorrow first)."""
    tracks: list[ProgressCount]
    tags: list[ProgressCount]
    """Disguised exercises count under their tags only once revealed."""
    streak_days: int
    techniques: list[TechniqueTime]
    """Median unlock-to-AC time over every accepted attempt, per technique."""
    reasoning_correct: int
    reasoning_answered: int
