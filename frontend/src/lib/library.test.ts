import { describe, expect, it } from "vitest";
import type { LibraryEntryView } from "../api/client";
import { previousVersion, sectionAnchor, shownVersion } from "./library";

const version = (n: number) => ({
  version: n,
  code: `v${n}`,
  exercise_id: "x",
  exercise_title: "X",
  created_at: "2026-10-31T10:00:00.000+00:00",
});
const entry: LibraryEntryView = { section: "graphs", name: "DSU", versions: [version(1), version(2), version(3)] };

describe("library", () => {
  it("shows the current version unless another is chosen", () => {
    expect(shownVersion(entry, null).version).toBe(3);
    expect(shownVersion(entry, 1).version).toBe(1);
    expect(shownVersion(entry, 9).version).toBe(3);
  });

  it("finds the previous version", () => {
    expect(previousVersion(entry, 3)?.version).toBe(2);
    expect(previousVersion(entry, 1)).toBeUndefined();
  });

  it("builds anchors", () => {
    expect(sectionAnchor("Data structures")).toBe("section-data-structures");
  });
});
