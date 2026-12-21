import { z } from 'zod'
import { decimalStringSchema, localizedTextSchema } from './common'
export const sessionTypes = ['video','audio','chat'] as const
export const specialitySchema = z.object({ id: z.coerce.string(), slug: z.string(), name: z.string() })
const base = z.object({ id: z.coerce.string(), display_name: z.string(), photo: z.string().nullable(), headline: z.string(), specialities: z.array(specialitySchema), languages: z.array(z.string()), years_experience: z.number(), session_rate: decimalStringSchema, offers_free_intro: z.boolean(), session_types: z.array(z.enum(sessionTypes)) })
export const professionalListSchema = base
export const professionalDetailSchema = base.extend({ bio: z.string(), availability: z.array(z.object({ id: z.coerce.string(), day_of_week: z.number(), start_time: z.string(), end_time: z.string() })), is_accepting_clients: z.boolean() })
export const slotsResponseSchema = z.object({ date: z.string(), slots: z.array(z.string()) })
export const professionalApplyRequestSchema = z.object({ display_name: z.string().max(120), headline: localizedTextSchema.partial(), bio: localizedTextSchema.partial(), specialities: z.array(z.number().int()), languages: z.array(z.string()), years_experience: z.number(), license_number: z.string(), session_rate: decimalStringSchema, session_types: z.array(z.enum(sessionTypes)), offers_free_intro: z.boolean() })
export const professionalApplyResponseSchema = z.object({ display_name: z.string(), headline: localizedTextSchema.partial(), bio: localizedTextSchema.partial(), specialities: z.array(z.number().int()), languages: z.array(z.string()), years_experience: z.number(), license_number: z.string(), session_rate: decimalStringSchema, session_types: z.array(z.enum(sessionTypes)), offers_free_intro: z.boolean() })
export type ProfessionalList = z.infer<typeof professionalListSchema>; export type ProfessionalDetail = z.infer<typeof professionalDetailSchema>; export type SlotsResponse = z.infer<typeof slotsResponseSchema>; export type ProfessionalApplyRequest = z.infer<typeof professionalApplyRequestSchema>; export type ProfessionalApplyResponse = z.infer<typeof professionalApplyResponseSchema>
