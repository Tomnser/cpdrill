import { useEffect, useRef } from "react";
import { saveDraft } from "../api/queries";

const DELAY_MS = 800;

/**
 * Save `code` to the attempt's draft shortly after each change, and immediately when the page
 * is hidden or the editor unmounts, so nothing typed is lost.
 */
export function useDraftAutosave(attemptId: number, code: string, enabled: boolean) {
  const pending = useRef<string | null>(null);
  const saved = useRef(code);

  useEffect(() => {
    if (!enabled || code === saved.current) return;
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
