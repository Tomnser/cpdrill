import type { AttemptView } from "../api/client";
import { useNow } from "../hooks/useNow";
import { attemptElapsedMs, formatDuration } from "../lib/time";

/** Wall clock from "Start coding" to the end of the attempt, against the exercise's target. */
export function AttemptTimer({ attempt }: { attempt: AttemptView }) {
  const running = attempt.unlocked_at !== null && attempt.ended_at === null;
  const now = useNow(running);
  const elapsed = attemptElapsedMs(attempt, now);
  const target = attempt.target_minutes * 60_000;
  if (elapsed === null) {
    return (
      <span className="timer dim" title="The timer starts when you start coding">
        –:–– / {attempt.target_minutes}:00
      </span>
    );
  }
  return (
    <span
      className={`timer ${elapsed > target ? "over" : ""} ${running ? "" : "stopped"}`}
      title={`Time since you started coding; target ${attempt.target_minutes} min`}
    >
      {formatDuration(elapsed)} / {attempt.target_minutes}:00
    </span>
  );
}
