import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import * as api from "../endpoints/professionals";
import { queryKeys } from "../queryKeys";
export function useProfessionals(
  params: { search?: string; speciality?: string; language?: string } = {},
) {
  const { search = "", speciality, language } = params;
  return useInfiniteQuery({
    queryKey: queryKeys.professionals({ search, speciality, language }),
    initialPageParam: 1,
    queryFn: ({ pageParam }) =>
      api.listProfessionals({ page: pageParam, speciality, language }),
    getNextPageParam: (last) =>
      last.next
        ? Number(new URL(last.next).searchParams.get("page")) || undefined
        : undefined,
    select: (data) => ({
      ...data,
      pages: data.pages.map((page) => ({
        ...page,
        results: api.filterProfessionals(page.results, search),
      })),
    }),
  });
}
export const useProfessional = (id: string) =>
  useQuery({
    queryKey: queryKeys.professional(id),
    queryFn: () => api.getProfessional(id),
    enabled: Boolean(id),
  });
export const useSlots = (professionalId: string, date: string) =>
  useQuery({
    queryKey: queryKeys.slots(professionalId, date),
    queryFn: () => api.getSlots(professionalId, date),
    enabled: Boolean(professionalId && date),
  });
export const useProfessionalApply = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.applyAsProfessional,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.me }),
  });
};
