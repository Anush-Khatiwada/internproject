import { z } from "zod";
import { decimalStringSchema } from "./common";
export const sessionTypes = ["video", "audio", "chat"] as const;
export function isSessionType(
  value: string,
): value is (typeof sessionTypes)[number] {
  return (sessionTypes as readonly string[]).includes(value);
}
const sessionTypesResponseSchema = z
  .array(z.string())
  .transform((values) => values.filter(isSessionType));
const languagesResponseSchema = z
  .array(z.string())
  .transform((values) =>
    values.filter((value) => value === "en" || value === "ne"),
  );
const contentTextSchema = z.object({
  en: z.string().min(1),
  ne: z.string().optional(),
});
export const specialitySchema = z.object({
  id: z.number().int(),
  slug: z.string(),
  name: z.string(),
});
const base = z.object({
  id: z.coerce.string(),
  display_name: z.string(),
  photo: z.string().nullable(),
  headline: z.string(),
  specialities: z.array(specialitySchema),
  languages: languagesResponseSchema,
  years_experience: z.number(),
  session_rate: decimalStringSchema,
  offers_free_intro: z.boolean(),
  session_types: sessionTypesResponseSchema,
});
export const professionalListSchema = base;
export const professionalDetailSchema = base.extend({
  bio: z.string(),
  availability: z.array(
    z.object({
      id: z.number().int(),
      day_of_week: z.number().int().min(0).max(6),
      start_time: z.string(),
      end_time: z.string(),
    }),
  ),
  is_accepting_clients: z.boolean(),
});
export const slotsResponseSchema = z.object({
  date: z.string(),
  slots: z.array(z.string().datetime({ offset: true })),
});
const professionalApplyShape = {
  display_name: z.string().min(1).max(120),
  headline: contentTextSchema,
  bio: contentTextSchema,
  specialities: z.array(z.number().int()).min(1),
  languages: z.array(z.string()),
  years_experience: z.number().int().min(0).max(60),
  license_number: z.string(),
  session_rate: decimalStringSchema,
  session_types: z.array(z.enum(sessionTypes)),
  offers_free_intro: z.boolean(),
};
export const professionalApplyRequestSchema = z.object(professionalApplyShape);
export const professionalApplyResponseSchema = z.object(professionalApplyShape);
export type ProfessionalList = z.infer<typeof professionalListSchema>;
export type ProfessionalDetail = z.infer<typeof professionalDetailSchema>;
export type SlotsResponse = z.infer<typeof slotsResponseSchema>;
export type ProfessionalApplyRequest = z.infer<
  typeof professionalApplyRequestSchema
>;
export type ProfessionalApplyResponse = z.infer<
  typeof professionalApplyResponseSchema
>;
