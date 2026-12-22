import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../endpoints/content";
import { queryKeys } from "../queryKeys";
export const useSupportTopics = (params?: {
  section?: string;
  page?: number;
}) =>
  useQuery({
    queryKey: queryKeys.supportTopics(params),
    queryFn: () => api.listSupportTopics(params),
  });
export const useSupportTopic = (id: number) =>
  useQuery({
    queryKey: queryKeys.supportTopic(id),
    queryFn: () => api.getSupportTopic(id),
  });
export const useExercises = (params?: { category?: string; page?: number }) =>
  useQuery({
    queryKey: queryKeys.exercises(params),
    queryFn: () => api.listExercises(params),
  });
export const useExercise = (id: number) =>
  useQuery({
    queryKey: queryKeys.exercise(id),
    queryFn: () => api.getExercise(id),
  });
export const useTalkRequests = () =>
  useQuery({ queryKey: queryKeys.talkRequests, queryFn: api.listTalkRequests });
export const useCreateTalkRequest = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createTalkRequest,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.talkRequests }),
  });
};
export const useExerciseCompletions = () =>
  useQuery({
    queryKey: queryKeys.exerciseCompletions,
    queryFn: api.listExerciseCompletions,
  });
export const useCreateExerciseCompletion = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createExerciseCompletion,
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: queryKeys.exerciseCompletions }),
  });
};
