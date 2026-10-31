import type { Diagnostic, ExerciseDetail, StressJobView } from "../api/client";
import { useStressActions, useStressJob } from "../api/queries";
import { isRunning, stressPercent, stressSummary } from "../lib/stress";
import { CopyButton } from "./CopyButton";
import { DiffView } from "./DiffView";
import { VerdictBadge } from "./VerdictBadge";

interface Props {
  exercise: ExerciseDetail;
  attemptId: number;
  jobId: number | null;
  onJob: (jobId: number) => void;
  /** The editor's current code, read when the run starts. */
  getCode: () => string;
  locked: boolean;
  onJump: (line: number, column: number) => void;
}

/** generator → brute force vs your code, stopping at the first difference. */
export function StressPanel({ exercise, attemptId, jobId, onJob, getCode, locked, onJump }: Props) {
  const job = useStressJob(jobId);
  const actions = useStressActions(exercise.id, attemptId);
  const data = job.data;
  const running = data !== undefined && isRunning(data.status);
  const error = actions.start.error ?? actions.cancel.error ?? job.error;

  const start = () => actions.start.mutate(getCode(), { onSuccess: (started) => onJob(started.id) });

  return (
    <div className="stress">
      <div className="stress-controls">
        {running ? (
          <button type="button" onClick={() => actions.cancel.mutate(data.id)} disabled={actions.cancel.isPending}>
            Cancel
          </button>
        ) : (
          <button type="button" className="primary" onClick={start} disabled={locked || actions.start.isPending}>
            {data ? "Stress test again" : "Start stress test"}
          </button>
        )}
        <span className="dim small">
          up to {exercise.stress_iterations} random inputs from the generator, compared with a brute force
        </span>
      </div>
      {locked && <p className="dim">Answer the reasoning questions to unlock stress testing.</p>}
      {error && <p className="error">{error.message}</p>}
      {data && <StressJob job={data} onJump={onJump} />}
    </div>
  );
}

function StressJob({ job, onJump }: { job: StressJobView; onJump: (line: number, column: number) => void }) {
  return (
    <div className={`stress-job stress-${job.status}`}>
      <div className="stress-progress">
        <div className="meter" role="progressbar" aria-valuenow={job.done} aria-valuemin={0} aria-valuemax={job.total}>
          <div className={`meter-fill ${job.status}`} style={{ width: `${stressPercent(job)}%` }} />
        </div>
        <span className="test-num">
          {job.done} / {job.total}
        </span>
      </div>
      <p className="stress-summary">{stressSummary(job)}</p>
      {job.status === "error" && job.error && <pre className="io">{job.error}</pre>}
      {job.status === "ce" && <CompileErrors job={job} onJump={onJump} />}
      {job.mismatch && <Mismatch job={job} />}
    </div>
  );
}

function CompileErrors({ job, onJump }: { job: StressJobView; onJump: (line: number, column: number) => void }) {
  const errors = job.diagnostics.filter((d: Diagnostic) => d.severity === "error");
  return (
    <div className="diagnostics">
      <ul>
        {errors.map((d, i) => (
          <li key={i}>
            <button type="button" className="link-button" onClick={() => onJump(d.line, d.col)}>
              {job.user_file}:{Math.max(d.line, 1)}:{Math.max(d.col, 1)}
            </button>{" "}
            <span className="error">{d.message}</span>
          </li>
        ))}
      </ul>
      <details>
        <summary>Full compiler output</summary>
        <pre className="io">{job.compile_log}</pre>
      </details>
    </div>
  );
}

function Mismatch({ job }: { job: StressJobView }) {
  const actions = useStressActions(job.exercise_id, job.attempt_id);
  const mismatch = job.mismatch;
  if (!mismatch) return null;
  return (
    <div className="mismatch">
      <div className="mismatch-head">
        <VerdictBadge verdict={mismatch.verdict} />
        <span>seed {mismatch.seed}</span>
        {mismatch.message && <span className="test-message">{mismatch.message}</span>}
        <div className="spacer" />
        {job.saved_test_id !== null ? (
          <span className="dim small">Saved as custom test #{job.saved_test_id}; Run now includes it.</span>
        ) : (
          <button type="button" onClick={() => actions.save.mutate(job.id)} disabled={actions.save.isPending}>
            Add as custom test
          </button>
        )}
      </div>
      {actions.save.error && <p className="error">{actions.save.error.message}</p>}
      <div className="label">
        Input ({mismatch.input_lines} lines) <CopyButton text={mismatch.input} />
      </div>
      <pre className="io">{mismatch.input}</pre>
      <div className="label">Brute force (left) vs your output (right)</div>
      <DiffView expected={mismatch.expected} actual={mismatch.actual} />
    </div>
  );
}
