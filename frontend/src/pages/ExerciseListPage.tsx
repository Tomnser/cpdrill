import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useExercises } from "../api/queries";
import { allTags, applyFilter, type ExerciseFilter, NO_FILTER } from "../lib/filters";

const TRACKS = ["basics", "stl", "algorithms"];

export function ExerciseListPage() {
  const { data, error, isPending } = useExercises();
  const [filter, setFilter] = useState<ExerciseFilter>(NO_FILTER);
  const exercises = useMemo(() => data?.exercises ?? [], [data]);
  const shown = useMemo(() => applyFilter(exercises, filter), [exercises, filter]);
  const tags = useMemo(() => allTags(exercises), [exercises]);
  const set = (patch: Partial<ExerciseFilter>) => setFilter((f) => ({ ...f, ...patch }));

  if (isPending) return <p className="page-message">Loading exercises…</p>;
  if (error) return <p className="page-message error">{error.message}</p>;

  return (
    <div className="list-page">
      {data.errors.length > 0 && (
        <div className="load-errors">
          <strong>{data.errors.length} exercise folder(s) failed to load</strong>
          {data.errors.map((e) => (
            <div key={e.path}>
              <code>{e.path}</code>: {e.message}
            </div>
          ))}
        </div>
      )}
      <div className="filters">
        <select value={filter.track} onChange={(e) => set({ track: e.target.value })} aria-label="Track">
          <option value="">All tracks</option>
          {TRACKS.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
        <select value={filter.tag} onChange={(e) => set({ tag: e.target.value })} aria-label="Tag">
          <option value="">All tags</option>
          {tags.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
        <select value={filter.difficulty} onChange={(e) => set({ difficulty: e.target.value })} aria-label="Difficulty">
          <option value="">Any difficulty</option>
          {[1, 2, 3, 4, 5].map((d) => (
            <option key={d} value={d}>
              Difficulty {d}
            </option>
          ))}
        </select>
        <select
          value={filter.disguise}
          onChange={(e) => set({ disguise: e.target.value as ExerciseFilter["disguise"] })}
          aria-label="Disguised"
        >
          <option value="all">Disguised or not</option>
          <option value="disguised">Disguised only</option>
          <option value="revealed">Technique shown</option>
        </select>
        <select
          value={filter.status}
          onChange={(e) => set({ status: e.target.value as ExerciseFilter["status"] })}
          aria-label="Status"
        >
          <option value="">Any status</option>
          <option value="new">New</option>
          <option value="attempted">Attempted</option>
          <option value="solved">Solved</option>
          <option value="due">Due for review</option>
        </select>
        <span className="count">
          {shown.length} of {exercises.length}
        </span>
      </div>
      <table className="exercise-table">
        <thead>
          <tr>
            <th>Exercise</th>
            <th>Track</th>
            <th>Kind</th>
            <th>Difficulty</th>
            <th>Technique</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((e) => (
            <tr key={e.id}>
              <td>
                <Link to={`/exercises/${e.id}`}>{e.title}</Link>
              </td>
              <td>{e.track}</td>
              <td>{e.kind}</td>
              <td className="difficulty" aria-label={`difficulty ${e.difficulty} of 5`}>
                {"●".repeat(e.difficulty)}
                <span className="dim">{"●".repeat(5 - e.difficulty)}</span>
              </td>
              <td>
                {e.disguised ? (
                  <span className="dim">disguised</span>
                ) : (
                  <>
                    {e.technique}
                    {e.tags.map((t) => (
                      <span key={t} className="tag">
                        {t}
                      </span>
                    ))}
                  </>
                )}
              </td>
              <td>
                <span className={`progress progress-${e.status}`}>{e.status}</span>
                {e.due && <span className="due-badge">due</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
