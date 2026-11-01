import { DiffEditor, type DiffEditorProps, type MonacoDiffEditor } from "@monaco-editor/react";
import { useEffect, useRef } from "react";

/**
 * Monaco's DiffEditor, torn down in the order Monaco requires.
 *
 * The wrapper's own cleanup disposes both models before the editor, and Monaco reports "TextModel
 * got disposed before DiffEditorWidget model got reset" whenever a diff unmounts (for example
 * when leaving the Results tab). Here the wrapper keeps the models; this component disposes the
 * editor first and its models after it. The wrapper's later dispose of the editor is a no-op.
 */
export function SafeDiffEditor({ onMount, ...props }: DiffEditorProps) {
  const editor = useRef<MonacoDiffEditor | null>(null);

  useEffect(
    () => () => {
      const current = editor.current;
      if (current === null) return;
      const models = current.getModel();
      current.dispose();
      models?.original.dispose();
      models?.modified.dispose();
    },
    [],
  );

  return (
    <DiffEditor
      {...props}
      keepCurrentOriginalModel
      keepCurrentModifiedModel
      onMount={(mounted, monaco) => {
        editor.current = mounted;
        onMount?.(mounted, monaco);
      }}
    />
  );
}
