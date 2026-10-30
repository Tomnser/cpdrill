import { useEffect, useRef } from "react";
import { saveDraft } from "../api/queries";
import { browserStorage, writeLocalDraft } from "../lib/drafts";

const DELAY_MS = 800;

/**
 * Keep the attempt's draft safe:
 * - every change is mirrored to localStorage at once (survives a reload that races the server);
 * - the server copy is saved shortly after typing pauses;
 * - a pending save is flushed with `keepalive` when the page is hidden or the editor unmounts.
 *
 * `serverCode` is what the server already holds, so loading it does not trigger a save, while
 * a newer local copy restored on load does.
 */
export function useDraftAutosave(attemptId: number, code: string, serverCode: string, enabled: boolean) {
  const pending = useRef<string | null>(null);
  const saved = useRef(serverCode);
  const mirrored = useRef(code);

  useEffect(() => {
    if (!enabled) return;
    if (code !== mirrored.current) {
      mirrored.current = code;
      writeLocalDraft(browserStorage(), attemptId, { code, savedAt: Date.now() });
    }
    if (code === saved.current) return;
    pending.current = code;
    const timer = window.setTimeout(() => {
      pending.current = null;
      saved.current = code;
      void saveDraft(attemptId, code);
    }, DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [attemptId, code, enabled]);

  useEffect(() => {
    const flush = () => {
      if (pending.current === null) return;
      saved.current = pending.current;
      void saveDraft(attemptId, pending.current, true);
      pending.current = null;
    };
    window.addEventListener("pagehide", flush);
    return () => {
      window.removeEventListener("pagehide", flush);
      flush();
    };
  }, [attemptId]);
}
