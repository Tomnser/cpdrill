import { SafeDiffEditor } from "./SafeDiffEditor";
import type { AttemptView } from "../api/client";
import { useDebrief } from "../api/queries";
import { Markdown } from "./Markdown";

interface Props {
  attempt: AttemptView;
  onGiveUp: () => void;
  busy: boolean;
}

export function DebriefPanel({ attempt, onGiveUp, busy }: Props) {
  const ended = attempt.ended_at !== null;
  const debrief = useDebrief(attempt.id, ended);

  if (!ended) {
    return (
      <div className="debrief-locked">
        <p>The debrief and the reference solution open after an accepted submit.</p>
        <button type="button" onClick={onGiveUp} disabled={busy}>
          Give up and show the debrief
        </button>
        <p className="dim small">Giving up ends this attempt; for review scheduling it counts as "again".</p>
      </div>
    );
  }
  if (debrief.isPending) return <p className="dim">Loading debrief…</p>;
  if (debrief.error) return <p className="error">{debrief.error.message}</p>;
  const { data } = debrief;
  return (
    <div className="debrief">
      <div className="chips">
        <span className="chip">{data.technique}</span>
        {data.tags.map((t) => (
          <span key={t} className="tag">
            {t}
          </span>
        ))}
      </div>
      <Markdown source={data.debrief} />
      <div className="label">Reference solution (left) vs your code (right)</div>
      <div className="diff debrief-diff">
        <SafeDiffEditor
          original={data.solution}
          modified={data.code}
          language="cpp"
          theme="vs-dark"
          options={{
            readOnly: true,
            renderSideBySide: true,
            useInlineViewWhenSpaceIsLimited: false,
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            automaticLayout: true,
          }}
        />
      </div>
    </div>
  );
}
