/* eslint-disable @typescript-eslint/no-explicit-any, @typescript-eslint/no-unused-vars */
import { http } from "msw/http";
import { db, persist } from "./db";
import {
  paginate,
  detailError,
  drfError,
  requireAuth,
  unauthorized,
  localize,
  language,
} from "./utils";
const active = ["pending_payment", "confirmed", "in_progress"];
const asIso = (date: string, time: string) => `${date}T${time}+05:45`;
function slotsFor(pro: any, date: string) {
  const weekday = new Date(`${date}T12:00:00Z`).getUTCDay();
  const result: string[] = [];
  for (const w of pro.availability.filter(
    (x: any) => x.day_of_week === weekday,
  )) {
    let [h, m] = w.start_time.split(":").map(Number);
    const [eh, em] = w.end_time.split(":").map(Number);
    for (; h * 60 + m + 60 <= eh * 60 + em; m += 60) {
      if (m >= 60) {
        h++;
        m -= 60;
      }
      const iso = asIso(
        date,
        `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:00`,
      );
      if (new Date(iso) > new Date()) result.push(iso);
    }
  }
  return result
    .filter(
      (s) =>
        !db.bookings.some(
          (b: any) =>
            b.professional_id === pro.id &&
            active.includes(b.status) &&
            new Date(s).getTime() < new Date(b.end).getTime() &&
            new Date(s).getTime() + 3600000 > new Date(b.start).getTime(),
        ),
    )
    .sort();
}
const proBrief = (p: any) => ({
  id: p.id,
  display_name: p.display_name,
  session_rate: p.session_rate,
});
const bookingOut = (b: any) => ({
  ...b,
  professional: proBrief(
    db.professionals.find((p: any) => p.id === b.professional_id),
  ),
  professional_id: undefined,
});
const json = (body: unknown, status = 200) => Response.json(body, { status });
export const advancedHandlers = [
  http.get("*/api/professionals/", ({ request }) => {
    const u = requireAuth(request);
    const p = new URL(request.url).searchParams,
      lang = language(request, u ?? undefined);
    const rows = db.professionals
      .filter(
        (x: any) =>
          x.verification_status === "verified" &&
          x.is_accepting_clients &&
          (!p.has("speciality") ||
            x.specialities.some((s: any) => s.slug === p.get("speciality"))) &&
          (!p.has("language") || x.languages.includes(p.get("language"))),
      )
      .map((x: any) => ({
        id: x.id,
        display_name: x.display_name,
        photo: x.photo,
        headline: localize(x.headline, lang),
        specialities: x.specialities.map((s: any) => ({
          ...s,
          name: localize(s.name, lang),
        })),
        languages: x.languages,
        years_experience: x.years_experience,
        session_rate: x.session_rate,
        offers_free_intro: x.offers_free_intro,
        session_types: x.session_types,
      }));
    return json(paginate(rows, Number(p.get("page") ?? 1)));
  }),
  http.get("*/api/professionals/:id/slots/", ({ params, request }) => {
    const date = new URL(request.url).searchParams.get("date") ?? "",
      pro = db.professionals.find(
        (x: any) => x.id === params.id && x.verification_status === "verified",
      );
    if (
      !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
      Number.isNaN(Date.parse(`${date}T00:00:00Z`))
    )
      return detailError(400, "Use ?date=YYYY-MM-DD");
    if (!pro) return detailError(404, "Not found.");
    return json({ date, slots: slotsFor(pro, date) });
  }),
  http.get("*/api/professionals/:id/", ({ params, request }) => {
    const p = db.professionals.find(
      (x: any) => x.id === params.id && x.verification_status === "verified",
    );
    if (!p) return detailError(404, "Not found.");
    const lang = language(request);
    return json({
      id: p.id,
      display_name: p.display_name,
      photo: p.photo,
      headline: localize(p.headline, lang),
      bio: localize(p.bio, lang),
      specialities: p.specialities.map((s: any) => ({
        ...s,
        name: localize(s.name, lang),
      })),
      languages: p.languages,
      years_experience: p.years_experience,
      session_rate: p.session_rate,
      offers_free_intro: p.offers_free_intro,
      session_types: p.session_types,
      is_accepting_clients: p.is_accepting_clients,
      availability: p.availability,
    });
  }),
  http.post("*/api/professionals/apply/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    if (db.professionals.some((p: any) => p.user_id === u.id))
      return drfError({ detail: "Professional profile already exists." });
    const b = (await request.json()) as any;
    for (const key of [
      "display_name",
      "headline",
      "bio",
      "specialities",
      "languages",
      "years_experience",
      "license_number",
      "session_rate",
      "session_types",
      "offers_free_intro",
    ])
      if (b[key] === undefined)
        return drfError({ [key]: "This field is required." });
    if (!Array.isArray(b.specialities) || !b.specialities.length)
      return drfError({ specialities: "This list may not be empty." });
    const pro = {
      ...b,
      id: crypto.randomUUID(),
      user_id: u.id,
      verification_status: "pending",
      is_accepting_clients: false,
      photo: null,
      availability: [],
    };
    db.professionals.push(pro);
    u.role = "professional";
    persist();
    return json(b, 201);
  }),
  http.post("*/api/bookings/create/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = (await request.json()) as any;
    const p = db.professionals.find((x: any) => x.id === b.professional_id);
    if (!p) return drfError({ professional_id: "Not found." });
    if (p.verification_status !== "verified")
      return drfError({
        non_field_errors: "This professional is not verified.",
      });
    if (!p.is_accepting_clients)
      return drfError({
        non_field_errors: "This professional is not accepting clients.",
      });
    if (typeof b.start !== "string" || !/(Z|[+-]\d{2}:\d{2})$/.test(b.start))
      return drfError({ start: "Datetime must include an offset." });
    const start = new Date(b.start);
    if (Number.isNaN(start.getTime()) || start <= new Date())
      return drfError({
        non_field_errors: "Start time must be in the future.",
      });
    const local = b.start.replace(/Z$/, "+00:00");
    const date = local.slice(0, 10);
    if (!slotsFor(p, date).includes(local))
      return drfError({ non_field_errors: "Selected time is not available." });
    if (
      db.bookings.some(
        (x: any) =>
          x.professional_id === p.id &&
          x.start === local &&
          active.includes(x.status),
      )
    )
      return drfError({ non_field_errors: "Selected time is not available." });
    const end = new Date(start.getTime() + 3600000).toISOString();
    const item = {
      id: crypto.randomUUID(),
      professional_id: p.id,
      user_id: u.id,
      start: local,
      end,
      session_type: b.session_type ?? "video",
      status: "pending_payment",
      amount: p.session_rate,
      notes: b.notes ?? "",
      created_at: new Date().toISOString(),
    };
    db.bookings.push(item);
    persist();
    return json(
      {
        id: item.id,
        start: item.start,
        session_type: item.session_type,
        notes: item.notes,
        status: item.status,
        amount: item.amount,
        next_step: { action: "payment", body: { booking_id: item.id } },
      },
      201,
    );
  }),
  http.get("*/api/bookings/", ({ request }) => {
    const u = requireAuth(request);
    return u
      ? json(
          paginate(
            db.bookings
              .filter((b: any) => b.user_id === u.id)
              .sort((a: any, b: any) => b.start.localeCompare(a.start))
              .map(bookingOut),
            Number(new URL(request.url).searchParams.get("page") ?? 1),
          ),
        )
      : unauthorized(request);
  }),
  http.get("*/api/bookings/professional/", ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const p = db.professionals.find((x: any) => x.user_id === u.id);
    if (!p) return detailError(404, "Not found.");
    return json(
      paginate(
        db.bookings
          .filter((b: any) => b.professional_id === p.id)
          .sort((a: any, b: any) => b.start.localeCompare(a.start))
          .map(bookingOut),
      ),
    );
  }),
  http.post("*/api/bookings/:id/cancel/", ({ params, request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = db.bookings.find(
      (x: any) => x.id === params.id && x.user_id === u.id,
    );
    if (!b) return detailError(404, "Not found.");
    if (!["pending_payment", "confirmed"].includes(b.status))
      return detailError(400, "Booking cannot be cancelled.");
    if (
      b.status === "confirmed" &&
      new Date(b.start).getTime() - Date.now() <= 86400000
    )
      return detailError(
        400,
        "Confirmed bookings must be cancelled at least 24 h before start.",
      );
    b.status = "cancelled";
    persist();
    return json({ detail: "Booking cancelled." });
  }),
  http.get("*/api/counselling/:bookingId/", ({ params, request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = db.bookings.find((x: any) => x.id === params.bookingId);
    if (!b) return detailError(404, "Not found.");
    const p = db.professionals.find((x: any) => x.id === b.professional_id);
    if (b.user_id !== u.id && p?.user_id !== u.id)
      return detailError(
        403,
        "You do not have permission to access this session.",
      );
    if (!b.counselling)
      return detailError(404, "No session yet — payment pending.");
    return json(b.counselling);
  }),
  http.post("*/api/counselling/:bookingId/", async ({ params, request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = db.bookings.find((x: any) => x.id === params.bookingId);
    if (!b) return detailError(404, "Not found.");
    const p = db.professionals.find((x: any) => x.id === b.professional_id);
    if (b.user_id !== u.id && p?.user_id !== u.id)
      return detailError(
        403,
        "You do not have permission to access this session.",
      );
    const { action } = (await request.json()) as any;
    if (action === "start" && b.status !== "confirmed")
      return detailError(400, "Booking must be confirmed before starting.");
    if (action === "end" && b.status !== "in_progress")
      return detailError(400, "Booking must be in progress before ending.");
    if (!["start", "end"].includes(action))
      return detailError(400, "Invalid action.");
    b.status = action === "start" ? "in_progress" : "completed";
    if (!b.counselling)
      b.counselling = {
        booking: b.id,
        meeting_url: `https://meet.jit.si/mvp-session-${crypto.randomUUID().replaceAll("-", "").slice(0, 16)}`,
        started_at: null,
        ended_at: null,
      };
    if (action === "start") b.counselling.started_at = new Date().toISOString();
    else b.counselling.ended_at = new Date().toISOString();
    persist();
    return json(b.counselling);
  }),
  http.post("*/api/payments/initiate/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = (await request.json()) as any;
    if (!["esewa", "khalti"].includes(b.provider))
      return detailError(400, "provider must be 'esewa' or 'khalti'.");
    const booking = db.bookings.find(
      (x: any) =>
        x.id === b.booking_id &&
        x.user_id === u.id &&
        x.status === "pending_payment",
    );
    if (!booking) return detailError(404, "Not found.");
    const id = crypto.randomUUID();
    const payment = {
      id,
      booking: booking.id,
      provider: b.provider,
      amount: booking.amount,
      currency: "NPR",
      status: "initiated",
      transaction_uuid: crypto.randomUUID(),
      paid_at: null,
      user_id: u.id,
    };
    db.payments.push(payment);
    persist();
    return json(
      b.provider === "khalti"
        ? {
            payment_id: id,
            provider: "khalti",
            payment_url: `/mock-gateway/${id}`,
          }
        : {
            payment_id: id,
            provider: "esewa",
            form_url: `/mock-gateway/${id}`,
            fields: {
              amount: booking.amount,
              tax_amount: "0.00",
              total_amount: booking.amount,
              transaction_uuid: payment.transaction_uuid,
              product_code: "MOCK",
              success_url: "/mock-success",
              failure_url: "/mock-failure",
              signed_field_names: "total_amount,transaction_uuid,product_code",
              signature: "FAKE-SIGNATURE",
            },
          },
    );
  }),
  http.get("*/api/payments/:id/", ({ params, request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const p = db.payments.find(
      (x: any) => x.id === params.id && x.user_id === u.id,
    );
    if (!p) return detailError(404, "Not found.");
    const { user_id, ...safe } = p;
    return json(safe);
  }),
  http.get("*/api/journal/", ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const rows = db.journal
      .filter((x: any) => x.user_id === u.id)
      .sort((a: any, b: any) => b.updated_at.localeCompare(a.updated_at));
    return json(
      paginate(
        rows,
        Number(new URL(request.url).searchParams.get("page") ?? 1),
      ),
    );
  }),
  http.post("*/api/journal/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = (await request.json()) as any;
    if (typeof b.content !== "string")
      return drfError({ content: "This field is required." });
    if (
      b.mood !== undefined &&
      !["great", "good", "okay", "low", "bad", "awful"].includes(b.mood)
    )
      return drfError({ mood: "Select a valid choice." });
    const now = new Date().toISOString();
    const item = {
      id: db.journal.reduce((n: number, x: any) => Math.max(n, x.id), 0) + 1,
      title: b.title,
      content: b.content,
      mood: b.mood,
      created_at: now,
      updated_at: now,
      user_id: u.id,
    };
    db.journal.push(item);
    persist();
    const { user_id, ...safe } = item;
    return json(safe, 201);
  }),
  http.all("*/api/journal/:id/", async ({ params, request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const item = db.journal.find(
      (x: any) => x.id === Number(params.id) && x.user_id === u.id,
    );
    if (!item) return detailError(404, "Not found.");
    if (request.method === "GET") {
      const { user_id, ...safe } = item;
      return json(safe);
    }
    if (request.method === "DELETE") {
      db.journal = db.journal.filter((x: any) => x !== item);
      persist();
      return new Response(null, { status: 204 });
    }
    const b = (await request.json()) as any;
    if (request.method === "PUT" && typeof b.content !== "string")
      return drfError({ content: "This field is required." });
    if (b.content !== undefined && typeof b.content !== "string")
      return drfError({ content: "Not a valid string." });
    if (
      b.mood !== undefined &&
      !["great", "good", "okay", "low", "bad", "awful"].includes(b.mood)
    )
      return drfError({ mood: "Select a valid choice." });
    Object.assign(item, b, { updated_at: new Date().toISOString() });
    persist();
    const { user_id, ...safe } = item;
    return json(safe);
  }),
];
export function settleMockPayment(id: string, success: boolean) {
  const p = db.payments.find((x: any) => x.id === id);
  if (!p) return false;
  const b = db.bookings.find((x: any) => x.id === p.booking);
  p.status = success ? "completed" : "failed";
  p.paid_at = success ? new Date().toISOString() : null;
  if (success && b) {
    b.status = "confirmed";
    b.counselling = {
      booking: b.id,
      meeting_url: `https://meet.jit.si/mvp-session-${crypto.randomUUID().replaceAll("-", "").slice(0, 16)}`,
      started_at: null,
      ended_at: null,
    };
  }
  persist();
  return true;
}
export function verifyPendingProfessionals() {
  for (const p of db.professionals.filter(
    (x: any) => x.verification_status === "pending",
  )) {
    p.verification_status = "verified";
    p.is_accepting_clients = true;
  }
  persist();
}
