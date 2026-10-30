/**
 * Local mirror of editor drafts. Every change is written to localStorage immediately, so a
 * reload that races the final server save cannot lose text: on load, the newer copy wins.
 */

const PREFIX = "cpdrill:draft:";
const MAX_AGE_MS = 30 * 24 * 60 * 60 * 1000;

export interface LocalDraft {
  code: string;
  /** Milliseconds since the epoch. */
  savedAt: number;
}

export interface ServerDraft {
  code: string;
  /** ISO 8601 from the server; null when `code` is the starter, not a saved draft. */
  savedAt: string | null;
}

export interface ChosenDraft {
  code: string;
  source: "server" | "local";
}

/** The newer of the two copies; the server's copy wins ties and unparseable timestamps. */
export function newerDraft(server: ServerDraft, local: LocalDraft | null): ChosenDraft {
  if (local === null) return { code: server.code, source: "server" };
  const serverTime = server.savedAt === null ? Number.NEGATIVE_INFINITY : Date.parse(server.savedAt);
  if (Number.isNaN(serverTime) || local.savedAt <= serverTime) return { code: server.code, source: "server" };
  return { code: local.code, source: "local" };
}

/** Storage may be missing or throw (private mode, quota): drafts then live on the server only. */
type MaybeStorage = Pick<Storage, "getItem" | "setItem" | "removeItem" | "key" | "length"> | null;

export function browserStorage(): MaybeStorage {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function readLocalDraft(storage: MaybeStorage, attemptId: number): LocalDraft | null {
  try {
    const raw = storage?.getItem(PREFIX + attemptId);
    if (!raw) return null;
    const value: unknown = JSON.parse(raw);
    if (
      typeof value === "object" &&
      value !== null &&
      typeof (value as LocalDraft).code === "string" &&
      typeof (value as LocalDraft).savedAt === "number"
    ) {
      return value as LocalDraft;
    }
  } catch {
    // Corrupt or inaccessible entry: fall back to the server copy.
  }
  return null;
}

export function writeLocalDraft(storage: MaybeStorage, attemptId: number, draft: LocalDraft): void {
  try {
    storage?.setItem(PREFIX + attemptId, JSON.stringify(draft));
  } catch {
    // Quota or access error: the server copy still exists.
  }
}

export function removeLocalDraft(storage: MaybeStorage, attemptId: number): void {
  try {
    storage?.removeItem(PREFIX + attemptId);
  } catch {
    // Nothing to clean up.
  }
}

/** Drop mirrors older than 30 days; old attempts keep their server drafts. */
export function pruneLocalDrafts(storage: MaybeStorage, now: number): void {
  if (storage === null) return;
  try {
    const stale: number[] = [];
    for (let i = 0; i < storage.length; i++) {
      const key = storage.key(i);
      if (!key?.startsWith(PREFIX)) continue;
      const attemptId = Number(key.slice(PREFIX.length));
      const draft = readLocalDraft(storage, attemptId);
      if (draft === null || now - draft.savedAt > MAX_AGE_MS) stale.push(attemptId);
    }
    stale.forEach((attemptId) => removeLocalDraft(storage, attemptId));
  } catch {
    // Pruning is best effort.
  }
}
