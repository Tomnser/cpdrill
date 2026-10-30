import { useState } from "react";
import type { JudgeResult, TestResult } from "../api/client";
import { useDebugRun, useToolchain } from "../api/queries";
import { formatMemoryKb, hiddenInputSummary, testLabel } from "../lib/format";
import { DiffView } from "./DiffView";
import { VerdictBadge } from "./VerdictBadge";

interface Props {
  exerciseId: string;
  test: TestResult;
  /** The code that produced this result, re-run as-is with sanitizers. */
  code: string;
}

export function TestRow({ exerciseId, test, code }: Props) {
  const isHidden = test.group === "hidden";
  const [open, setOpen] = useState(!isHidden && test.verdict !== "AC");
  const debug = useDebugRun(exerciseId);
  const debugAvailable = useToolchain().data?.find((t) => t.language === "cpp")?.debug.available ?? false;
  const canDebug = test.verdict === "RE" && test.group !== "custom" && debugAvailable;

  return (
    <li className={`test-row ${open ? "open" : ""}`}>
      <button type="button" className="test-head" onClick={() => setOpen(!open)} disabled={isHidden && !canDebug}>
        <span className="test-label">{testLabel(test)}</span>
        <VerdictBadge verdict={test.verdict} />
        <span className="test-num">{test.time_ms} ms</span>
        <span className={`test-num ${test.over_memory_limit ? "warn" : ""}`}>
          {formatMemoryKb(test.peak_memory_kb)}
          {test.over_memory_limit && " ⚠"}
        </span>
        <span className="test-message">
          {isHidden && test.verdict !== "AC" ? `failed hidden test #${test.index} · ${hiddenInputSummary(test)}` : ""}
          {test.message && (isHidden && test.verdict !== "AC" ? ` · ${test.message}` : test.message)}
        </span>
      </button>
      {open && (
        <div className="test-body">
          {test.over_memory_limit && (
            <p className="warn small">Peak memory is over the limit. This is advisory: macOS cannot enforce memory limits.</p>
          )}
          {!isHidden && test.input !== null && (
            <>
              <div className="label">Input</div>
              <pre className="io">{test.input}</pre>
              <div className="label">Expected (left) vs your output (right)</div>
              <DiffView expected={test.expected ?? ""} actual={test.actual ?? ""} />
            </>
          )}
          {test.stderr && (
            <>
              <div className="label">stderr</div>
              <pre className="io">{test.stderr}</pre>
            </>
          )}
          {canDebug && (
            <div className="debug">
              <button type="button" onClick={() => debug.mutate({ code, target: { group: test.group as "sample" | "hidden", name: test.name } })} disabled={debug.isPending}>
                {debug.isPending ? "Running with sanitizers…" : "Re-run with sanitizers"}
              </button>
              {debug.error && <p className="error">{debug.error.message}</p>}
              {debug.data && <DebugOutput result={debug.data} />}
            </div>
          )}
        </div>
      )}
    </li>
  );
}

function DebugOutput({ result }: { result: JudgeResult }) {
  const run = result.tests[0];
  return (
    <div className="debug-output">
      <div className="label">
        {result.compiler} · {result.flags.filter((f) => f.startsWith("-fsanitize") || f.startsWith("-O")).join(" ")} ·{" "}
        <VerdictBadge verdict={result.verdict} />
      </div>
      <pre className="io">{run ? run.stderr || "(no sanitizer output: the run did not fail under sanitizers)" : result.compile_log}</pre>
    </div>
  );
}
