import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";
import { server } from "./server";
import { resetDb } from "./db";
import { settleMockPayment } from "./advanced";
import * as auth from "../api/endpoints/auth";
import * as onboarding from "../api/endpoints/onboarding";
import * as content from "../api/endpoints/content";
import * as crisis from "../api/endpoints/crisis";
import * as professionals from "../api/endpoints/professionals";
import * as booking from "../api/endpoints/booking";
import * as payments from "../api/endpoints/payments";
import * as journal from "../api/endpoints/journal";
import { setAccessToken } from "../auth/token";
import { setLanguage } from "../lib/language";

beforeAll(() => server.listen({ onUnhandledFrame: "bypass" }));
afterEach(() => {
  server.resetHandlers();
  resetDb();
  setAccessToken(null);
  setLanguage("en");
});
afterAll(() => server.close());
const uid = "c78c3f56-62a8-4a36-8f38-cf482178a501";
async function token(email = "demo.user@example.com") {
  const pair = await auth.login({ email, password: "Demo@12345" });
  setAccessToken(pair.access);
  return pair;
}
async function availableSlot(id: string) {
  for (let d = 1; d < 20; d++) {
    const date = new Date(Date.now() + d * 86400000).toISOString().slice(0, 10);
    const slots = await professionals.getSlots(id, date);
    if (slots.slots.length) return slots.slots[0]!;
  }
  throw new Error("No future slot");
}

describe("all mocked endpoints return contract-validated shapes", () => {
  it("covers auth endpoints", async () => {
    const registered = await auth.register({
      email: "fresh-contract@example.com",
      password: "Fresh@12345",
    });
    expect(registered.email).toBe("fresh-contract@example.com");
    const pair = await auth.login({
      email: "demo.user@example.com",
      password: "Demo@12345",
    });
    await auth.refresh({ refresh: pair.refresh });
    setAccessToken(pair.access);
    expect((await auth.getMe()).id).toBe(uid);
    expect(
      (await auth.updateMe({ preferred_language: "ne" })).preferred_language,
    ).toBe("ne");
  });
  it("covers onboarding endpoints", async () => {
    await token();
    expect((await onboarding.getOnboardingQuestions()).questions).toHaveLength(
      4,
    );
    expect((await onboarding.getOnboarding()).primary_need).toBe("");
    expect(
      (await onboarding.updateOnboarding({ primary_need: "stress" }))
        .primary_need,
    ).toBe("stress");
  });
  it("covers content and crisis endpoints", async () => {
    setLanguage("ne");
    const topics = await content.listSupportTopics({ section: "relationship" });
    expect(topics.results.length).toBeGreaterThan(0);
    await content.getSupportTopic(topics.results[0]!.id);
    const exercises = await content.listExercises({ category: "trust" });
    await content.getExercise(exercises.results[0]!.id);
    await token();
    await content.createTalkRequest({ message: "A sample request" });
    await content.listTalkRequests();
    await content.createExerciseCompletion({
      exercise: exercises.results[0]!.id,
    });
    await content.listExerciseCompletions();
    expect(await crisis.getCrisisResources()).toHaveLength(1);
  });
  it("covers professional directory, detail, slots and application", async () => {
    const page = await professionals.listProfessionals({ page: 1 });
    const pro = page.results[0]!;
    await professionals.getProfessional(pro.id);
    await availableSlot(pro.id);
    await token();
    await auth.register({
      email: "apply-contract@example.com",
      password: "Fresh@12345",
    });
    const pair = await auth.login({
      email: "apply-contract@example.com",
      password: "Fresh@12345",
    });
    setAccessToken(pair.access);
    const result = await professionals.applyAsProfessional({
      display_name: "Contract Applicant",
      headline: { en: "Support" },
      bio: { en: "A profile" },
      specialities: [1],
      languages: ["en"],
      years_experience: 2,
      license_number: "",
      session_rate: "1000.00",
      session_types: ["video"],
      offers_free_intro: false,
    });
    expect(result.display_name).toBe("Contract Applicant");
  });
  it("covers booking, counselling, both payment variants and payment status", async () => {
    await token();
    const pro = (await professionals.listProfessionals({ page: 1 }))
      .results[0]!;
    const start = await availableSlot(pro.id);
    const created = await booking.createBooking({
      professional_id: pro.id,
      start,
    });
    const page = await booking.listMyBookings();
    expect(page.results.length).toBe(1);
    const kh = await payments.initiatePayment({
      booking_id: created.id,
      provider: "khalti",
    });
    const es = await payments.initiatePayment({
      booking_id: created.id,
      provider: "esewa",
    });
    expect(es.provider).toBe("esewa");
    const payment = await payments.getPayment(kh.payment_id);
    expect(payment.status).toBe("initiated");
    settleMockPayment(kh.payment_id, true);
    await booking.getCounselling(created.id);
    await booking.changeCounselling(created.id, { action: "start" });
    await booking.changeCounselling(created.id, { action: "end" });
    const pending = await booking.createBooking({
      professional_id: pro.id,
      start: await availableSlot(pro.id),
    });
    await booking.cancelBooking(pending.id);
    expect(await booking.listMyBookings()).toBeTruthy();
    await auth.login({ email: "demo.pro@example.com", password: "Demo@12345" });
    const proToken = (
      await auth.login({
        email: "demo.pro@example.com",
        password: "Demo@12345",
      })
    ).access;
    setAccessToken(proToken);
    expect(await booking.listProfessionalBookings()).toBeTruthy();
  });
  it("covers journal list, detail, create, update, delete", async () => {
    await token();
    const item = await journal.createJournalEntry({
      content: "Sample reflection",
      mood: "good",
    });
    expect((await journal.listJournal()).results).toHaveLength(1);
    await journal.getJournalEntry(item.id);
    await journal.updateJournalEntry(item.id, {
      content: "Updated reflection",
    });
    await journal.deleteJournalEntry(item.id);
  });
});
