import { useState } from "react";
import type { CustomTestView } from "../api/client";
import { useCustomTestActions, useCustomTests } from "../api/queries";
import { formatBytes } from "../lib/format";
import { CopyButton } from "./CopyButton";

/** Your own tests for this exercise: Run judges them after the samples. */
export function CustomTestsPanel({ exerciseId }: { exerciseId: string }) {
  const tests = useCustomTests(exerciseId);
  const actions = useCustomTestActions(exerciseId);
  const [input, setInput] = useState("");
  const [expected, setExpected] = useState("");

  const add = () =>
    actions.add.mutate(
      { input, expected },
      {
        onSuccess: () => {
          setInput("");
          setExpected("");
        },
      },
    );

  return (
    <div className="custom-tests">
      <h3>Custom tests</h3>
      <p className="dim small">Run judges these after the samples and shows their full data. Submit does not use them.</p>
      {tests.error && <p className="error">{tests.error.message}</p>}
      {tests.data && tests.data.length === 0 && <p className="dim">None yet.</p>}
      <ul className="test-list">
        {tests.data?.map((test) => (
          <CustomTestRow
            key={test.id}
            test={test}
            onDelete={() => actions.remove.mutate(test.id)}
            busy={actions.remove.isPending}
          />
        ))}
      </ul>
      {actions.remove.error && <p className="error">{actions.remove.error.message}</p>}
      <details className="add-test">
        <summary>Add a test by hand</summary>
        <div className="add-test-fields">
          <label>
            <span className="label">Input</span>
            <textarea aria-label="Input" value={input} onChange={(e) => setInput(e.target.value)} rows={5} spellCheck={false} />
          </label>
          <label>
            <span className="label">Expected output</span>
            <textarea aria-label="Expected output" value={expected} onChange={(e) => setExpected(e.target.value)} rows={5} spellCheck={false} />
          </label>
        </div>
        <button type="button" onClick={add} disabled={actions.add.isPending || input.trim() === ""}>
          Add test
        </button>
        {actions.add.error && <p className="error">{actions.add.error.message}</p>}
      </details>
    </div>
  );
}

function CustomTestRow({ test, onDelete, busy }: { test: CustomTestView; onDelete: () => void; busy: boolean }) {
  const [open, setOpen] = useState(false);
  const origin = test.source === "stress" ? `stress seed ${test.seed}` : "by hand";
  return (
    <li className={`test-row ${open ? "open" : ""}`}>
      <div className="custom-test-head">
        <button type="button" className="test-head" onClick={() => setOpen(!open)}>
          <span className="test-label">Custom #{test.id}</span>
          <span className="test-message">
            {origin} · {formatBytes(test.input_bytes)}
          </span>
        </button>
        <button
          type="button"
          className="link-button"
          onClick={() => window.confirm(`Delete custom test #${test.id}?`) && onDelete()}
          disabled={busy}
        >
          Delete
        </button>
      </div>
      {open && (
        <div className="test-body">
          <div className="label">
            Input <CopyButton text={test.input} />
          </div>
          <pre className="io">{test.input}</pre>
          <div className="label">Expected output</div>
          <pre className="io">{test.expected}</pre>
        </div>
      )}
    </li>
  );
}
