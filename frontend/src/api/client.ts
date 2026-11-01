import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

type Schemas = components["schemas"];
export type ToolchainView = Schemas["ToolchainView"];
export type ExerciseList = Schemas["ExerciseList"];
export type ExerciseSummary = Schemas["ExerciseSummary"];
export type ExerciseDetail = Schemas["ExerciseDetail"];
export type JudgeResult = Schemas["JudgeResult"];
export type TestResult = Schemas["TestResult"];
export type Diagnostic = Schemas["Diagnostic"];
export type Verdict = Schemas["Verdict"];
export type AttemptView = Schemas["AttemptView"];
export type QuestionView = Schemas["QuestionView"];
export type DebriefView = Schemas["DebriefView"];
export type DrillRequest = Schemas["DrillRequest"];
export type DrillView = Schemas["DrillView"];
export type DrillItemView = Schemas["DrillItemView"];
export type DashboardView = Schemas["DashboardView"];
export type Track = Schemas["Track"];
export type CustomTestView = Schemas["CustomTestView"];
export type StressJobView = Schemas["StressJobView"];
export type StressStatus = Schemas["StressJobView"]["status"];
export type LibraryView = Schemas["LibraryView"];
export type LibraryEntryView = Schemas["LibraryEntryView"];
export type LibraryVersionView = Schemas["LibraryVersionView"];
export type LibrarySaved = Schemas["LibrarySaved"];
export type ReviewStatusView = Schemas["ReviewStatusView"];
export type ReviewView = Schemas["ReviewView"];
export type ReviewIssueView = Schemas["ReviewIssueView"];

export const api = createClient<paths>({ baseUrl: "" });

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

interface FetchOutcome<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

/** Return the response body, or throw an ApiError carrying the server's `detail`. */
export async function unwrap<T>(request: Promise<FetchOutcome<T>>): Promise<T> {
  const { data, error, response } = await request;
  if (data !== undefined) return data;
  const detail = (error as { detail?: unknown } | undefined)?.detail;
  const message = typeof detail === "string" ? detail : `${response.status} ${response.statusText}`;
  throw new ApiError(response.status, message);
}
