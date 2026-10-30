import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import type { ExerciseDetail, JudgeResult } from "../api/client";
import { type JudgeAction, useExercise, useJudge } from "../api/queries";
import { CodeEditor, type EditorHandle } from "../components/CodeEditor";
import { ResultsPanel } from "../components/ResultsPanel";
import { Statement } from "../components/Statement";
import { toMarkers } from "../lib/markers";

export function ExercisePage() {
  const { exerciseId = "" } = useParams();
  const { data, error, isPending } = useExercise(exerciseId);
  if (isPending) return <p className="page-message">Loading…</p>;
  if (error) return <p className="page-message error">{error.message}</p>;
  return <Workspace key={data.id} exercise={data} />;
}

const IS_MAC = navigator.platform.toLowerCase().includes("mac");
const MOD = IS_MAC ? "⌘" : "Ctrl+";

function Workspace({ exercise }: { exercise: ExerciseDetail }) {
  const [code, setCode] = useState(exercise.starter);
  // `run` numbers each judge call so the results panel starts fresh (rows open, no debug output).
  const [judged, setJudged] = useState<{ run: number; result: JudgeResult; code: string } | null>(null);
  const judge = useJudge(exercise.id);
  const editor = useRef<EditorHandle | null>(null);
  const codeRef = useRef(code);
  const updateCode = (next: string) => {
    codeRef.current = next;
    setCode(next);
  };

  const trigger = useCallback(
    (action: JudgeAction) => {
      if (judge.isPending) return;
      const submitted = codeRef.current;
      judge.mutate(
        { action, code: submitted },
        { onSuccess: (result) => setJudged((prev) => ({ run: (prev?.run ?? 0) + 1, result, code: submitted })) },
      );
    },
    [judge],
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

  return (
    <div className="workspace">
      <section className="pane statement-pane">
        <Statement exercise={exercise} />
      </section>
      <section className="pane code-pane">
        <div className="toolbar">
          <span className="dim small">{exercise.user_file}</span>
          <div className="spacer" />
          {judge.isPending && <span className="dim small">{judge.variables?.action === "submit" ? "Submitting…" : "Running…"}</span>}
          <button type="button" onClick={() => trigger("run")} disabled={judge.isPending} title={`${MOD}Enter`}>
            Run <kbd>{MOD}↵</kbd>
          </button>
          <button type="button" className="primary" onClick={() => trigger("submit")} disabled={judge.isPending} title={`${MOD}Shift+Enter`}>
            Submit <kbd>{MOD}⇧↵</kbd>
          </button>
        </div>
        <div className="editor">
          <CodeEditor
            value={code}
            onChange={updateCode}
            markers={markers}
            language={exercise.language}
            onReady={(e) => (editor.current = e)}
          />
        </div>
        <div className="tabs">
          <div className="tab-bar">
            <span className="tab active">Results</span>
          </div>
          <div className="tab-body">
            {judge.error && <p className="error">{judge.error.message}</p>}
            {judged ? (
              <ResultsPanel
                key={judged.run}
                exerciseId={exercise.id}
                result={judged.result}
                code={judged.code}
                onJump={jump}
              />
            ) : (
              <p className="dim">
                Run ({MOD}↵) judges the samples. Submit ({MOD}⇧↵) adds the hidden tests.
              </p>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
