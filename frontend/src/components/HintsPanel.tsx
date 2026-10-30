import type { AttemptView } from "../api/client";

interface Props {
  attempt: AttemptView;
  onUnlock: () => void;
  busy: boolean;
}

export function HintsPanel({ attempt, onUnlock, busy }: Props) {
  const remaining = attempt.hints_total - attempt.hints.length;
  const canUnlock = attempt.status === "active" && remaining > 0 && !busy;
  return (
    <div className="hints">
      {attempt.hints.length === 0 && <p className="dim">No hints used yet.</p>}
      <ol>
        {attempt.hints.map((hint, i) => (
          <li key={i}>{hint}</li>
        ))}
      </ol>
      {remaining > 0 && (
        <>
          <button type="button" onClick={onUnlock} disabled={!canUnlock}>
            Show hint {attempt.hints.length + 1} of {attempt.hints_total}
          </button>
          <p className="dim small">Every hint is logged and lowers the review grade of this attempt.</p>
        </>
      )}
    </div>
  );
}
