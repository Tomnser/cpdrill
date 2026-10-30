import type { ExerciseDetail } from "../api/client";
import { CopyButton } from "./CopyButton";
import { Markdown } from "./Markdown";

export function Statement({ exercise }: { exercise: ExerciseDetail }) {
  return (
    <article className="statement">
      <h1>{exercise.title}</h1>
      <div className="chips">
        <span className="chip">{exercise.track}</span>
        <span className="chip">difficulty {exercise.difficulty}/5</span>
        <span className="chip">{exercise.time_ms} ms</span>
        <span className="chip" title="Advisory: macOS cannot enforce memory limits">
          {exercise.memory_mb} MB
        </span>
        {exercise.technique ? (
          <span className="chip">{exercise.technique}</span>
        ) : (
          <span className="chip dim">technique hidden</span>
        )}
        {exercise.tags.map((t) => (
          <span key={t} className="tag">
            {t}
          </span>
        ))}
      </div>
      {exercise.signature && (
        <div className="signature">
          <div className="label">Implement in {exercise.user_file}</div>
          <pre>
            <code>{exercise.signature}</code>
          </pre>
        </div>
      )}
      <Markdown source={exercise.statement} />
      <h2>Samples</h2>
      {exercise.samples.map((sample, i) => (
        <div key={sample.name} className="sample">
          <div className="sample-io">
            <div className="label">
              Input {i + 1} <CopyButton text={sample.input} />
            </div>
            <pre>{sample.input}</pre>
          </div>
          <div className="sample-io">
            <div className="label">
              Output {i + 1} <CopyButton text={sample.output} />
            </div>
            <pre>{sample.output}</pre>
          </div>
        </div>
      ))}
      <p className="dim small">
        {exercise.hidden_count} hidden tests · checker: {exercise.checker} · target {exercise.target_minutes} min
      </p>
    </article>
  );
}
