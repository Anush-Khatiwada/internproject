import { z } from "zod";
export const supportSections = [
  "relationship",
  "just_talk",
  "self_help",
] as const;
export const exerciseCategories = [
  "communication",
  "conflict_resolution",
  "trust",
  "intimacy",
  "self_care",
] as const;
export const supportTopicSchema = z.object({
  id: z.number().int(),
  section: z.enum(supportSections),
  title: z.string(),
  body: z.string(),
});
export const exerciseSchema = z.object({
  id: z.number().int(),
  category: z.enum(exerciseCategories),
  title: z.string(),
  description: z.string(),
  steps: z.array(z.string()),
  duration_minutes: z.number(),
});
export const talkStatuses = [
  "pending",
  "matched",
  "completed",
  "cancelled",
] as const;
export const talkRequestCreateSchema = z.object({
  message: z.string().optional(),
  preferred_language: z.enum(["en", "ne"]).default("en"),
});
export const talkRequestSchema = z.object({
  id: z.string(),
  message: z.string(),
  preferred_language: z.enum(["en", "ne"]),
  status: z.enum(talkStatuses),
  created_at: z.string(),
});
export const exerciseCompletionCreateSchema = z.object({
  exercise: z.number().int(),
  notes: z.string().optional(),
});
export const exerciseCompletionSchema = z.object({
  id: z.number().int(),
  exercise: z.number().int(),
  notes: z.string(),
  created_at: z.string(),
});
export type SupportTopic = z.infer<typeof supportTopicSchema>;
export type Exercise = z.infer<typeof exerciseSchema>;
export type TalkRequestCreate = z.infer<typeof talkRequestCreateSchema>;
export type TalkRequest = z.infer<typeof talkRequestSchema>;
export type ExerciseCompletionCreate = z.infer<
  typeof exerciseCompletionCreateSchema
>;
export type ExerciseCompletion = z.infer<typeof exerciseCompletionSchema>;
