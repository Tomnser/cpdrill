import { useState } from "react";
import type { AttemptView, QuestionView } from "../api/client";

interface Props {
  attempt: AttemptView;
  onAnswer: (question: number, answer: { choice?: number; text?: string }) => void;
  busy: boolean;
}

/** The reasoning questions. A committed answer is final; choice questions then reveal the key. */
export function ReasoningPanel({ attempt, onAnswer, busy }: Props) {
  const open = attempt.ended_at === null;
  return (
    <ol className="questions">
      {attempt.questions.map((q) => (
        <li key={q.index} className="question">
          <div className="question-prompt">{q.prompt}</div>
          {q.kind === "choice" ? (
            <ChoiceQuestion question={q} canAnswer={open && !busy} onCommit={(choice) => onAnswer(q.index, { choice })} />
          ) : (
            <FreeTextQuestion question={q} canAnswer={open && !busy} onCommit={(text) => onAnswer(q.index, { text })} />
          )}
        </li>
      ))}
    </ol>
  );
}

function ChoiceQuestion({
  question,
  canAnswer,
  onCommit,
}: {
  question: QuestionView;
  canAnswer: boolean;
  onCommit: (choice: number) => void;
}) {
  const [picked, setPicked] = useState<number | null>(null);
  if (question.answered) {
    return (
      <>
        <ul className="choices answered">
          {question.choices.map((choice, i) => (
            <li
              key={i}
              className={i === question.correct_choice ? "right" : i === question.chosen ? "wrong" : ""}
            >
              {i === question.chosen ? "● " : "○ "}
              {choice}
              {i === question.correct_choice && " ✓"}
            </li>
          ))}
        </ul>
        <p className={question.correct ? "verdict-text ok" : "verdict-text bad"}>
          {question.correct ? "Correct." : "Not quite."} {question.explain}
        </p>
      </>
    );
  }
  return (
    <>
      <ul className="choices">
        {question.choices.map((choice, i) => (
          <li key={i}>
            <label>
              <input
                type="radio"
                name={`q${question.index}`}
                checked={picked === i}
                onChange={() => setPicked(i)}
                disabled={!canAnswer}
              />{" "}
              {choice}
            </label>
          </li>
        ))}
      </ul>
      <button type="button" disabled={!canAnswer || picked === null} onClick={() => picked !== null && onCommit(picked)}>
        Commit answer
      </button>
    </>
  );
}

function FreeTextQuestion({
  question,
  canAnswer,
  onCommit,
}: {
  question: QuestionView;
  canAnswer: boolean;
  onCommit: (text: string) => void;
}) {
  const [text, setText] = useState("");
  if (question.answered) return <blockquote className="free-text">{question.text}</blockquote>;
  return (
    <>
      <textarea
        rows={3}
        value={text}
        onChange={(e) => setText(e.target.value)}
        disabled={!canAnswer}
        placeholder="One or two sentences"
      />
      <button type="button" disabled={!canAnswer || !text.trim()} onClick={() => onCommit(text)}>
        Save answer
      </button>
    </>
  );
}
