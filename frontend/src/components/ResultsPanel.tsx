import type { JudgeResult } from "../api/client";
import { VERDICT_LABEL } from "../lib/format";
import { TestRow } from "./TestRow";
import { VerdictBadge } from "./VerdictBadge";

interface Props {
  attemptId: number;
  result: JudgeResult;
  code: string;
  onJump: (line: number, column: number) => void;
}

export function ResultsPanel({ attemptId, result, code, onJump }: Props) {
  const errors = result.diagnostics.filter((d) => d.severity === "error");
  const warnings = result.diagnostics.filter((d) => d.severity === "warning");
  const shown = errors.length > 0 ? errors : warnings;
  const hasCustom = result.tests.some((t) => t.group === "custom");
  const passedHidden = result.tests.filter((t) => t.group === "hidden" && t.verdict === "AC").length;

  return (
    <div className="results">
      <div className={`results-summary summary-${result.verdict}`}>
        <VerdictBadge verdict={result.verdict} long />
        <span>{result.kind === "submit" ? "samples + hidden" : hasCustom ? "samples + custom" : "samples"}</span>
        {result.kind === "submit" && result.verdict !== "CE" && (
          <span>
            hidden {passedHidden}/{result.hidden_total}
          </span>
        )}
      </div>
      <div className="compiler-line dim small" title={result.flags.join(" ")}>
        {result.compiler} · {result.flags.slice(0, 5).join(" ")}
        {result.cached && " · cached build"}
      </div>

      {shown.length > 0 && (
        <div className="diagnostics">
          <div className="label">
            {errors.length > 0 ? `${errors.length} error(s)` : `${warnings.length} warning(s)`}
          </div>
          <ul>
            {shown.map((d, i) => (
              <li key={i}>
                <button type="button" className="link-button" onClick={() => onJump(d.line, d.col)}>
                  {result.user_file}:{Math.max(d.line, 1)}:{Math.max(d.col, 1)}
                </button>{" "}
                <span className={d.severity}>{d.message}</span>
              </li>
            ))}
          </ul>
          {result.verdict === "CE" && (
            <details>
              <summary>Full compiler output</summary>
              <pre className="io">{result.compile_log}</pre>
            </details>
          )}
        </div>
      )}

      {result.verdict !== "CE" && (
        <ul className="test-list" aria-label={VERDICT_LABEL[result.verdict]}>
          {result.tests.map((test) => (
            <TestRow key={`${test.group}/${test.name}`} attemptId={attemptId} test={test} code={code} />
          ))}
        </ul>
      )}
    </div>
  );
}
