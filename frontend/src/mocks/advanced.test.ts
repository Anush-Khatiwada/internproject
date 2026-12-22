import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";
import { server } from "./server";
import { resetDb, db } from "./db";
import { login } from "../api/endpoints/auth";
import { setAccessToken } from "../auth/token";
import {
  professionalListSchema,
  professionalDetailSchema,
  slotsResponseSchema,
} from "../api/schemas/professionals";
import {
  bookingCreateResponseSchema,
  bookingSchema,
  counsellingSessionSchema,
} from "../api/schemas/booking";
import { paymentInitiateSchema, paymentSchema } from "../api/schemas/payments";
import { journalEntrySchema } from "../api/schemas/journal";
import { paginatedSchema } from "../api/schemas/common";
import { settleMockPayment } from "./advanced";
const base = "http://localhost:8000/api";
beforeAll(() => server.listen({ onUnhandledFrame: "bypass" }));
afterEach(() => {
  server.resetHandlers();
  resetDb();
  setAccessToken(null);
});
afterAll(() => server.close());
async function auth(email = "demo.user@example.com") {
  const t = await login({ email, password: "Demo@12345" });
  setAccessToken(t.access);
  return t.access;
}
async function call(path: string, token: string, init: RequestInit = {}) {
  return fetch(`${base}${path}`, {
    ...init,
    headers: {
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      Authorization: `Bearer ${token}`,
    },
  });
}
async function nextSlot(id: string) {
  for (let i = 1; i < 15; i++) {
    const date = new Date(Date.now() + i * 86400000).toISOString().slice(0, 10);
    const r = await fetch(`${base}/professionals/${id}/slots/?date=${date}`);
    const data = await r.json();
    if (data.slots?.length) return { date, slot: data.slots[0] as string };
  }
  throw new Error("No future fixture slot");
}
describe("professional, booking, payment and journal mocks", () => {
  it("serves six verified professionals, hides pending profile, and validates shapes", async () => {
    const r = await fetch(`${base}/professionals/`);
    const page = paginatedSchema(professionalListSchema).parse(await r.json());
    expect(page.count).toBe(6);
    expect(page.results.every((x) => x.photo === null)).toBe(true);
    const detail = await (
      await fetch(`${base}/professionals/${page.results[0]!.id}/`)
    ).json();
    professionalDetailSchema.parse(detail);
    expect(
      (
        await fetch(
          `${base}/professionals/d5829322-8ed5-4b6c-9c88-e0c8d2a2a130/`,
        )
      ).status,
    ).toBe(404);
  });
  it("creates offset Kathmandu slots, excludes past and booked times", async () => {
    const id = db.professionals[0].id;
    const { date, slot } = await nextSlot(id);
    const token = await auth();
    const first = slotsResponseSchema.parse(
      await (
        await fetch(`${base}/professionals/${id}/slots/?date=${date}`)
      ).json(),
    );
    expect(first.slots).toContain(slot);
    expect(slot).toMatch(/\+05:45$/);
    const created = bookingCreateResponseSchema.parse(
      await (
        await call("/bookings/create/", token, {
          method: "POST",
          body: JSON.stringify({ professional_id: id, start: slot }),
        })
      ).json(),
    );
    expect(created.status).toBe("pending_payment");
    const mine = await (await call("/bookings/", token)).json();
    expect(paginatedSchema(bookingSchema).parse(mine).results).toHaveLength(1);
    const second = slotsResponseSchema.parse(
      await (
        await fetch(`${base}/professionals/${id}/slots/?date=${date}`)
      ).json(),
    );
    expect(second.slots).not.toContain(slot);
  });
  it("rejects missing-offset, past, unavailable, and duplicate bookings", async () => {
    const id = db.professionals[0].id,
      token = await auth();
    const { slot } = await nextSlot(id);
    for (const start of [
      "2026-12-22T10:00:00",
      new Date(Date.now() - 86400000).toISOString(),
      slot.replace(/T\d\d:\d\d:\d\d\+05:45$/, "T09:00:00+05:45"),
    ])
      expect(
        (
          await call("/bookings/create/", token, {
            method: "POST",
            body: JSON.stringify({ professional_id: id, start }),
          })
        ).status,
      ).toBe(400);
    const payload = { professional_id: id, start: slot };
    expect(
      (
        await call("/bookings/create/", token, {
          method: "POST",
          body: JSON.stringify(payload),
        })
      ).status,
    ).toBe(201);
    expect(
      (
        await call("/bookings/create/", token, {
          method: "POST",
          body: JSON.stringify(payload),
        })
      ).status,
    ).toBe(400);
  });
  it("enforces cancellation rules and confirmed 24-hour threshold", async () => {
    const id = db.professionals[0].id,
      token = await auth(),
      { slot } = await nextSlot(id);
    const created = await (
      await call("/bookings/create/", token, {
        method: "POST",
        body: JSON.stringify({ professional_id: id, start: slot }),
      })
    ).json();
    expect(
      (await call(`/bookings/${created.id}/cancel/`, token, { method: "POST" }))
        .status,
    ).toBe(200);
    const b = {
      ...db.bookings[0],
      id: crypto.randomUUID(),
      start: new Date(Date.now() + 3600000).toISOString(),
      status: "confirmed",
    };
    db.bookings.push(b);
    expect(
      (await call(`/bookings/${b.id}/cancel/`, token, { method: "POST" }))
        .status,
    ).toBe(400);
    b.start = new Date(Date.now() + 3 * 86400000).toISOString();
    expect(
      (await call(`/bookings/${b.id}/cancel/`, token, { method: "POST" }))
        .status,
    ).toBe(200);
  });
  it("requires payment before counselling, then returns schema-valid session after success", async () => {
    const id = db.professionals[0].id,
      token = await auth(),
      { slot } = await nextSlot(id);
    const booking = await (
      await call("/bookings/create/", token, {
        method: "POST",
        body: JSON.stringify({ professional_id: id, start: slot }),
      })
    ).json();
    expect((await call(`/counselling/${booking.id}/`, token)).status).toBe(404);
    const initiation = paymentInitiateSchema.parse(
      await (
        await call("/payments/initiate/", token, {
          method: "POST",
          body: JSON.stringify({ booking_id: booking.id, provider: "khalti" }),
        })
      ).json(),
    );
    const paymentId = initiation.payment_id;
    settleMockPayment(paymentId, true);
    paymentSchema.parse(
      await (await call(`/payments/${paymentId}/`, token)).json(),
    );
    counsellingSessionSchema.parse(
      await (await call(`/counselling/${booking.id}/`, token)).json(),
    );
  });
  it("isolates journal CRUD between users and validates every response shape", async () => {
    const user = await auth();
    const made = journalEntrySchema.parse(
      await (
        await call("/journal/", user, {
          method: "POST",
          body: JSON.stringify({ content: "Private entry", mood: "good" }),
        })
      ).json(),
    );
    expect(
      paginatedSchema(journalEntrySchema).parse(
        await (await call("/journal/", user)).json(),
      ).results,
    ).toHaveLength(1);
    const other = await auth("demo.admin@example.com");
    expect((await call(`/journal/${made.id}/`, other)).status).toBe(404);
    const updated = journalEntrySchema.parse(
      await (
        await call(`/journal/${made.id}/`, user, {
          method: "PATCH",
          body: JSON.stringify({ content: "Updated" }),
        })
      ).json(),
    );
    expect(updated.content).toBe("Updated");
    expect(
      (await call(`/journal/${made.id}/`, user, { method: "DELETE" })).status,
    ).toBe(204);
  });
});
