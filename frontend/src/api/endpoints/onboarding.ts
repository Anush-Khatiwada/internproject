import { apiFetch } from "../client";
import { parse } from "../parse";
import {
  onboardingQuestionsSchema,
  onboardingSchema,
  onboardingUpdateRequestSchema,
} from "../schemas/onboarding";
export async function getOnboardingQuestions() {
  return parse(
    onboardingQuestionsSchema,
    await apiFetch("/onboarding/questions/"),
    "onboarding questions",
  );
}
export async function getOnboarding() {
  return parse(onboardingSchema, await apiFetch("/onboarding/"), "onboarding");
}
export async function updateOnboarding(input: unknown) {
  return parse(
    onboardingSchema,
    await apiFetch("/onboarding/", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(onboardingUpdateRequestSchema.parse(input)),
    }),
    "onboarding update",
  );
}
