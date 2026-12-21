import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "../queryKeys";
import { getCrisisResources } from "../endpoints/crisis";
export const useCrisisResources = () =>
  useQuery({
    queryKey: queryKeys.crisisResources,
    queryFn: getCrisisResources,
  });
