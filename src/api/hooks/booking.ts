import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../endpoints/booking";
import { queryKeys } from "../queryKeys";
export const useMyBookings = () =>
  useQuery({ queryKey: queryKeys.bookings, queryFn: api.listMyBookings });
export const useProfessionalBookings = () =>
  useQuery({
    queryKey: queryKeys.professionalBookings,
    queryFn: api.listProfessionalBookings,
  });
export const useCreateBooking = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createBooking,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.bookings }),
  });
};
export const useCancelBooking = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.cancelBooking,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.bookings }),
  });
};
export const useCounselling = (id: string) =>
  useQuery({
    queryKey: queryKeys.counselling(id),
    queryFn: () => api.getCounselling(id),
    enabled: Boolean(id),
  });
export const useChangeCounselling = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, action }: { id: string; action: "start" | "end" }) =>
      api.changeCounselling(id, { action }),
    onSuccess: (_, variables) => {
      void qc.invalidateQueries({
        queryKey: queryKeys.counselling(variables.id),
      });
      void qc.invalidateQueries({ queryKey: queryKeys.bookings });
    },
  });
};
