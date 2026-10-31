import { Link } from "react-router-dom";
import type { DashboardView } from "../api/client";
import { useDashboard } from "../api/queries";
import { formatDay, formatDuration } from "../lib/time";

export function DashboardPage() {
  const { data, error, isPending } = useDashboard();
  if (isPending) return <p className="page-message">Loading…</p>;
  if (error) return <p className="page-message error">{error.message}</p>;
  const accuracy =
    data.reasoning_answered > 0 ? `${Math.round((100 * data.reasoning_correct) / data.reasoning_answered)}%` : "–";

  return (
    <div className="dashboard">
      <div className="stat-row">
        <Stat label="Due today" value={data.due.length} />
        <Stat label="Next 7 days" value={data.upcoming.reduce((sum, d) => sum + d.count, 0)} />
        <Stat label="Streak" value={`${data.streak_days} day${data.streak_days === 1 ? "" : "s"}`} />
        <Stat
          label="Reasoning answers right"
          value={accuracy}
          detail={`${data.reasoning_correct} of ${data.reasoning_answered}`}
        />
      </div>

      <div className="dashboard-grid">
        <section className="card">
          <h2>Due today</h2>
          {data.due.length === 0 ? (
            <p className="dim">Nothing to review. Practise something new, or start a drill.</p>
          ) : (
            <ul className="due-list">
              {data.due.map((d) => (
                <li key={d.exercise_id}>
                  <Link to={`/exercises/${d.exercise_id}`}>{d.title}</Link>
                  <span className="dim small">
                    {d.track}
                    {d.due < data.today ? ` · due since ${formatDay(d.due)}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          )}
          <h3>Upcoming</h3>
          <Upcoming upcoming={data.upcoming} />
        </section>

        <section className="card">
          <h2>Progress by track</h2>
          <ProgressTable rows={data.tracks} />
          <h3>By tag</h3>
          {data.tags.length === 0 ? <p className="dim">No tags yet.</p> : <ProgressTable rows={data.tags} />}
        </section>

        <section className="card">
          <h2>Median solve time</h2>
          {data.techniques.length === 0 ? (
            <p className="dim">Solve an exercise to see times per technique.</p>
          ) : (
            <table className="plain-table">
              <thead>
                <tr>
                  <th>Technique</th>
                  <th className="num">Solves</th>
                  <th className="num">Median</th>
                </tr>
              </thead>
              <tbody>
                {data.techniques.map((t) => (
                  <tr key={t.technique}>
                    <td>{t.technique}</td>
                    <td className="num">{t.solves}</td>
                    <td className="num">{formatDuration(t.median_ms)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p className="dim small">From "Start coding" to the accepted submit, over every solve.</p>
        </section>
      </div>
    </div>
  );
}

function Stat({ label, value, detail }: { label: string; value: string | number; detail?: string }) {
  return (
    <div className="stat">
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
      {detail && <div className="dim small">{detail}</div>}
    </div>
  );
}

function Upcoming({ upcoming }: { upcoming: DashboardView["upcoming"] }) {
  const max = Math.max(1, ...upcoming.map((d) => d.count));
  return (
    <div className="upcoming">
      {upcoming.map((d) => (
        <div key={d.date} className="upcoming-day" title={`${d.count} due ${formatDay(d.date)}`}>
          <div className="upcoming-bar-area">
            <div className="upcoming-bar" style={{ height: `${(100 * d.count) / max}%` }} />
          </div>
          <div className="upcoming-count">{d.count}</div>
          <div className="dim small">{formatDay(d.date, true)}</div>
        </div>
      ))}
    </div>
  );
}

function ProgressTable({ rows }: { rows: DashboardView["tracks"] }) {
  return (
    <table className="plain-table">
      <tbody>
        {rows.map((r) => (
          <tr key={r.name}>
            <td>{r.name}</td>
            <td className="progress-cell">
              <div className="meter" aria-label={`${r.solved} solved, ${r.attempted} attempted of ${r.total}`}>
                <div className="meter-attempted" style={{ width: `${r.total ? (100 * r.attempted) / r.total : 0}%` }} />
                <div className="meter-solved" style={{ width: `${r.total ? (100 * r.solved) / r.total : 0}%` }} />
              </div>
            </td>
            <td className="num small">
              {r.solved}/{r.total}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
