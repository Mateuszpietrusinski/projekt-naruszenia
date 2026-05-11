/**
 * Feature API wrapper for `GET /api/incidents` (slice-admin-review).
 *
 * Translates a typed `ListFilter` into the URL query string the backend
 * expects, calls `apiFetch`, and returns the typed pagination envelope.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

import { serialiseFilters, type ListFilter } from "../schemas/filterSchema";
import type { IncidentListResponse } from "../types";

/** Issue the list request. Returns the raw `ApiResult`. */
export async function listIncidents(
  filter: ListFilter,
): Promise<ApiResult<IncidentListResponse>> {
  const params = serialiseFilters(filter);
  return apiFetch<IncidentListResponse>(`/api/incidents?${params.toString()}`, {
    method: "GET",
  });
}
