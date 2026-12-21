import { useMutation, useQuery } from "@tanstack/react-query";
import * as api from "../endpoints/payments";
import { queryKeys } from "../queryKeys";
export const useInitiatePayment = () =>
  useMutation({ mutationFn: api.initiatePayment });
export const usePayment = (id: string) =>
  useQuery({
    queryKey: queryKeys.payment(id),
    queryFn: () => api.getPayment(id),
    enabled: Boolean(id),
    refetchInterval: (query) =>
      query.state.data?.status === "initiated" ? 3000 : false,
  });
