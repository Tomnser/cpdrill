import { useEffect, useState } from "react";
import { monaco } from "../monaco/setup";

/** Read-only highlighted code, coloured by Monaco's own tokenizer (no second highlighter). */
export function CodeBlock({ code, language }: { code: string; language: string }) {
  const [html, setHtml] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    // The editors use vs-dark; colorize uses whatever theme is active.
    monaco.editor.setTheme("vs-dark");
    void monaco.editor.colorize(code, language, { tabSize: 4 }).then((coloured) => {
      if (current) setHtml(coloured);
    });
    return () => {
      current = false;
    };
  }, [code, language]);

  // colorize escapes the source, so its output is safe to insert.
  return html === null ? (
    <pre className="code-block">{code}</pre>
  ) : (
    <pre className="code-block" dangerouslySetInnerHTML={{ __html: html }} />
  );
}
