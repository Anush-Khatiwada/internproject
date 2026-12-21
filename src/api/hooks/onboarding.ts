import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../endpoints/onboarding";
import { queryKeys } from "../queryKeys";
export const useOnboardingQuestions = () =>
  useQuery({
    queryKey: queryKeys.onboardingQuestions,
    queryFn: api.getOnboardingQuestions,
  });
export const useOnboarding = () =>
  useQuery({ queryKey: queryKeys.onboarding, queryFn: api.getOnboarding });
export const useUpdateOnboarding = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.updateOnboarding,
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: queryKeys.me });
      void qc.invalidateQueries({ queryKey: queryKeys.onboarding });
    },
  });
};
