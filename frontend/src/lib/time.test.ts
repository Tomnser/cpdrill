import { describe, expect, it } from "vitest";
import { attemptElapsedMs, formatDuration, remainingMs } from "./time";

describe("formatDuration", () => {
  it("formats minutes and hours", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(59_999)).toBe("0:59");
    expect(formatDuration(5 * 60_000 + 7_000)).toBe("5:07");
    expect(formatDuration(3_600_000 + 2 * 60_000 + 3_000)).toBe("1:02:03");
    expect(formatDuration(-5_000)).toBe("0:00");
  });
});

describe("attemptElapsedMs", () => {
  const unlocked = "2026-03-02T11:00:00.000+00:00";
  const now = Date.parse("2026-03-02T11:04:30.000+00:00");

  it("is null before unlock", () => {
    expect(attemptElapsedMs({ unlocked_at: null, ended_at: null, elapsed_ms: null }, now)).toBeNull();
  });

  it("runs until the attempt ends", () => {
    expect(attemptElapsedMs({ unlocked_at: unlocked, ended_at: null, elapsed_ms: null }, now)).toBe(270_000);
  });

  it("freezes at the stored elapsed time", () => {
    const ended = { unlocked_at: unlocked, ended_at: "2026-03-02T11:02:00.000+00:00", elapsed_ms: 120_000 };
    expect(attemptElapsedMs(ended, now)).toBe(120_000);
    expect(attemptElapsedMs({ ...ended, elapsed_ms: null }, now)).toBe(120_000);
  });
});

describe("remainingMs", () => {
  it("counts down to the deadline", () => {
    const deadline = "2026-03-02T11:10:00.000+00:00";
    expect(remainingMs(deadline, Date.parse("2026-03-02T11:09:00.000+00:00"))).toBe(60_000);
    expect(remainingMs(deadline, Date.parse("2026-03-02T11:10:05.000+00:00"))).toBe(-5_000);
  });
});
