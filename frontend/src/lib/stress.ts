import type { StressJobView, StressStatus } from "../api/client";

/** Still building or testing: the job is polled and can be cancelled. */
export function isRunning(status: StressStatus): boolean {
  return status === "building" || status === "running";
}

/** Share of iterations done, 0–100. */
export function stressPercent(job: Pick<StressJobView, "done" | "total">): number {
  return job.total > 0 ? Math.min(100, Math.round((100 * job.done) / job.total)) : 0;
}

type JobSummary = Pick<StressJobView, "status" | "done" | "total" | "mismatch">;

/** One line describing where a job stands. */
export function stressSummary(job: JobSummary): string {
  const progress = `${job.done} / ${job.total}`;
  switch (job.status) {
    case "building":
      return "Compiling your code and the brute force…";
    case "running":
      return `Testing… ${progress}`;
    case "passed":
      return `No difference in ${job.total} iterations.`;
    case "failed":
      return job.mismatch
        ? `${job.mismatch.verdict} on seed ${job.mismatch.seed} (iteration ${job.done} of ${job.total}).`
        : `Failed after ${progress}.`;
    case "cancelled":
      return `Cancelled after ${progress}.`;
    case "ce":
      return "Your code does not compile.";
    case "error":
      return "The generator or the brute force failed; this is not your code's fault.";
  }
}
