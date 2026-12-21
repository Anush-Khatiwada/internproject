import { z } from "zod";
export const moods = ["great", "good", "okay", "low", "bad", "awful"] as const;
export const journalEntrySchema = z.object({
  id: z.number().int(),
  title: z.string().max(200).optional(),
  content: z.string(),
  mood: z.enum(moods).optional(),
  created_at: z.string(),
  updated_at: z.string(),
});
export const journalCreateRequestSchema = z.object({
  title: z.string().max(200).optional(),
  content: z.string(),
  mood: z.enum(moods).optional(),
});
export const journalUpdateRequestSchema = journalCreateRequestSchema.partial();
export type JournalEntry = z.infer<typeof journalEntrySchema>;
export type JournalCreateRequest = z.infer<typeof journalCreateRequestSchema>;
export type JournalUpdateRequest = z.infer<typeof journalUpdateRequestSchema>;
