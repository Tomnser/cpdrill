import { describe, expect, it } from "vitest";
import type { ExerciseSummary } from "../api/client";
import { allTags, applyFilter, NO_FILTER } from "./filters";

const exercise = (id: string, over: Partial<ExerciseSummary> = {}): ExerciseSummary => ({
  id,
  title: id,
  track: "algorithms",
  kind: "stdio",
  difficulty: 2,
  disguised: false,
  tags: [],
  technique: "X",
  status: "new",
  due: false,
  ...over,
});

const list = [
  exercise("dsu", { tags: ["dsu", "graphs"], status: "solved", due: true }),
  exercise("ms", { track: "stl", difficulty: 1, tags: ["multiset"], status: "attempted" }),
  exercise("secret", { disguised: true, technique: null }),
];

describe("applyFilter", () => {
  it("returns everything without a filter", () => {
    expect(applyFilter(list, NO_FILTER)).toHaveLength(3);
  });

  it("combines criteria", () => {
    const ids = (f: Partial<typeof NO_FILTER>) => applyFilter(list, { ...NO_FILTER, ...f }).map((e) => e.id);
    expect(ids({ track: "stl" })).toEqual(["ms"]);
    expect(ids({ tag: "graphs" })).toEqual(["dsu"]);
    expect(ids({ difficulty: "2" })).toEqual(["dsu", "secret"]);
    expect(ids({ disguise: "disguised" })).toEqual(["secret"]);
    expect(ids({ disguise: "revealed", difficulty: "2" })).toEqual(["dsu"]);
    expect(ids({ status: "new" })).toEqual(["secret"]);
    expect(ids({ status: "attempted" })).toEqual(["ms"]);
    expect(ids({ status: "solved" })).toEqual(["dsu"]);
    expect(ids({ status: "due" })).toEqual(["dsu"]);
  });
});

describe("allTags", () => {
  it("is sorted and unique", () => {
    expect(allTags([...list, exercise("again", { tags: ["dsu"] })])).toEqual(["dsu", "graphs", "multiset"]);
  });
});
