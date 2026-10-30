import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type AttemptView, type JudgeResult, unwrap } from "./client";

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
      if (attempt.ended_at !== null) {
        void client.invalidateQueries({ queryKey: ["exercise", exerciseId] });
        void client.invalidateQueries({ queryKey: ["exercises"] });
      }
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
        void client.invalidateQueries({ queryKey: ["exercise", exerciseId] });
        void client.invalidateQueries({ queryKey: ["exercises"] });
      }
    },
  });
}

export interface DebugTarget {
  group: "sample" | "hidden";
  name: string;
}

export function useDebugRun(attemptId: number) {
  return useMutation<JudgeResult, Error, { code: string; target: DebugTarget }>({
    mutationFn: ({ code, target }) =>
      unwrap(api.POST("/api/attempts/{attempt_id}/debug", { ...attemptPath(attemptId), body: { code, ...target } })),
  });
}
