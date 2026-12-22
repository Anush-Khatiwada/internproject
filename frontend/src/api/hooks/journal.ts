import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../endpoints/journal";
import { queryKeys } from "../queryKeys";

export const useJournal = () =>
  useQuery({ queryKey: queryKeys.journal, queryFn: api.listJournal });
export const useJournalEntry = (id: number) =>
  useQuery({
    queryKey: queryKeys.journalEntry(id),
    queryFn: () => api.getJournalEntry(id),
    enabled: Number.isInteger(id),
  });
export const useCreateJournalEntry = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createJournalEntry,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.journal }),
  });
};
export const useUpdateJournalEntry = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, input }: { id: number; input: unknown }) =>
      api.updateJournalEntry(id, input),
    onSuccess: (entry) => {
      void qc.invalidateQueries({ queryKey: queryKeys.journal });
      void qc.invalidateQueries({ queryKey: queryKeys.journalEntry(entry.id) });
    },
  });
};
export const useDeleteJournalEntry = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.deleteJournalEntry,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.journal }),
  });
};
