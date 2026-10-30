import type { Diagnostic } from "../api/client";

export interface Marker {
  severity: Diagnostic["severity"];
  message: string;
  startLineNumber: number;
  startColumn: number;
  endLineNumber: number;
  endColumn: number;
}

/**
 * Editor markers for the user's file. The server has already moved errors from the harness
 * or system headers onto the user file; diagnostics without a location (linker errors)
 * are pinned to line 1 so they stay visible.
 */
export function toMarkers(diagnostics: Diagnostic[], userFile: string): Marker[] {
  return diagnostics
    .filter((d) => d.file === userFile || d.file === "")
    .map((d) => {
      const line = Math.max(d.line, 1);
      const column = Math.max(d.col, 1);
      return {
        severity: d.severity,
        message: d.message,
        startLineNumber: line,
        startColumn: column,
        endLineNumber: line,
        endColumn: column + 1,
      };
    });
}
