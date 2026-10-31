import type { AttemptView } from "../api/client";

/** `m:ss`, or `h:mm:ss` from an hour up. Negative durations show as 0:00. */
export function formatDuration(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const seconds = String(total % 60).padStart(2, "0");
  return hours > 0 ? `${hours}:${String(minutes).padStart(2, "0")}:${seconds}` : `${minutes}:${seconds}`;
}

/** Timer value: unlock to end (or to `now` while running); null before the editor unlocks. */
export function attemptElapsedMs(
  attempt: Pick<AttemptView, "unlocked_at" | "ended_at" | "elapsed_ms">,
  now: number,
): number | null {
  if (attempt.unlocked_at === null) return null;
  if (attempt.ended_at !== null) {
    return attempt.elapsed_ms ?? Date.parse(attempt.ended_at) - Date.parse(attempt.unlocked_at);
  }
  return Math.max(0, now - Date.parse(attempt.unlocked_at));
}

export function remainingMs(deadline: string, now: number): number {
  return Date.parse(deadline) - now;
}

/** "Tue 3 Mar" for a YYYY-MM-DD local date; `weekdayOnly` gives "Tue". */
export function formatDay(isoDate: string, weekdayOnly = false): string {
  // A date-time without an offset is read as local time.
  const day = new Date(`${isoDate}T00:00:00`);
  return day.toLocaleDateString(
    undefined,
    weekdayOnly ? { weekday: "short" } : { weekday: "short", day: "numeric", month: "short" },
  );
}

/** "3 Mar 2026, 14:05" (local) for a stored UTC timestamp. */
export function formatDateTime(stamp: string): string {
  return new Date(stamp).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
