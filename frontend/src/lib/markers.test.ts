import { describe, expect, it } from "vitest";
import { toMarkers } from "./markers";

const diag = (file: string, line: number, col: number, severity: "error" | "warning" | "note" = "error") => ({
  file,
  line,
  col,
  severity,
  message: `${file}:${line}`,
});

describe("toMarkers", () => {
  it("keeps the user's file and pins located-nowhere errors to line 1", () => {
    const markers = toMarkers(
      [diag("user.cpp", 4, 7), diag("harness.cpp", 9, 1), diag("", 0, 0), diag("user.cpp", 2, 3, "warning")],
      "user.cpp",
    );
    expect(markers.map((m) => [m.startLineNumber, m.startColumn, m.severity])).toEqual([
      [4, 7, "error"],
      [1, 1, "error"],
      [2, 3, "warning"],
    ]);
  });

  it("spans one character", () => {
    const [marker] = toMarkers([diag("main.cpp", 3, 5)], "main.cpp");
    expect(marker).toMatchObject({ startColumn: 5, endColumn: 6, endLineNumber: 3 });
  });
});
