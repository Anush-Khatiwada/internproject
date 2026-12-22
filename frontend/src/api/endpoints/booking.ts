import { apiFetch } from "../client";
import { parse } from "../parse";
import { paginatedSchema } from "../schemas/common";
import {
  bookingSchema,
  bookingCreateRequestSchema,
  bookingCreateResponseSchema,
  cancelResponseSchema,
  counsellingSessionSchema,
  counsellingActionRequestSchema,
} from "../schemas/booking";
export async function listMyBookings() {
  return parse(
    paginatedSchema(bookingSchema),
    await apiFetch("/bookings/"),
    "my bookings",
  );
}
export async function listProfessionalBookings() {
  return parse(
    paginatedSchema(bookingSchema),
    await apiFetch("/bookings/professional/"),
    "professional bookings",
  );
}
export async function createBooking(input: unknown) {
  const body = bookingCreateRequestSchema.parse(input);
  return parse(
    bookingCreateResponseSchema,
    await apiFetch("/bookings/create/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
    "create booking",
  );
}
export async function cancelBooking(id: string) {
  return parse(
    cancelResponseSchema,
    await apiFetch(`/bookings/${id}/cancel/`, { method: "POST" }),
    "cancel booking",
  );
}
export async function getCounselling(id: string) {
  return parse(
    counsellingSessionSchema,
    await apiFetch(`/counselling/${id}/`),
    "counselling session",
  );
}
export async function changeCounselling(id: string, input: unknown) {
  return parse(
    counsellingSessionSchema,
    await apiFetch(`/counselling/${id}/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(counsellingActionRequestSchema.parse(input)),
    }),
    "counselling session update",
  );
}
