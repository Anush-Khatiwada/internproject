import { apiFetch } from "../client";
import { parse } from "../parse";
import { paginatedSchema } from "../schemas/common";
import {
  supportTopicSchema,
  exerciseSchema,
  talkRequestSchema,
  talkRequestCreateSchema,
  exerciseCompletionSchema,
  exerciseCompletionCreateSchema,
} from "../schemas/content";
const query = (params?: Record<string, string | number | undefined>) => {
  const q = new URLSearchParams();
  Object.entries(params ?? {}).forEach(([k, v]) => {
    if (v !== undefined) q.set(k, String(v));
  });
  const s = q.toString();
  return s ? `?${s}` : "";
};
export async function listSupportTopics(params?: {
  section?: string;
  page?: number;
}) {
  return parse(
    paginatedSchema(supportTopicSchema),
    await apiFetch(`/support-topics/${query(params)}`),
    "support topics",
  );
}
export async function getSupportTopic(id: number) {
  return parse(
    supportTopicSchema,
    await apiFetch(`/support-topics/${id}/`),
    "support topic",
  );
}
export async function listExercises(params?: {
  category?: string;
  page?: number;
}) {
  return parse(
    paginatedSchema(exerciseSchema),
    await apiFetch(`/exercises/${query(params)}`),
    "exercises",
  );
}
export async function getExercise(id: number) {
  return parse(exerciseSchema, await apiFetch(`/exercises/${id}/`), "exercise");
}
export async function listTalkRequests() {
  return parse(
    paginatedSchema(talkRequestSchema),
    await apiFetch("/talk-requests/"),
    "talk requests",
  );
}
export async function createTalkRequest(input: unknown) {
  return parse(
    talkRequestSchema,
    await apiFetch("/talk-requests/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(talkRequestCreateSchema.parse(input)),
    }),
    "talk request",
  );
}
export async function listExerciseCompletions() {
  return parse(
    paginatedSchema(exerciseCompletionSchema),
    await apiFetch("/exercise-completions/"),
    "exercise completions",
  );
}
export async function createExerciseCompletion(input: unknown) {
  return parse(
    exerciseCompletionSchema,
    await apiFetch("/exercise-completions/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(exerciseCompletionCreateSchema.parse(input)),
    }),
    "exercise completion",
  );
}
