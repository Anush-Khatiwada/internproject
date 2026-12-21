import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../endpoints/auth";
import { queryKeys } from "../queryKeys";
export const useRegister = () => useMutation({ mutationFn: api.register });
export const useLogin = () => useMutation({ mutationFn: api.login });
export const useRefresh = () => useMutation({ mutationFn: api.refresh });
export const useMe = () =>
  useQuery({ queryKey: queryKeys.me, queryFn: api.getMe });
export const useUpdateMe = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.updateMe,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.me }),
  });
};
