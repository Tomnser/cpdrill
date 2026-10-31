import { describe, expect, it } from "vitest";
import { formatBytes, hiddenInputSummary, testLabel } from "./format";

describe("format", () => {
  it("formats sizes", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(3 * 1024 * 1024)).toBe("3.0 MB");
  });

  it("labels tests by group", () => {
    expect(testLabel({ group: "hidden", index: 3, name: "gen-07" })).toBe("Hidden #3");
    expect(testLabel({ group: "sample", index: 1, name: "01" })).toBe("Sample 1");
    expect(testLabel({ group: "custom", index: 0, name: "12" })).toBe("Custom #12");
  });

  it("summarises hidden inputs without data", () => {
    expect(hiddenInputSummary({ input_lines: 1, input_bytes: 20 })).toBe("input: 1 line, 20 B");
    expect(hiddenInputSummary({ input_lines: 200001, input_bytes: 2_400_000 })).toBe("input: 200001 lines, 2.3 MB");
  });
});
