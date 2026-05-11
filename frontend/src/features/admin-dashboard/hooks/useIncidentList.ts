/**
 * TanStack Query wrapper around `listIncidents`.
 *
 * Cache key is `["incidents", filter]` so changing any filter triggers a
 * fresh fetch with stale-while-revalidate. The hook returns the loose
 * `useQuery` result so the component can branch on `isPending` /
 * `isError` / `data`.
 */
import { useQuery, type UseQueryResult } from "@tanstack/react-query";

import { listIncidents } from "../api/listIncidents";
import type { ListFilter } from "../schemas/filterSchema";
import type { IncidentListResponse } from "../types";

export function useIncidentList(
  filter: ListFilter,
): UseQueryResult<IncidentListResponse, Error> {
  return useQuery<IncidentListResponse, Error>({
    queryKey: ["incidents", filter],
    queryFn: async () => {
      const result = await listIncidents(filter);
      if (!result.ok) {
        throw new Error(`incident-list-${result.error.kind}`);
      }
      return result.data;
    },
  });
}
