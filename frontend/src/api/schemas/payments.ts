import { z } from "zod";
import { decimalStringSchema } from "./common";
import { uuidSchema } from "./auth";
export const paymentStatuses = [
  "initiated",
  "completed",
  "failed",
  "refunded",
] as const;
export const paymentInitiateRequestSchema = z.object({
  booking_id: uuidSchema,
  provider: z.enum(["esewa", "khalti"]),
});
export const paymentInitiateSchema = z.discriminatedUnion("provider", [
  z.object({
    payment_id: uuidSchema,
    provider: z.literal("esewa"),
    form_url: z.string(),
    fields: z.record(z.string(), z.string()),
  }),
  z.object({
    payment_id: uuidSchema,
    provider: z.literal("khalti"),
    payment_url: z.string(),
  }),
]);
export const paymentSchema = z.object({
  id: uuidSchema,
  booking: uuidSchema,
  provider: z.enum(["esewa", "khalti"]),
  amount: decimalStringSchema,
  currency: z.string(),
  status: z.enum(paymentStatuses),
  transaction_uuid: uuidSchema,
  paid_at: z.string().datetime({ offset: true }).nullable(),
});
export type PaymentInitiateRequest = z.infer<
  typeof paymentInitiateRequestSchema
>;
export type PaymentInitiate = z.infer<typeof paymentInitiateSchema>;
export type Payment = z.infer<typeof paymentSchema>;
