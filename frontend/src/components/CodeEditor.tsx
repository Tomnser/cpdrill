import Editor, { type OnMount } from "@monaco-editor/react";
import { useEffect, useRef } from "react";
import type { Marker } from "../lib/markers";
import { monaco } from "../monaco/setup";

const SEVERITY: Record<Marker["severity"], monaco.MarkerSeverity> = {
  error: monaco.MarkerSeverity.Error,
  warning: monaco.MarkerSeverity.Warning,
  note: monaco.MarkerSeverity.Info,
};

export type EditorHandle = monaco.editor.IStandaloneCodeEditor;

interface Props {
  value: string;
  onChange: (value: string) => void;
  markers: Marker[];
  language: string;
  onReady?: (editor: EditorHandle) => void;
}

export function CodeEditor({ value, onChange, markers, language, onReady }: Props) {
  const editorRef = useRef<EditorHandle | null>(null);

  const handleMount: OnMount = (editor) => {
    editorRef.current = editor;
    onReady?.(editor);
    editor.focus();
  };

  useEffect(() => {
    const model = editorRef.current?.getModel();
    if (!model) return;
    monaco.editor.setModelMarkers(
      model,
      "cpdrill",
      markers.map((m) => ({ ...m, severity: SEVERITY[m.severity] })),
    );
  }, [markers]);

  return (
    <Editor
      language={language}
      theme="vs-dark"
      value={value}
      onChange={(next) => onChange(next ?? "")}
      onMount={handleMount}
      options={{
        fontSize: 14,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        automaticLayout: true,
        tabSize: 4,
        renderWhitespace: "selection",
      }}
    />
  );
}
