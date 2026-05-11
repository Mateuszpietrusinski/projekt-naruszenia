/**
 * TanStack Query wrapper around `getIncident`.
 *
 * Cache key is `["incident", public_id]` so a PATCH mutation can invalidate
 * a specific incident without nuking the dashboard list.
 */
import { useQuery, type UseQueryResult } from "@tanstack/react-query";

import type { ApiError } from "@/shared/api/errors";

import { getIncident } from "../api/getIncident";
import type { IncidentDetail } from "../types";

export type IncidentQueryError = Error & { apiError?: ApiError };

function makeError(apiError: ApiError): IncidentQueryError {
  const err: IncidentQueryError = new Error(`incident-${apiError.kind}`);
  err.apiError = apiError;
  return err;
}

export function useIncident(
  publicId: string,
): UseQueryResult<IncidentDetail, IncidentQueryError> {
  return useQuery<IncidentDetail, IncidentQueryError>({
    queryKey: ["incident", publicId],
    queryFn: async () => {
      const result = await getIncident(publicId);
      if (!result.ok) {
        throw makeError(result.error);
      }
      return result.data;
    },
  });
}
