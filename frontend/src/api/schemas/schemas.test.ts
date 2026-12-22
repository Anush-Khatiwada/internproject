import { describe, expect, it } from "vitest";
import {
  registerRequestSchema,
  registerResponseSchema,
  tokenRequestSchema,
  tokenPairSchema,
  refreshRequestSchema,
  meSchema,
  meUpdateRequestSchema,
  onboardingQuestionsSchema,
  onboardingSchema,
  onboardingUpdateRequestSchema,
  supportTopicSchema,
  exerciseSchema,
  talkRequestCreateSchema,
  talkRequestSchema,
  exerciseCompletionCreateSchema,
  exerciseCompletionSchema,
  professionalListSchema,
  professionalDetailSchema,
  slotsResponseSchema,
  professionalApplyRequestSchema,
  professionalApplyResponseSchema,
  bookingSchema,
  bookingCreateRequestSchema,
  bookingCreateResponseSchema,
  cancelResponseSchema,
  counsellingSessionSchema,
  counsellingActionRequestSchema,
  paymentInitiateRequestSchema,
  paymentInitiateSchema,
  paymentSchema,
  journalEntrySchema,
  journalCreateRequestSchema,
  journalUpdateRequestSchema,
  crisisResourceSchema,
  paginatedSchema,
  drfErrorSchema,
} from "./index";

const uid = "123e4567-e89b-12d3-a456-426614174000";
const pro = {
  id: uid,
  display_name: "Asha",
  photo: null,
  headline: "Counsellor",
  specialities: [],
  languages: ["en", "ne"],
  years_experience: 3,
  session_rate: "1500.00",
  offers_free_intro: false,
  session_types: ["video"] as "video"[],
};
const booking = {
  id: uid,
  professional: { id: uid, display_name: "Asha", session_rate: "1500.00" },
  start: "2026-12-22T10:00:00+05:45",
  end: "2026-12-22T11:00:00+05:45",
  session_type: "video",
  status: "pending_payment",
  amount: "1500.00",
  notes: "",
  created_at: "2026-12-21T10:00:00Z",
};
const me = {
  id: uid,
  email: "a@example.com",
  phone: "",
  role: "user",
  preferred_language: "en",
  is_onboarded: false,
  date_joined: "2026-12-21T10:00:00Z",
};

describe("contract Zod schemas", () => {
  it("register request and response", () => {
    expect(
      registerRequestSchema.parse({
        email: "a@example.com",
        password: "SafePassword1",
      }).preferred_language,
    ).toBe("en");
    expect(
      registerResponseSchema.parse({
        id: uid,
        email: "a@example.com",
        phone: "",
        preferred_language: "en",
      }),
    ).toBeTruthy();
  });
  it("token request and pair response", () => {
    expect(
      tokenRequestSchema.parse({ email: "a@example.com", password: "x" }),
    ).toBeTruthy();
    expect(tokenPairSchema.parse({ access: "a", refresh: "r" })).toBeTruthy();
  });
  it("refresh request and response", () => {
    expect(refreshRequestSchema.parse({ refresh: "r" })).toBeTruthy();
    expect(
      tokenPairSchema.parse({ access: "a", refresh: "rotated" }),
    ).toBeTruthy();
  });
  it("me response and update request", () => {
    expect(meSchema.parse(me)).toBeTruthy();
    expect(
      meUpdateRequestSchema.parse({
        email: "new@example.com",
        phone: "123",
        preferred_language: "ne",
      }),
    ).toBeTruthy();
    expect(meSchema.safeParse({ ...me, role: "patient" }).success).toBe(false);
  });
  it("onboarding questions, response and update request", () => {
    expect(
      onboardingQuestionsSchema.parse({
        questions: [
          {
            id: "primary_need",
            type: "single_choice",
            question: { en: "Need", ne: "आवश्यकता" },
            options: [{ value: "stress", label: { en: "Stress", ne: "तनाव" } }],
          },
        ],
      }),
    ).toBeTruthy();
    expect(
      onboardingSchema.parse({
        primary_need: "",
        relationship_status: "",
        concerns: [],
        preferred_professional_gender: "",
        budget: "any",
        recommended_sections: [],
      }),
    ).toBeTruthy();
    expect(
      onboardingUpdateRequestSchema.parse({
        primary_need: "stress",
        budget: "free",
      }),
    ).toBeTruthy();
  });
  it("content items and create bodies", () => {
    expect(
      supportTopicSchema.parse({
        id: 1,
        section: "relationship",
        title: "Title",
        body: "Body",
      }),
    ).toBeTruthy();
    expect(
      exerciseSchema.parse({
        id: 1,
        category: "trust",
        title: "Title",
        description: "Description",
        steps: ["Do"],
        duration_minutes: 10,
      }),
    ).toBeTruthy();
    expect(talkRequestCreateSchema.parse({}).preferred_language).toBe("en");
    expect(
      talkRequestSchema.parse({
        id: "1",
        message: "Hi",
        preferred_language: "en",
        status: "pending",
        created_at: "2026-12-21T00:00:00Z",
      }),
    ).toBeTruthy();
    expect(exerciseCompletionCreateSchema.parse({ exercise: 1 })).toBeTruthy();
    expect(
      exerciseCompletionSchema.parse({
        id: 1,
        exercise: 1,
        notes: "",
        created_at: "2026-12-21T00:00:00Z",
      }),
    ).toBeTruthy();
  });
  it("professional item/detail/slots/application", () => {
    const apply = {
      display_name: "Asha",
      headline: { en: "Counsellor" },
      bio: { en: "Bio" },
      specialities: [1],
      languages: ["en", "ne"],
      years_experience: 3,
      license_number: "",
      session_rate: "1500.00",
      session_types: ["video"],
      offers_free_intro: false,
    };
    const tolerant = professionalListSchema.parse({
      ...pro,
      session_types: ["video", "phone"],
    });
    expect(tolerant.session_types).toEqual(["video"]);
    expect(
      professionalDetailSchema.parse({
        ...pro,
        bio: "Bio",
        availability: [
          {
            id: 2,
            day_of_week: 0,
            start_time: "09:00:00",
            end_time: "10:00:00",
          },
        ],
        is_accepting_clients: true,
      }),
    ).toBeTruthy();
    expect(
      slotsResponseSchema.parse({
        date: "2026-12-22",
        slots: ["2026-12-22T10:00:00+05:45"],
      }),
    ).toBeTruthy();
    expect(
      slotsResponseSchema.safeParse({
        date: "2026-12-22",
        slots: ["2026-12-22T10:00:00"],
      }).success,
    ).toBe(false);
    expect(professionalApplyRequestSchema.parse(apply)).toBeTruthy();
    expect(professionalApplyResponseSchema.parse(apply)).toBeTruthy();
    expect(
      professionalApplyRequestSchema.safeParse({ ...apply, headline: {} })
        .success,
    ).toBe(false);
  });
  it("booking and counselling shapes", () => {
    expect(bookingSchema.parse(booking)).toBeTruthy();
    expect(bookingSchema.safeParse({ ...booking, status: "bad" }).success).toBe(
      false,
    );
    expect(
      bookingCreateRequestSchema.parse({
        professional_id: uid,
        start: booking.start,
      }),
    ).toBeTruthy();
    expect(
      bookingCreateResponseSchema.parse({
        id: uid,
        start: booking.start,
        session_type: "video",
        notes: "",
        status: "pending_payment",
        amount: "1500.00",
        next_step: { action: "payment", body: {} },
      }),
    ).toBeTruthy();
    expect(
      bookingCreateRequestSchema.safeParse({
        professional_id: uid,
        start: booking.start,
        session_type: "phone",
      }).success,
    ).toBe(false);
    expect(
      counsellingActionRequestSchema.parse({ action: "start" }),
    ).toBeTruthy();
    expect(
      counsellingSessionSchema.parse({
        booking: uid,
        meeting_url: "https://meet.jit.si/room",
        started_at: null,
        ended_at: null,
      }),
    ).toBeTruthy();
    expect(
      cancelResponseSchema.parse({ detail: "Booking cancelled." }),
    ).toBeTruthy();
  });
  it("payment request, both initiation variants and status", () => {
    expect(
      paymentInitiateRequestSchema.parse({
        booking_id: uid,
        provider: "esewa",
      }),
    ).toBeTruthy();
    expect(
      paymentInitiateSchema.parse({
        payment_id: uid,
        provider: "khalti",
        payment_url: "https://pay.example",
      }),
    ).toBeTruthy();
    expect(
      paymentInitiateSchema.parse({
        payment_id: uid,
        provider: "esewa",
        form_url: "https://pay.example",
        fields: { amount: "1" },
      }),
    ).toBeTruthy();
    expect(
      paymentInitiateSchema.safeParse({
        payment_id: uid,
        provider: "other",
        payment_url: "https://pay.example",
      }).success,
    ).toBe(false);
    expect(
      paymentSchema.parse({
        id: uid,
        booking: uid,
        provider: "khalti",
        amount: "1500.00",
        currency: "NPR",
        status: "initiated",
        transaction_uuid: uid,
        paid_at: null,
      }),
    ).toBeTruthy();
  });
  it("journal, crisis, pagination and DRF error", () => {
    expect(
      journalEntrySchema.parse({
        id: 1,
        content: "Entry",
        created_at: "2026-12-21T00:00:00Z",
        updated_at: "2026-12-21T00:00:00Z",
      }),
    ).toBeTruthy();
    expect(journalCreateRequestSchema.parse({ content: "Entry" })).toBeTruthy();
    expect(journalUpdateRequestSchema.parse({ mood: "good" })).toBeTruthy();
    expect(
      crisisResourceSchema.parse({
        id: 1,
        name: "Support",
        phone: "000-000-0000",
        alt_phone: "",
        description: "Example",
        region: "Nepal",
        is_24_7: true,
      }),
    ).toBeTruthy();
    expect(
      paginatedSchema(supportTopicSchema).parse({
        count: 1,
        next: null,
        previous: null,
        results: [{ id: 1, section: "relationship", title: "x", body: "y" }],
      }),
    ).toBeTruthy();
    expect(
      drfErrorSchema.parse({ email: ["This field is required."] }),
    ).toBeTruthy();
  });
});
