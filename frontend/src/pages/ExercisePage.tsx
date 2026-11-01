import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import type { AttemptView, ExerciseDetail, JudgeResult } from "../api/client";
import {
  type JudgeAction,
  useAttempt,
  useAttemptActions,
  useExercise,
  useJudge,
  useReviewStatus,
} from "../api/queries";
import { AttemptTimer } from "../components/AttemptTimer";
import { CodeEditor, type EditorHandle } from "../components/CodeEditor";
import { DebriefPanel } from "../components/DebriefPanel";
import { CustomTestsPanel } from "../components/CustomTestsPanel";
import { HintsPanel } from "../components/HintsPanel";
import { LibrarySaveButton } from "../components/LibrarySaveButton";
import { ReasoningPanel } from "../components/ReasoningPanel";
import { ResultsPanel } from "../components/ResultsPanel";
import { ReviewPanel } from "../components/ReviewPanel";
import { Statement } from "../components/Statement";
import { StressPanel } from "../components/StressPanel";
import { useDraftAutosave } from "../hooks/useDraftAutosave";
import { browserStorage, newerDraft, readLocalDraft, removeLocalDraft } from "../lib/drafts";
import { toMarkers } from "../lib/markers";

type Actions = ReturnType<typeof useAttemptActions>;

export function ExercisePage() {
  const { exerciseId = "" } = useParams();
  return <ExerciseSession exerciseId={exerciseId} />;
}

interface SessionProps {
  exerciseId: string;
  /** Inside a drill: the drill's attempt, which must be shown (never a new one). */
  drillAttemptId?: number;
}

/** An exercise with its current attempt: the statement, the editor and the tabs below it. */
export function ExerciseSession({ exerciseId, drillAttemptId }: SessionProps) {
  const exercise = useExercise(exerciseId);
  const attempt = useAttempt(exerciseId);
  const actions = useAttemptActions(exerciseId);
  // Per exercise: this page stays mounted while navigating between exercises.
  const startRequested = useRef<string | null>(null);

  // No current attempt: the first visit, or a due review whose finished attempt is hidden.
  // The server picks the mode (review when due, else practice).
  useEffect(() => {
    if (drillAttemptId === undefined && attempt.data === null && startRequested.current !== exerciseId) {
      startRequested.current = exerciseId;
      actions.start.mutate();
    }
  }, [attempt.data, actions.start, exerciseId, drillAttemptId]);

  const error = exercise.error ?? attempt.error ?? actions.start.error;
  if (error) return <p className="page-message error">{error.message}</p>;
  // A cached attempt from before the drill may show until the refetch lands.
  const stale = drillAttemptId !== undefined && attempt.data?.id !== drillAttemptId;
  if (!exercise.data || !attempt.data || stale) return <p className="page-message">Loading…</p>;
  return (
    <Workspace
      key={attempt.data.id}
      exercise={exercise.data}
      attempt={attempt.data}
      actions={actions}
      inDrill={drillAttemptId !== undefined}
    />
  );
}

const IS_MAC = navigator.platform.toLowerCase().includes("mac");
const MOD = IS_MAC ? "⌘" : "Ctrl+";

type Tab = "results" | "reasoning" | "hints" | "stress" | "review" | "debrief";

const STATUS_LABEL: Record<AttemptView["status"], string> = {
  locked: "Reasoning first",
  active: "In progress",
  solved: "Solved",
  gave_up: "Gave up",
  timeout: "Time's up",
};

interface WorkspaceProps {
  exercise: ExerciseDetail;
  attempt: AttemptView;
  actions: Actions;
  /** The drill bar handles skipping and moving on. */
  inDrill: boolean;
}

/** The editor's starting content: the server draft, unless the local mirror is newer. */
function initialCode(attempt: AttemptView): string {
  const storage = browserStorage();
  const chosen = newerDraft(
    { code: attempt.code, savedAt: attempt.draft_saved_at },
    readLocalDraft(storage, attempt.id),
  );
  if (chosen.source === "server") removeLocalDraft(storage, attempt.id);
  return chosen.code;
}

function Workspace({ exercise, attempt, actions, inDrill }: WorkspaceProps) {
  const [code, setCode] = useState(() => initialCode(attempt));
  const [tab, setTab] = useState<Tab>("results");
  // `run` numbers each judge call so the results panel starts fresh (rows open, no debug output).
  const [judged, setJudged] = useState<{ run: number; result: JudgeResult; code: string } | null>(null);
  // Kept here so that the job survives switching tabs.
  const [stressJob, setStressJob] = useState<number | null>(null);
  const judge = useJudge(exercise.id, attempt.id);
  // Hidden unless the server has an API key.
  const reviewStatus = useReviewStatus();
  const editor = useRef<EditorHandle | null>(null);
  const codeRef = useRef(code);
  const locked = attempt.status === "locked";
  const ended = attempt.ended_at !== null;
  const busy = Object.values(actions).some((m) => m.isPending);
  const actionError = Object.values(actions).find((m) => m.error)?.error;

  useDraftAutosave(attempt.id, code, attempt.code, !locked);

  const updateCode = (next: string) => {
    codeRef.current = next;
    setCode(next);
  };

  const trigger = useCallback(
    (action: JudgeAction) => {
      if (judge.isPending || locked) return;
      const submitted = codeRef.current;
      setTab("results");
      judge.mutate(
        { action, code: submitted },
        { onSuccess: (result) => setJudged((prev) => ({ run: (prev?.run ?? 0) + 1, result, code: submitted })) },
      );
    },
    [judge, locked],
  );

  useEffect(() => {
    // Capture phase, so Monaco's own Cmd+Enter (insert line) never sees these keys.
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Enter" || !(event.metaKey || event.ctrlKey)) return;
      event.preventDefault();
      event.stopPropagation();
      trigger(event.shiftKey ? "submit" : "run");
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [trigger]);

  const markers = useMemo(
    () => (judged ? toMarkers(judged.result.diagnostics, judged.result.user_file) : []),
    [judged],
  );

  const jump = (line: number, column: number) => {
    const target = { lineNumber: Math.max(line, 1), column: Math.max(column, 1) };
    editor.current?.revealPositionInCenter(target);
    editor.current?.setPosition(target);
    editor.current?.focus();
  };

  const answer = (question: number, value: { choice?: number; text?: string }) =>
    actions.answer.mutate({ attemptId: attempt.id, question, ...value });

  const giveUp = () => {
    if (window.confirm("Give up this attempt? The debrief and reference solution will be shown.")) {
      actions.giveUp.mutate(attempt.id, { onSuccess: () => setTab("debrief") });
    }
  };

  const tabs: { id: Tab; label: string }[] = [
    { id: "results", label: "Results" },
    ...(attempt.questions.length > 0 && !locked ? [{ id: "reasoning" as const, label: "Reasoning" }] : []),
    ...(attempt.hints_total > 0 ? [{ id: "hints" as const, label: `Hints ${attempt.hints.length}/${attempt.hints_total}` }] : []),
    { id: "stress", label: exercise.stress_iterations !== null ? "Stress" : "Custom tests" },
    ...(reviewStatus.data?.enabled ? [{ id: "review" as const, label: "AI review" }] : []),
    { id: "debrief", label: "Debrief" },
  ];

  return (
    <div className="workspace">
      <section className="pane statement-pane">
        <Statement exercise={exercise} />
      </section>
      <section className={`pane code-pane ${tab === "debrief" ? "reading" : ""}`}>
        <div className="toolbar">
          <span className={`status status-${attempt.status}`}>{STATUS_LABEL[attempt.status]}</span>
          {attempt.blank_rewrite && (
            <span className="mode-badge" title="Review: previous code is hidden and the choices are shuffled">
              Review
            </span>
          )}
          <span className="dim small">{exercise.user_file}</span>
          <AttemptTimer attempt={attempt} />
          <div className="spacer" />
          {judge.isPending && <span className="dim small">{judge.variables?.action === "submit" ? "Submitting…" : "Running…"}</span>}
          {inDrill ? null : ended ? (
            <button type="button" onClick={() => actions.start.mutate()} disabled={busy}>
              {exercise.due ? "Start review" : "Practice again"}
            </button>
          ) : (
            <button type="button" onClick={giveUp} disabled={busy}>
              Give up
            </button>
          )}
          <button
            type="button"
            aria-label="Run"
            onClick={() => trigger("run")}
            disabled={judge.isPending || locked}
            title={`${MOD}Enter`}
          >
            Run <kbd>{MOD}↵</kbd>
          </button>
          <button
            type="button"
            className="primary"
            aria-label="Submit"
            onClick={() => trigger("submit")}
            disabled={judge.isPending || locked}
            title={`${MOD}Shift+Enter`}
          >
            Submit <kbd>{MOD}⇧↵</kbd>
          </button>
        </div>
        {actionError && <div className="action-error error">{actionError.message}</div>}
        {attempt.blank_rewrite && !ended && (
          <div className="review-banner">
            Review: write it from scratch.{" "}
            {exercise.kind === "function" ? "Only the signature is given; " : "The editor starts empty; "}
            your previous code stays hidden until this attempt ends.
          </div>
        )}
        {attempt.status === "solved" && (
          <div className="solved-banner">
            Accepted.{" "}
            {tab !== "debrief" && (
              <button type="button" className="link-button" onClick={() => setTab("debrief")}>
                Open the debrief
              </button>
            )}
            <span className="spacer" />
            <LibrarySaveButton exercise={exercise} attemptId={attempt.id} />
          </div>
        )}
        <div className="editor">
          {locked ? (
            <div className="gate">
              <h2>Before you code</h2>
              <p className="dim">
                Commit an answer to each question. Choice questions show the explanation once answered.
              </p>
              <ReasoningPanel attempt={attempt} onAnswer={answer} busy={busy} />
              <button
                type="button"
                className="primary"
                disabled={!attempt.gate_open || busy}
                onClick={() => actions.unlock.mutate(attempt.id)}
              >
                Start coding
              </button>
            </div>
          ) : (
            <CodeEditor
              value={code}
              onChange={updateCode}
              markers={markers}
              language={exercise.language}
              onReady={(e) => (editor.current = e)}
            />
          )}
        </div>
        <div className="tabs">
          <div className="tab-bar" role="tablist">
            {tabs.map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={tab === t.id}
                className={`tab ${tab === t.id ? "active" : ""}`}
                onClick={() => setTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </div>
          <div className="tab-body">
            {tab === "results" && (
              <>
                {judge.error && <p className="error">{judge.error.message}</p>}
                {judged ? (
                  <ResultsPanel
                    key={judged.run}
                    attemptId={attempt.id}
                    result={judged.result}
                    code={judged.code}
                    onJump={jump}
                  />
                ) : (
                  <p className="dim">
                    {locked
                      ? "Answer the reasoning questions to unlock the editor."
                      : `Run (${MOD}↵) judges the samples and your custom tests. Submit (${MOD}⇧↵) judges samples and hidden tests.`}
                  </p>
                )}
              </>
            )}
            {tab === "reasoning" && <ReasoningPanel attempt={attempt} onAnswer={answer} busy={busy} />}
            {tab === "hints" && <HintsPanel attempt={attempt} onUnlock={() => actions.hint.mutate(attempt.id)} busy={busy} />}
            {tab === "stress" && (
              <>
                {exercise.stress_iterations !== null && (
                  <StressPanel
                    exercise={exercise}
                    attemptId={attempt.id}
                    jobId={stressJob}
                    onJob={setStressJob}
                    getCode={() => codeRef.current}
                    locked={locked}
                    onJump={jump}
                  />
                )}
                <CustomTestsPanel exerciseId={exercise.id} />
              </>
            )}
            {tab === "review" && reviewStatus.data?.enabled && (
              <ReviewPanel
                attempt={attempt}
                model={reviewStatus.data.model}
                language={exercise.language}
                getCode={() => codeRef.current}
                onJump={jump}
              />
            )}
            {tab === "debrief" && <DebriefPanel attempt={attempt} onGiveUp={giveUp} busy={busy} />}
          </div>
        </div>
      </section>
    </div>
  );
}
