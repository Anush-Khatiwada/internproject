import { apiFetch } from "../client";
import { parse } from "../parse";
import {
  paymentInitiateRequestSchema,
  paymentInitiateSchema,
  paymentSchema,
} from "../schemas/payments";
export async function initiatePayment(input: unknown) {
  return parse(
    paymentInitiateSchema,
    await apiFetch("/payments/initiate/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(paymentInitiateRequestSchema.parse(input)),
    }),
    "payment initiation",
  );
}
export async function getPayment(id: string) {
  return parse(
    paymentSchema,
    await apiFetch(`/payments/${id}/`),
    "payment status",
  );
}
