import { SafeDiffEditor } from "./SafeDiffEditor";

const LINE_HEIGHT = 19;

/** Expected (left) vs actual (right) output. */
export function DiffView({ expected, actual }: { expected: string; actual: string }) {
  const lines = Math.max(expected.split("\n").length, actual.split("\n").length);
  const height = Math.min(Math.max(lines, 3), 18) * LINE_HEIGHT + 8;
  return (
    <div className="diff" style={{ height }}>
      <SafeDiffEditor
        original={expected}
        modified={actual}
        language="plaintext"
        theme="vs-dark"
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          automaticLayout: true,
          renderOverviewRuler: false,
          lineNumbersMinChars: 3,
          ignoreTrimWhitespace: false,
        }}
      />
    </div>
  );
}
