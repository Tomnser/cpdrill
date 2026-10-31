import type { TestResult, Verdict } from "../api/client";

export const VERDICT_LABEL: Record<Verdict, string> = {
  AC: "Accepted",
  WA: "Wrong answer",
  TLE: "Time limit exceeded",
  RE: "Runtime error",
  CE: "Compilation error",
};

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatMemoryKb(kb: number): string {
  return formatBytes(kb * 1024);
}

export function testLabel(test: Pick<TestResult, "group" | "index" | "name">): string {
  if (test.group === "hidden") return `Hidden #${test.index}`;
  if (test.group === "sample") return `Sample ${test.index}`;
  return `Custom #${test.name}`;
}

/** Shown instead of the data of a hidden test. */
export function hiddenInputSummary(test: Pick<TestResult, "input_lines" | "input_bytes">): string {
  const lines = `${test.input_lines} line${test.input_lines === 1 ? "" : "s"}`;
  return `input: ${lines}, ${formatBytes(test.input_bytes)}`;
}
