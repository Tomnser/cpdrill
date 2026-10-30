import { useMutation, useQuery } from "@tanstack/react-query";
import { api, unwrap, type JudgeResult } from "./client";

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

export type JudgeAction = "run" | "submit";

export function useJudge(exerciseId: string) {
  return useMutation<JudgeResult, Error, { action: JudgeAction; code: string }>({
    mutationFn: ({ action, code }) => {
      const params = { path: { exercise_id: exerciseId } };
      const path = action === "run" ? "/api/exercises/{exercise_id}/run" : "/api/exercises/{exercise_id}/submit";
      return unwrap(api.POST(path, { params, body: { code } }));
    },
  });
}

export interface DebugTarget {
  group: "sample" | "hidden";
  name: string;
}

export function useDebugRun(exerciseId: string) {
  return useMutation<JudgeResult, Error, { code: string; target: DebugTarget }>({
    mutationFn: ({ code, target }) =>
      unwrap(
        api.POST("/api/exercises/{exercise_id}/debug", {
          params: { path: { exercise_id: exerciseId } },
          body: { code, ...target },
        }),
      ),
  });
}
