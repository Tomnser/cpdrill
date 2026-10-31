import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import type { DrillItemView, DrillView, Track } from "../api/client";
import { useActiveDrill, useDrill, useDrillActions, useExercises } from "../api/queries";
import { VerdictBadge } from "../components/VerdictBadge";
import { useNow } from "../hooks/useNow";
import { allTags } from "../lib/filters";
import { formatDuration, remainingMs } from "../lib/time";
import { ExerciseSession } from "./ExercisePage";

const TRACKS: Track[] = ["basics", "stl", "algorithms"];

/** Drill setup, or a link back to the drill that is still running. */
export function DrillSetupPage() {
  const active = useActiveDrill();
  const exercises = useExercises();
  const { start } = useDrillActions();
  const navigate = useNavigate();
  const [tracks, setTracks] = useState<Track[]>([]);
  const [tags, setTags] = useState<string[]>([]);
  const [count, setCount] = useState(5);
  const [minutes, setMinutes] = useState(15);
  const tagOptions = useMemo(() => allTags(exercises.data?.exercises ?? []), [exercises.data]);

  if (active.isPending) return <p className="page-message">Loading…</p>;
  if (active.data) {
    return (
      <div className="drill-setup">
        <h1>Drill</h1>
        <p>
          A drill is still running.{" "}
          <Link to={`/drill/${active.data.id}`}>
            Resume it (exercise {(active.data.current ?? 0) + 1} of {active.data.items.length})
          </Link>
        </p>
      </div>
    );
  }

  const toggle = <T,>(list: T[], value: T) => (list.includes(value) ? list.filter((v) => v !== value) : [...list, value]);
  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    start.mutate(
      { tracks, tags, count, minutes_each: minutes },
      { onSuccess: (drill) => navigate(`/drill/${drill.id}`) },
    );
  };

  return (
    <form className="drill-setup" onSubmit={submit}>
      <h1>Drill</h1>
      <p className="dim">
        Timed exercises in a row: due reviews first, then unsolved ones, then the least recently practised. When the
        countdown hits zero the exercise counts as a timeout and the next one starts. Skipping counts as giving up.
      </p>
      <fieldset>
        <legend>Tracks (none = all)</legend>
        {TRACKS.map((t) => (
          <label key={t} className="check">
            <input type="checkbox" checked={tracks.includes(t)} onChange={() => setTracks(toggle(tracks, t))} /> {t}
          </label>
        ))}
      </fieldset>
      <fieldset>
        <legend>Tags (none = any; otherwise at least one)</legend>
        {tagOptions.length === 0 && <span className="dim small">No tags to pick from.</span>}
        {tagOptions.map((t) => (
          <label key={t} className="check">
            <input type="checkbox" checked={tags.includes(t)} onChange={() => setTags(toggle(tags, t))} /> {t}
          </label>
        ))}
      </fieldset>
      <div className="drill-numbers">
        <label>
          Exercises{" "}
          <input type="number" min={1} max={50} value={count} onChange={(e) => setCount(Number(e.target.value))} />
        </label>
        <label>
          Minutes each{" "}
          <input
            type="number"
            min={1}
            max={180}
            value={minutes}
            onChange={(e) => setMinutes(Number(e.target.value))}
          />
        </label>
      </div>
      {start.error && <p className="error">{start.error.message}</p>}
      <button type="submit" className="primary" disabled={start.isPending}>
        Start drill
      </button>
    </form>
  );
}

export function DrillPage() {
  const { drillId = "" } = useParams();
  const drill = useDrill(Number(drillId));
  if (drill.isPending) return <p className="page-message">Loading…</p>;
  if (drill.error) return <p className="page-message error">{drill.error.message}</p>;
  const item = drill.data.current === null ? undefined : drill.data.items[drill.data.current];
  if (item === undefined) return <DrillSummary drill={drill.data} />;
  return <DrillRun drill={drill.data} item={item} />;
}

const OPEN: DrillItemView["status"][] = ["locked", "active"];

function DrillRun({ drill, item }: { drill: DrillView; item: DrillItemView }) {
  const { step } = useDrillActions();
  const open = OPEN.includes(item.status);
  const now = useNow(open);
  const left = item.deadline_at === null ? null : remainingMs(item.deadline_at, now);
  const timedOut = useRef<number | null>(null);
  const act = (action: "next" | "skip" | "end") => step.mutate({ drillId: drill.id, action });

  // At zero the server ends the attempt as a timeout; `next` applies that and moves on.
  useEffect(() => {
    if (open && left !== null && left <= 0 && timedOut.current !== item.pos) {
      timedOut.current = item.pos;
      step.mutate({ drillId: drill.id, action: "next" });
    }
  }, [open, left, item.pos, drill.id, step]);

  const end = () => {
    if (window.confirm("End the drill? The current exercise counts as given up.")) act("end");
  };

  return (
    <div className="drill-run">
      <div className="drill-bar">
        <strong>
          Drill · {item.pos + 1} of {drill.items.length}
        </strong>
        <span className="dim">{drill.solved} solved</span>
        <div className="spacer" />
        {open && left !== null && (
          <span className={`countdown ${left < 60_000 ? "urgent" : ""}`} title="Time left for this exercise">
            {formatDuration(left)}
          </span>
        )}
        {!open && <span className={`status status-${item.status}`}>{STATUS_TEXT[item.status]}</span>}
        {open ? (
          <button type="button" onClick={() => act("skip")} disabled={step.isPending}>
            Skip
          </button>
        ) : (
          <button type="button" className="primary" onClick={() => act("next")} disabled={step.isPending}>
            {item.pos + 1 < drill.items.length ? "Next exercise" : "Finish drill"}
          </button>
        )}
        <button type="button" onClick={end} disabled={step.isPending}>
          End drill
        </button>
      </div>
      {step.error && <div className="action-error error">{step.error.message}</div>}
      {item.attempt_id !== null && (
        <ExerciseSession key={item.pos} exerciseId={item.exercise_id} drillAttemptId={item.attempt_id} />
      )}
    </div>
  );
}

const STATUS_TEXT: Record<DrillItemView["status"], string> = {
  pending: "Not reached",
  locked: "Reasoning",
  active: "In progress",
  solved: "Solved",
  gave_up: "Skipped",
  timeout: "Time's up",
};

function DrillSummary({ drill }: { drill: DrillView }) {
  const reached = drill.items.filter((i) => i.status !== "pending");
  const totalMs = drill.items.reduce((sum, i) => sum + (i.status === "solved" ? (i.elapsed_ms ?? 0) : 0), 0);
  return (
    <div className="drill-summary">
      <h1>Drill summary</h1>
      <p>
        Solved <strong>{drill.solved}</strong> of {drill.items.length}
        {reached.length < drill.items.length && ` (${drill.items.length - reached.length} not reached)`} ·{" "}
        {drill.minutes_each} min each · total solve time {formatDuration(totalMs)}
      </p>
      <table className="plain-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Exercise</th>
            <th>Result</th>
            <th className="num">Time</th>
            <th>Submits</th>
          </tr>
        </thead>
        <tbody>
          {drill.items.map((item) => (
            <tr key={item.pos}>
              <td className="dim">{item.pos + 1}</td>
              <td>
                <Link to={`/exercises/${item.exercise_id}`}>{item.title}</Link>
              </td>
              <td>
                <span className={`status status-${item.status}`}>{STATUS_TEXT[item.status]}</span>
              </td>
              <td className="num">{item.elapsed_ms === null ? "–" : formatDuration(item.elapsed_ms)}</td>
              <td className="verdicts">
                {item.verdicts.length === 0 ? (
                  <span className="dim">–</span>
                ) : (
                  item.verdicts.map((v, i) => <VerdictBadge key={i} verdict={v} />)
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        <Link to="/drill">Start another drill</Link> · <Link to="/">Dashboard</Link>
      </p>
    </div>
  );
}
