export const queryKeys = {
  me: ["me"] as const,
  onboarding: ["onboarding"] as const,
  onboardingQuestions: ["onboarding", "questions"] as const,
  supportTopics: (params?: object) => ["support-topics", params ?? {}] as const,
  supportTopic: (id: number) => ["support-topics", id] as const,
  exercises: (params?: object) => ["exercises", params ?? {}] as const,
  exercise: (id: number) => ["exercises", id] as const,
  talkRequests: ["talk-requests"] as const,
  exerciseCompletions: ["exercise-completions"] as const,
  crisisResources: ["crisis-resources"] as const,
};
