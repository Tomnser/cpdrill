import { type QueryClient, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type AttemptView,
  type CustomTestView,
  type DrillRequest,
  type DrillView,
  type JudgeResult,
  type LibrarySaved,
  type ReviewView,
  type StressJobView,
  type TestResult,
  unwrap,
} from "./client";
import { isRunning } from "../lib/stress";

export function useToolchain() {
  return useQuery({
    queryKey: ["toolchain"],
    queryFn: () => unwrap(api.GET("/api/toolchain")),
    staleTime: Infinity,
  });
}

export function useExercises() {
  return useQuery({
    queryKey: ["exercises"],
    queryFn: () => unwrap(api.GET("/api/exercises")),
  });
}

export function useExercise(exerciseId: string) {
  return useQuery({
    queryKey: ["exercise", exerciseId],
    queryFn: () =>
      unwrap(api.GET("/api/exercises/{exercise_id}", { params: { path: { exercise_id: exerciseId } } })),
  });
}

const attemptKey = (exerciseId: string) => ["attempt", exerciseId];

/** Ending an attempt changes progress, due dates, the dashboard and the drill around it. */
function invalidateProgress(client: QueryClient, exerciseId: string) {
  void client.invalidateQueries({ queryKey: ["exercise", exerciseId] });
  void client.invalidateQueries({ queryKey: ["exercises"] });
  void client.invalidateQueries({ queryKey: ["dashboard"] });
  void client.invalidateQueries({ queryKey: ["drill"] });
}

export function useAttempt(exerciseId: string) {
  return useQuery({
    queryKey: attemptKey(exerciseId),
    queryFn: () =>
      unwrap(
        api.GET("/api/exercises/{exercise_id}/attempt", { params: { path: { exercise_id: exerciseId } } }),
      ),
  });
}

/**
 * Mutations returning the new attempt state. Finishing an attempt can reveal a disguised
 * technique, so exercise data is refetched too.
 */
function useAttemptMutation<Vars>(exerciseId: string, call: (vars: Vars) => Promise<AttemptView>) {
  const client = useQueryClient();
  return useMutation<AttemptView, Error, Vars>({
    mutationFn: call,
    onSuccess: (attempt) => {
      client.setQueryData(attemptKey(exerciseId), attempt);
      if (attempt.ended_at !== null) invalidateProgress(client, exerciseId);
    },
  });
}

const attemptPath = (attemptId: number) => ({ params: { path: { attempt_id: attemptId } } });

export function useAttemptActions(exerciseId: string) {
  return {
    start: useAttemptMutation<void>(exerciseId, () =>
      unwrap(
        api.POST("/api/exercises/{exercise_id}/attempts", { params: { path: { exercise_id: exerciseId } } }),
      ),
    ),
    answer: useAttemptMutation<{ attemptId: number; question: number; choice?: number; text?: string }>(
      exerciseId,
      ({ attemptId, question, choice, text }) =>
        unwrap(
          api.POST("/api/attempts/{attempt_id}/answers/{question}", {
            params: { path: { attempt_id: attemptId, question } },
            body: { choice, text },
          }),
        ),
    ),
    unlock: useAttemptMutation<number>(exerciseId, (attemptId) =>
      unwrap(api.POST("/api/attempts/{attempt_id}/unlock", attemptPath(attemptId))),
    ),
    hint: useAttemptMutation<number>(exerciseId, (attemptId) =>
      unwrap(api.POST("/api/attempts/{attempt_id}/hints", attemptPath(attemptId))),
    ),
    giveUp: useAttemptMutation<number>(exerciseId, (attemptId) =>
      unwrap(api.POST("/api/attempts/{attempt_id}/give-up", attemptPath(attemptId))),
    ),
  };
}

export function useDebrief(attemptId: number, enabled: boolean) {
  return useQuery({
    queryKey: ["debrief", attemptId],
    queryFn: () => unwrap(api.GET("/api/attempts/{attempt_id}/debrief", attemptPath(attemptId))),
    enabled,
  });
}

/** Autosave; `keepalive` lets the request finish while the page is being closed. */
export function saveDraft(attemptId: number, code: string, keepalive = false): Promise<void> {
  return fetch(`/api/attempts/${attemptId}/draft`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
    keepalive,
  }).then(() => undefined);
}

export type JudgeAction = "run" | "submit";

export function useJudge(exerciseId: string, attemptId: number) {
  const client = useQueryClient();
  return useMutation<JudgeResult, Error, { action: JudgeAction; code: string }>({
    mutationFn: ({ action, code }) => {
      const path = action === "run" ? "/api/attempts/{attempt_id}/run" : "/api/attempts/{attempt_id}/submit";
      return unwrap(api.POST(path, { ...attemptPath(attemptId), body: { code } }));
    },
    onSuccess: (_, { action }) => {
      // A submit is logged on the attempt and an accepted one ends it.
      if (action === "submit") {
        void client.invalidateQueries({ queryKey: attemptKey(exerciseId) });
        invalidateProgress(client, exerciseId);
      }
    },
  });
}

export interface DebugTarget {
  group: TestResult["group"];
  name: string;
}

export function useDebugRun(attemptId: number) {
  return useMutation<JudgeResult, Error, { code: string; target: DebugTarget }>({
    mutationFn: ({ code, target }) =>
      unwrap(api.POST("/api/attempts/{attempt_id}/debug", { ...attemptPath(attemptId), body: { code, ...target } })),
  });
}

export function useDashboard() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: () => unwrap(api.GET("/api/dashboard")),
  });
}

export function useActiveDrill() {
  return useQuery({
    queryKey: ["drill", "active"],
    queryFn: () => unwrap(api.GET("/api/drills/active")),
  });
}

export function useDrill(drillId: number) {
  return useQuery({
    queryKey: ["drill", drillId],
    queryFn: () => unwrap(api.GET("/api/drills/{drill_id}", { params: { path: { drill_id: drillId } } })),
  });
}

/** Drill changes start, end or time out attempts, so every attempt view is refetched. */
function useDrillMutation<Vars>(call: (vars: Vars) => Promise<DrillView>) {
  const client = useQueryClient();
  return useMutation<DrillView, Error, Vars>({
    mutationFn: call,
    onSuccess: (drill) => {
      client.setQueryData(["drill", drill.id], drill);
      void client.invalidateQueries({ queryKey: ["drill", "active"] });
      void client.invalidateQueries({ queryKey: ["attempt"] });
      void client.invalidateQueries({ queryKey: ["exercises"] });
      void client.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export type DrillAction = "next" | "skip" | "end";

const DRILL_PATHS = {
  next: "/api/drills/{drill_id}/next",
  skip: "/api/drills/{drill_id}/skip",
  end: "/api/drills/{drill_id}/end",
} as const;

export function useDrillActions() {
  return {
    start: useDrillMutation<DrillRequest>((body) => unwrap(api.POST("/api/drills", { body }))),
    step: useDrillMutation<{ drillId: number; action: DrillAction }>(({ drillId, action }) =>
      unwrap(api.POST(DRILL_PATHS[action], { params: { path: { drill_id: drillId } } })),
    ),
  };
}

export function useLibrary() {
  return useQuery({
    queryKey: ["library"],
    queryFn: () => unwrap(api.GET("/api/library")),
  });
}

export function useSaveToLibrary(attemptId: number) {
  const client = useQueryClient();
  return useMutation<LibrarySaved, Error, void>({
    mutationFn: () => unwrap(api.POST("/api/attempts/{attempt_id}/library", attemptPath(attemptId))),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["library"] }),
  });
}

const customTestsKey = (exerciseId: string) => ["custom-tests", exerciseId];

export function useCustomTests(exerciseId: string) {
  return useQuery({
    queryKey: customTestsKey(exerciseId),
    queryFn: () =>
      unwrap(
        api.GET("/api/exercises/{exercise_id}/custom-tests", { params: { path: { exercise_id: exerciseId } } }),
      ),
  });
}

export function useCustomTestActions(exerciseId: string) {
  const client = useQueryClient();
  const refresh = () => void client.invalidateQueries({ queryKey: customTestsKey(exerciseId) });
  return {
    add: useMutation<CustomTestView, Error, { input: string; expected: string }>({
      mutationFn: (body) =>
        unwrap(
          api.POST("/api/exercises/{exercise_id}/custom-tests", {
            params: { path: { exercise_id: exerciseId } },
            body,
          }),
        ),
      onSuccess: refresh,
    }),
    remove: useMutation<void, Error, number>({
      mutationFn: async (testId) => {
        const { response } = await api.DELETE("/api/custom-tests/{test_id}", {
          params: { path: { test_id: testId } },
        });
        if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
      },
      onSuccess: refresh,
    }),
  };
}

const STRESS_POLL_MS = 300;
const stressKey = (jobId: number) => ["stress", jobId];

/** A stress job, polled while it builds or runs. */
export function useStressJob(jobId: number | null) {
  return useQuery({
    queryKey: stressKey(jobId ?? 0),
    queryFn: () => unwrap(api.GET("/api/stress/{job_id}", { params: { path: { job_id: jobId ?? 0 } } })),
    enabled: jobId !== null,
    refetchInterval: (query) => (query.state.data && isRunning(query.state.data.status) ? STRESS_POLL_MS : false),
  });
}

export function useStressActions(exerciseId: string, attemptId: number) {
  const client = useQueryClient();
  const store = (job: StressJobView) => client.setQueryData(stressKey(job.id), job);
  const jobPath = (jobId: number) => ({ params: { path: { job_id: jobId } } });
  return {
    start: useMutation<StressJobView, Error, string>({
      mutationFn: (code) =>
        unwrap(api.POST("/api/attempts/{attempt_id}/stress", { ...attemptPath(attemptId), body: { code } })),
      onSuccess: store,
    }),
    cancel: useMutation<StressJobView, Error, number>({
      mutationFn: (jobId) => unwrap(api.POST("/api/stress/{job_id}/cancel", jobPath(jobId))),
      onSuccess: store,
    }),
    save: useMutation<CustomTestView, Error, number>({
      mutationFn: (jobId) => unwrap(api.POST("/api/stress/{job_id}/custom-test", jobPath(jobId))),
      onSuccess: (saved, jobId) => {
        client.setQueryData<StressJobView>(stressKey(jobId), (job) => job && { ...job, saved_test_id: saved.id });
        void client.invalidateQueries({ queryKey: customTestsKey(exerciseId) });
      },
    }),
  };
}

export function useReviewStatus() {
  return useQuery({
    queryKey: ["review-status"],
    queryFn: () => unwrap(api.GET("/api/review/status")),
    staleTime: Infinity,
  });
}

const reviewsKey = (attemptId: number) => ["reviews", attemptId];

export function useReviews(attemptId: number, enabled: boolean) {
  return useQuery({
    queryKey: reviewsKey(attemptId),
    queryFn: () => unwrap(api.GET("/api/attempts/{attempt_id}/reviews", attemptPath(attemptId))),
    enabled,
  });
}

/** Socratic or full is decided by the server from the attempt's state. */
export function useRequestReview(attemptId: number) {
  const client = useQueryClient();
  return useMutation<ReviewView, Error, void>({
    mutationFn: () => unwrap(api.POST("/api/attempts/{attempt_id}/reviews", attemptPath(attemptId))),
    onSuccess: () => void client.invalidateQueries({ queryKey: reviewsKey(attemptId) }),
  });
}
