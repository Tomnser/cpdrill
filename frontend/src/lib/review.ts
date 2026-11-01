import type { ReviewIssueView, ReviewView } from "../api/client";

const SEVERITY_RANK: Record<ReviewIssueView["severity"], number> = { high: 0, medium: 1, low: 2 };

/** Most severe first, then in code order. */
export function sortedIssues(issues: ReviewIssueView[]): ReviewIssueView[] {
  return [...issues].sort(
    (a, b) => SEVERITY_RANK[a.severity] - SEVERITY_RANK[b.severity] || a.start_line - b.start_line,
  );
}

export function regionLabel(issue: Pick<ReviewIssueView, "start_line" | "end_line">): string {
  return issue.start_line === issue.end_line
    ? `line ${issue.start_line}`
    : `lines ${issue.start_line}–${issue.end_line}`;
}

/** The issue's lines of the reviewed code (the server clamps regions to it). */
export function regionCode(code: string, issue: Pick<ReviewIssueView, "start_line" | "end_line">): string {
  return code.split("\n").slice(issue.start_line - 1, issue.end_line).join("\n");
}

const JUDGED: Record<ReviewView["submission_kind"], string> = {
  run: "Run",
  submit: "Submit",
  debug: "sanitizer run",
};

/** "Socratic review of your Run (WA)". */
export function reviewTitle(review: Pick<ReviewView, "mode" | "submission_kind" | "verdict">): string {
  const mode = review.mode === "socratic" ? "Socratic review" : "Full review";
  return `${mode} of your ${JUDGED[review.submission_kind]} (${review.verdict})`;
}
