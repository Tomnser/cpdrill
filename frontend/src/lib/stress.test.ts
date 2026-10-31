import { describe, expect, it } from "vitest";
import { isRunning, stressPercent, stressSummary } from "./stress";

const base = { done: 0, total: 300, mismatch: null };

describe("stress", () => {
  it("knows which jobs are still going", () => {
    expect(isRunning("building")).toBe(true);
    expect(isRunning("running")).toBe(true);
    for (const status of ["passed", "failed", "cancelled", "error", "ce"] as const) {
      expect(isRunning(status)).toBe(false);
    }
  });

  it("computes progress", () => {
    expect(stressPercent({ done: 0, total: 300 })).toBe(0);
    expect(stressPercent({ done: 150, total: 300 })).toBe(50);
    expect(stressPercent({ done: 300, total: 300 })).toBe(100);
    expect(stressPercent({ done: 0, total: 0 })).toBe(0);
  });

  it("summarises a job", () => {
    expect(stressSummary({ ...base, status: "running", done: 12 })).toBe("Testing… 12 / 300");
    expect(stressSummary({ ...base, status: "passed", done: 300 })).toBe("No difference in 300 iterations.");
    expect(stressSummary({ ...base, status: "cancelled", done: 7 })).toBe("Cancelled after 7 / 300.");
    const mismatch = {
      seed: 17,
      verdict: "WA" as const,
      message: "",
      input: "",
      expected: "",
      actual: "",
      input_lines: 1,
      input_bytes: 2,
    };
    expect(stressSummary({ ...base, status: "failed", done: 17, mismatch })).toBe(
      "WA on seed 17 (iteration 17 of 300).",
    );
  });
});
