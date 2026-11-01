import { SafeDiffEditor } from "../components/SafeDiffEditor";
import { useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, type LibraryEntryView } from "../api/client";
import { useLibrary } from "../api/queries";
import { CodeBlock } from "../components/CodeBlock";
import { CopyButton } from "../components/CopyButton";
import { previousVersion, sectionAnchor, shownVersion } from "../lib/library";
import { formatDateTime } from "../lib/time";

const LOCKED = 423;

export function LibraryPage() {
  const library = useLibrary();

  if (library.error) {
    const locked = library.error instanceof ApiError && library.error.status === LOCKED;
    return (
      <div className="library-page">
        <h1>Template library</h1>
        <p className={locked ? "locked-message" : "error"}>
          {locked ? "🔒 " : ""}
          {library.error.message}
        </p>
      </div>
    );
  }
  if (!library.data) return <p className="page-message">Loading…</p>;
  const { sections } = library.data;

  return (
    <div className="library-page">
      <div className="library-head">
        <h1>Template library</h1>
        <div className="spacer" />
        {sections.length > 0 && (
          <>
            <a className="button" href="/api/library/export.md" download>
              Export Markdown
            </a>
            <a className="button" href="/api/library/export.tex" download>
              Export LaTeX
            </a>
          </>
        )}
      </div>
      {sections.length === 0 ? (
        <p className="dim">
          The library is empty. When you solve an exercise that has a library entry, use{" "}
          <em>Save to library</em> next to the Accepted banner.
        </p>
      ) : (
        <>
          <nav className="library-toc">
            {sections.map((s) => (
              <a key={s.section} href={`#${sectionAnchor(s.section)}`}>
                {s.title} <span className="dim">({s.entries.length})</span>
              </a>
            ))}
          </nav>
          {sections.map((s) => (
            <section key={s.section} id={sectionAnchor(s.section)}>
              <h2>{s.title}</h2>
              {s.entries.map((entry) => (
                <LibraryEntry key={entry.name} entry={entry} />
              ))}
            </section>
          ))}
        </>
      )}
    </div>
  );
}

function LibraryEntry({ entry }: { entry: LibraryEntryView }) {
  const [chosen, setChosen] = useState<number | null>(null);
  const [compare, setCompare] = useState(false);
  const shown = shownVersion(entry, chosen);
  const previous = previousVersion(entry, shown.version);
  const latest = entry.versions.length;

  return (
    <article className="library-entry card">
      <header className="library-entry-head">
        <h3>{entry.name}</h3>
        {entry.versions.length > 1 ? (
          <select
            aria-label={`${entry.name} version`}
            value={shown.version}
            onChange={(e) => setChosen(Number(e.target.value))}
          >
            {[...entry.versions].reverse().map((v) => (
              <option key={v.version} value={v.version}>
                v{v.version}
                {v.version === latest ? " (current)" : ""} · {formatDateTime(v.created_at)}
              </option>
            ))}
          </select>
        ) : (
          <span className="dim small">v1 · {formatDateTime(shown.created_at)}</span>
        )}
        <span className="dim small">
          from{" "}
          {shown.exercise_title === null ? (
            shown.exercise_id
          ) : (
            <Link to={`/exercises/${shown.exercise_id}`}>{shown.exercise_title}</Link>
          )}
        </span>
        <div className="spacer" />
        {previous && (
          <label className="check small">
            <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
            compare with v{previous.version}
          </label>
        )}
        <CopyButton text={shown.code} />
      </header>
      {compare && previous ? (
        <>
          <div className="label">
            v{previous.version} (left) vs v{shown.version} (right)
          </div>
          <div className="diff library-diff">
            <SafeDiffEditor
              original={previous.code}
              modified={shown.code}
              language="cpp"
              theme="vs-dark"
              options={{
                readOnly: true,
                renderSideBySide: true,
                minimap: { enabled: false },
                scrollBeyondLastLine: false,
                automaticLayout: true,
              }}
            />
          </div>
        </>
      ) : (
        <CodeBlock code={shown.code} language="cpp" />
      )}
    </article>
  );
}
