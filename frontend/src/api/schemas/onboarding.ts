import { z } from "zod";
import { localizedTextSchema } from "./common";
export const primaryNeeds = [
  "relationship",
  "just_talk",
  "stress",
  "low_mood",
  "crisis",
  "not_sure",
] as const;
export const relationshipStatuses = [
  "",
  "single",
  "in_relationship",
  "married",
  "separated",
  "divorced",
  "complicated",
] as const;
export const budgets = ["free", "low_cost", "any"] as const;
export const onboardingQuestionsSchema = z.object({
  questions: z.array(
    z.object({
      id: z.string(),
      type: z.literal("single_choice"),
      question: localizedTextSchema,
      options: z.array(
        z.object({ value: z.string(), label: localizedTextSchema }),
      ),
    }),
  ),
});
export const onboardingSchema = z.object({
  primary_need: z.union([z.literal(""), z.enum(primaryNeeds)]),
  relationship_status: z.enum(relationshipStatuses),
  concerns: z.array(z.unknown()),
  preferred_professional_gender: z.string(),
  budget: z.enum(budgets),
  recommended_sections: z.array(z.string()),
});
export const onboardingUpdateRequestSchema = z.object({
  primary_need: z.enum(primaryNeeds).optional(),
  relationship_status: z.enum(relationshipStatuses).optional(),
  concerns: z.array(z.unknown()).optional(),
  preferred_professional_gender: z.enum(["any", "male", "female"]).optional(),
  budget: z.enum(budgets).optional(),
});
export type OnboardingQuestions = z.infer<typeof onboardingQuestionsSchema>;
export type Onboarding = z.infer<typeof onboardingSchema>;
export type OnboardingUpdateRequest = z.infer<
  typeof onboardingUpdateRequestSchema
>;
