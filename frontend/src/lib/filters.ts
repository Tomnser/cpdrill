import type { ExerciseSummary } from "../api/client";

export interface ExerciseFilter {
  track: string;
  tag: string;
  difficulty: string;
  disguise: "all" | "disguised" | "revealed";
}

export const NO_FILTER: ExerciseFilter = { track: "", tag: "", difficulty: "", disguise: "all" };

export function applyFilter(exercises: ExerciseSummary[], filter: ExerciseFilter): ExerciseSummary[] {
  return exercises.filter(
    (e) =>
      (!filter.track || e.track === filter.track) &&
      (!filter.tag || e.tags.includes(filter.tag)) &&
      (!filter.difficulty || e.difficulty === Number(filter.difficulty)) &&
      (filter.disguise === "all" || e.disguised === (filter.disguise === "disguised")),
  );
}

/** Tags offered in the filter; disguised exercises contribute none, so nothing leaks. */
export function allTags(exercises: ExerciseSummary[]): string[] {
  return [...new Set(exercises.flatMap((e) => e.tags))].sort();
}
