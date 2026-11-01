import { describe, expect, it } from "vitest";
import { regionCode, regionLabel, reviewTitle, sortedIssues } from "./review";

const issue = (severity: "high" | "medium" | "low", start_line: number, end_line = start_line) => ({
  severity,
  start_line,
  end_line,
  question: null,
  explanation: "x",
  fix: null,
});

describe("review", () => {
  it("orders issues by severity, then by line", () => {
    const sorted = sortedIssues([issue("low", 1), issue("high", 9), issue("medium", 2), issue("high", 3)]);
    expect(sorted.map((i) => `${i.severity}:${i.start_line}`)).toEqual(["high:3", "high:9", "medium:2", "low:1"]);
  });

  it("labels regions", () => {
    expect(regionLabel({ start_line: 4, end_line: 4 })).toBe("line 4");
    expect(regionLabel({ start_line: 4, end_line: 7 })).toBe("lines 4–7");
  });

  it("cuts the region out of the reviewed code", () => {
    const code = "a\nb\nc\nd\n";
    expect(regionCode(code, { start_line: 2, end_line: 3 })).toBe("b\nc");
    expect(regionCode(code, { start_line: 4, end_line: 4 })).toBe("d");
  });

  it("titles a review by mode and what was judged", () => {
    expect(reviewTitle({ mode: "socratic", submission_kind: "run", verdict: "WA" })).toBe(
      "Socratic review of your Run (WA)",
    );
    expect(reviewTitle({ mode: "full", submission_kind: "submit", verdict: "AC" })).toBe(
      "Full review of your Submit (AC)",
    );
  });
});
