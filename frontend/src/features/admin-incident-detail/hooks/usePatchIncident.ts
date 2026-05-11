/**
 * TanStack mutation hook wrapping `patchIncident`.
 *
 * On success it invalidates `["incident", publicId]` and `["audit", publicId]`
 * so the detail render and the audit timeline reflect the new state
 * immediately (spec scenarios 14 / 15 / 16).
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { UseMutationResult } from "@tanstack/react-query";

import type { ApiError } from "@/shared/api/errors";

import {
  patchIncident,
  type PatchIncidentBody,
} from "../api/patchIncident";
import type { IncidentDetail } from "../types";

export type PatchIncidentError = Error & { apiError?: ApiError };

/**
 * Mutation variables: the sparse PATCH body plus the row's current
 * optimistic-concurrency `version`. The version is threaded into the
 * `If-Match` header by the API wrapper (P1.4 / design.md §D3).
 */
export interface PatchIncidentVariables {
  body: PatchIncidentBody;
  version: number | null;
}

export function usePatchIncident(
  publicId: string,
): UseMutationResult<IncidentDetail, PatchIncidentError, PatchIncidentVariables> {
  const queryClient = useQueryClient();

  return useMutation<IncidentDetail, PatchIncidentError, PatchIncidentVariables>({
    mutationFn: async ({ body, version }) => {
      const result = await patchIncident(publicId, body, { version });
      if (!result.ok) {
        const error: PatchIncidentError = new Error(
          `patch-${result.error.kind}`,
        );
        error.apiError = result.error;
        throw error;
      }
      return result.data;
    },
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["incident", publicId] }),
        queryClient.invalidateQueries({ queryKey: ["audit", publicId] }),
        queryClient.invalidateQueries({ queryKey: ["incidents"] }),
      ]);
    },
  });
}
