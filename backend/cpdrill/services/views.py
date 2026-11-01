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


class LibraryRef(BaseModel):
    section: str
    name: str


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
    library: LibraryRef | None
    """Where an accepted solution can be saved; withheld while the technique is."""
    stress_iterations: int | None
    """Set when the exercise can be stress tested (gen.py + brute force)."""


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
    group: TestGroup
    name: str


class TestResult(BaseModel):
    group: TestGroup
    name: str
    index: int
    """1-based position within its group: hidden tests are shown as "hidden #index".
    0 for custom tests, whose name is their id."""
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


CustomTestSource = Literal["stress", "manual"]


class CustomTestRequest(BaseModel):
    input: str = Field(max_length=1_000_000)
    expected: str = Field(max_length=1_000_000)


class CustomTestView(BaseModel):
    id: int
    exercise_id: str
    source: CustomTestSource
    seed: int | None
    """The generator seed that produced a test found by stress testing."""
    created_at: str
    input: str
    """Truncated to 64 KB for display; Run always uses the full data."""
    expected: str
    input_bytes: int


StressStatus = Literal["building", "running", "passed", "failed", "cancelled", "error", "ce"]


class StressMismatchView(BaseModel):
    seed: int
    verdict: Verdict
    message: str
    input: str
    expected: str
    """The brute force's output."""
    actual: str
    input_lines: int
    input_bytes: int


class StressJobView(BaseModel):
    id: int
    attempt_id: int
    exercise_id: str
    status: StressStatus
    """building: compiling both programs; running: testing; then one of passed (every
    iteration agreed), failed (a mismatch, TLE or RE), cancelled, error (the generator or the
    brute force failed: not your code) or ce (your code does not compile)."""
    done: int
    """Iterations finished so far."""
    total: int
    error: str | None
    compile_log: str
    diagnostics: list[Diagnostic]
    user_file: str
    mismatch: StressMismatchView | None
    saved_test_id: int | None
    """The custom test the mismatch was saved as."""


class LibraryVersionView(BaseModel):
    version: int
    code: str
    exercise_id: str
    exercise_title: str | None
    """None if the exercise has since been removed from disk."""
    created_at: str


class LibraryEntryView(BaseModel):
    section: str
    name: str
    versions: list[LibraryVersionView]
    """Oldest first; the last one is the current version and the one exported."""


class LibrarySectionView(BaseModel):
    section: str
    title: str
    entries: list[LibraryEntryView]


class LibraryView(BaseModel):
    sections: list[LibrarySectionView]


class LibrarySaved(BaseModel):
    entry: LibraryEntryView
    version: int
    created: bool
    """False when the code was identical to the current version, which is kept."""


ReviewMode = Literal["socratic", "full"]
ReviewSeverity = Literal["high", "medium", "low"]


class ReviewStatusView(BaseModel):
    enabled: bool
    """False while ANTHROPIC_API_KEY is unset: the UI then hides the review."""
    model: str | None


class ReviewIssueView(BaseModel):
    start_line: int
    end_line: int
    """Lines of the reviewed code (`ReviewView.code`), 1-based and clamped to it."""
    severity: ReviewSeverity
    question: str | None
    """Socratic reviews ask a question instead of explaining."""
    explanation: str | None
    fix: str | None
    """Full reviews only: replacement code for the region, if short."""


class ReviewView(BaseModel):
    id: int
    attempt_id: int
    submission_id: int
    mode: ReviewMode
    """socratic while the attempt is open (no code, no reference approach), else full."""
    model: str
    created_at: str
    submission_kind: JudgeKind
    verdict: str
    code: str
    """The code that was reviewed: the submission's, not the editor's current content."""
    summary: str
    issues: list[ReviewIssueView]
    """Socratic: at most two, the most important first."""
    complexity: str | None
    """Full reviews only, like the three lists below (empty in a Socratic review)."""
    edge_cases: list[str]
    idioms: list[str]
    speed_tips: list[str]
