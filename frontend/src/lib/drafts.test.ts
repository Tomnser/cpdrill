import { describe, expect, it } from "vitest";
import { newerDraft, pruneLocalDrafts, readLocalDraft, removeLocalDraft, writeLocalDraft } from "./drafts";

const server = (code: string, savedAt: string | null) => ({ code, savedAt });
const at = (iso: string) => Date.parse(iso);

describe("newerDraft", () => {
  it("uses the server copy when there is no local one", () => {
    expect(newerDraft(server("s", null), null)).toEqual({ code: "s", source: "server" });
  });

  it("prefers a local copy over the starter", () => {
    expect(newerDraft(server("starter", null), { code: "l", savedAt: 1 })).toEqual({ code: "l", source: "local" });
  });

  it("restores the local copy when the final server save lost the race", () => {
    const local = { code: "typed just before reload", savedAt: at("2026-10-30T22:00:00.900Z") };
    expect(newerDraft(server("older", "2026-10-30T22:00:00.100+00:00"), local).source).toBe("local");
  });

  it("keeps the server copy when it is newer, e.g. edited in another browser", () => {
    const local = { code: "stale", savedAt: at("2026-10-30T22:00:00.000Z") };
    expect(newerDraft(server("fresh", "2026-10-30T22:05:00.000+00:00"), local)).toEqual({
      code: "fresh",
      source: "server",
    });
  });

  it("lets the server win ties and unreadable timestamps", () => {
    const local = { code: "l", savedAt: at("2026-10-30T22:00:00.000Z") };
    expect(newerDraft(server("s", "2026-10-30T22:00:00.000+00:00"), local).source).toBe("server");
    expect(newerDraft(server("s", "not a date"), local).source).toBe("server");
  });
});

function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  return {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
    key: (i: number) => [...data.keys()][i] ?? null,
    get length() {
      return data.size;
    },
    data,
  };
}

describe("local storage helpers", () => {
  it("round-trips and removes", () => {
    const storage = memoryStorage();
    writeLocalDraft(storage, 7, { code: "x", savedAt: 5 });
    expect(readLocalDraft(storage, 7)).toEqual({ code: "x", savedAt: 5 });
    removeLocalDraft(storage, 7);
    expect(readLocalDraft(storage, 7)).toBeNull();
  });

  it("ignores corrupt entries and missing or throwing storage", () => {
    expect(readLocalDraft(memoryStorage({ "cpdrill:draft:1": "{oops" }), 1)).toBeNull();
    expect(readLocalDraft(memoryStorage({ "cpdrill:draft:1": '{"code":1}' }), 1)).toBeNull();
    expect(readLocalDraft(null, 1)).toBeNull();
    const throwing = { ...memoryStorage(), setItem: () => { throw new Error("quota"); } };
    expect(() => writeLocalDraft(throwing, 1, { code: "x", savedAt: 1 })).not.toThrow();
  });

  it("prunes mirrors older than 30 days and leaves other keys alone", () => {
    const day = 24 * 60 * 60 * 1000;
    const now = 100 * day;
    const storage = memoryStorage({
      "cpdrill:draft:1": JSON.stringify({ code: "old", savedAt: now - 31 * day }),
      "cpdrill:draft:2": JSON.stringify({ code: "new", savedAt: now - day }),
      "cpdrill:draft:3": "corrupt",
      "other-app": "keep",
    });
    pruneLocalDrafts(storage, now);
    expect([...storage.data.keys()].sort()).toEqual(["cpdrill:draft:2", "other-app"]);
  });
});
