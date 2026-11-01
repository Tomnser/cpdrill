import { useState } from "react";
import type { AttemptView, ReviewView } from "../api/client";
import { useRequestReview, useReviews } from "../api/queries";
import { regionCode, regionLabel, reviewTitle, sortedIssues } from "../lib/review";
import { CodeBlock } from "./CodeBlock";

interface Props {
  attempt: AttemptView;
  model: string | null;
  language: string;
  /** The editor's current code: a region can be jumped to while the reviewed code is unchanged. */
  getCode: () => string;
  onJump: (line: number, column: number) => void;
}

/** AI review of the latest judged code; only shown while the server has an API key. */
export function ReviewPanel({ attempt, model, language, getCode, onJump }: Props) {
  const reviews = useReviews(attempt.id, true);
  const request = useRequestReview(attempt.id);
  const [notice, setNotice] = useState<string | null>(null);
  const ended = attempt.ended_at !== null;

  const ask = () => {
    const known = new Set((reviews.data ?? []).map((r) => r.id));
    setNotice(null);
    request.mutate(undefined, {
      onSuccess: (review) => {
        if (known.has(review.id)) {
          setNotice("This code was already reviewed. Run or submit again for a new review.");
        }
      },
    });
  };

  return (
    <div className="review">
      <div className="review-controls">
        <button type="button" onClick={ask} disabled={request.isPending || attempt.status === "locked"}>
          {ended ? "Full review" : "Ask for hints on my code"}
        </button>
        {request.isPending && <span className="dim small">Reviewing… this can take a minute.</span>}
        <span className="dim small">
          {ended
            ? `Reviews ${attempt.status === "solved" ? "your accepted code" : "your last judged code"} with fixes, compared with the reference.`
            : "Socratic: one or two questions about the main problem in your last Run or Submit; no code, no solution. Counts as a hint for review scheduling."}
          {model && ` Model: ${model}.`}
        </span>
      </div>
      {request.error && <p className="error">{request.error.message}</p>}
      {notice && <p className="dim">{notice}</p>}
      {reviews.error && <p className="error">{reviews.error.message}</p>}
      {reviews.data?.length === 0 && (
        <p className="dim">
          {ended
            ? "No reviews of this attempt yet."
            : "No reviews yet. Run your code first; the review looks at the code you last judged."}
        </p>
      )}
      {reviews.data?.map((review) => (
        <ReviewCard key={review.id} review={review} language={language} getCode={getCode} onJump={onJump} />
      ))}
    </div>
  );
}

interface CardProps {
  review: ReviewView;
  language: string;
  getCode: () => string;
  onJump: (line: number, column: number) => void;
}

function ReviewCard({ review, language, getCode, onJump }: CardProps) {
  const lists: [string, string[]][] = [
    ["Edge cases", review.edge_cases],
    ["Idioms", review.idioms],
    ["Speed tips", review.speed_tips],
  ];
  const jump = (line: number) => {
    if (getCode() === review.code) onJump(line, 1);
  };
  return (
    <article className={`review-card review-${review.mode}`}>
      <header className="review-head">
        <span className={`mode-badge review-mode-${review.mode}`}>{reviewTitle(review)}</span>
        <span className="dim small">
          {new Date(review.created_at).toLocaleString()} · {review.model}
        </span>
      </header>
      <p>{review.summary}</p>
      {review.issues.length > 0 && (
        <>
          <div className="label">Issues</div>
          <ol className="review-issues">
            {sortedIssues(review.issues).map((issue, i) => (
              <li key={i} className="review-issue">
                <div className="review-issue-head">
                  <span className={`severity severity-${issue.severity}`}>{issue.severity}</span>
                  <button
                    type="button"
                    className="link-button"
                    onClick={() => jump(issue.start_line)}
                    title="Jump to it in the editor (while your code is unchanged since the review)"
                  >
                    {regionLabel(issue)}
                  </button>
                </div>
                <CodeBlock code={regionCode(review.code, issue)} language={language} />
                <p className="review-text">{issue.question ?? issue.explanation}</p>
                {issue.fix && (
                  <>
                    <div className="label">Suggested fix</div>
                    <CodeBlock code={issue.fix} language={language} />
                  </>
                )}
              </li>
            ))}
          </ol>
        </>
      )}
      {review.complexity !== null && (
        <>
          <div className="label">Complexity</div>
          <p className="review-text">{review.complexity}</p>
        </>
      )}
      {lists
        .filter(([, items]) => items.length > 0)
        .map(([title, items]) => (
          <section key={title}>
            <div className="label">{title}</div>
            <ul className="review-list">
              {items.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          </section>
        ))}
    </article>
  );
}
