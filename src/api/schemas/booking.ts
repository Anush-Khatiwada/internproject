import { z } from "zod";
import { decimalStringSchema } from "./common";
import { sessionTypes } from "./professionals";
import { uuidSchema } from "./auth";
export const bookingStatuses = [
  "pending_payment",
  "confirmed",
  "in_progress",
  "completed",
  "cancelled",
  "no_show",
] as const;
const datetimeSchema = z.string().datetime({ offset: true });
export const bookingSchema = z.object({
  id: uuidSchema,
  professional: z.object({
    id: z.coerce.string(),
    display_name: z.string(),
    session_rate: decimalStringSchema,
  }),
  start: datetimeSchema,
  end: datetimeSchema,
  session_type: z.enum(sessionTypes),
  status: z.enum(bookingStatuses),
  amount: decimalStringSchema,
  notes: z.string(),
  created_at: datetimeSchema,
});
export const bookingCreateRequestSchema = z.object({
  professional_id: z.string(),
  start: datetimeSchema,
  session_type: z.enum(sessionTypes).default("video"),
  notes: z.string().optional(),
});
export type BookingCreateInput = z.input<typeof bookingCreateRequestSchema>;
export const bookingCreateResponseSchema = z.object({
  id: uuidSchema,
  start: datetimeSchema,
  session_type: z.enum(sessionTypes),
  notes: z.string(),
  status: z.literal("pending_payment"),
  amount: decimalStringSchema,
  next_step: z.object({ action: z.string(), body: z.unknown() }),
});
export const cancelResponseSchema = z.object({ detail: z.string() });
export const counsellingSessionSchema = z.object({
  booking: uuidSchema,
  meeting_url: z.string(),
  started_at: z.string().nullable(),
  ended_at: z.string().nullable(),
});
export const counsellingActionRequestSchema = z.object({
  action: z.enum(["start", "end"]),
});
export type Booking = z.infer<typeof bookingSchema>;
export type BookingCreateRequest = z.infer<typeof bookingCreateRequestSchema>;
export type BookingCreateResponse = z.infer<typeof bookingCreateResponseSchema>;
export type CancelResponse = z.infer<typeof cancelResponseSchema>;
export type CounsellingSession = z.infer<typeof counsellingSessionSchema>;
export type CounsellingActionRequest = z.infer<
  typeof counsellingActionRequestSchema
>;
