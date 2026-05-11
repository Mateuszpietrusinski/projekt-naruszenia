/**
 * Feature API wrapper for `PATCH /api/incidents/{public_id}` (slice-admin-review
 * Scenarios 14-17 + P1.4 / design.md §D3). Sends a sparse body with whichever
 * fields the admin actually changed in the PATCH form.
 *
 * Optimistic-concurrency contract (P1.4): when `version` is provided, the
 * outgoing request carries header `If-Match: "<version>"`. On a stale
 * `version` the backend replies 409 with `{detail:"version_conflict",
 * current_version, current_state, submitted_state}`; the caller (the
 * `<IncidentPatchForm>`) opens a `<ConflictResolver>` picker so the admin
 * can choose server-or-mine per field.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

import type { IncidentDetail } from "../types";

/** Body shape sent to the backend. All fields optional (PATCH semantics). */
export interface PatchIncidentBody {
  status?: string;
  internal_note?: string;
  risk_level?: string;
  supervisory_authority_notified?: boolean;
  /** ISO date `YYYY-MM-DD`. */
  supervisory_notification_date?: string | null;
}

/** Optional knobs the form passes through to the wire layer. */
export interface PatchIncidentOptions {
  /**
   * Current `version` of the row, sourced from the GET response's ETag.
   * When supplied, sent as `If-Match: "<version>"` so the backend can
   * detect lost-update races (P1.4 / design.md §D3).
   */
  version?: number | null;
}

/** Issue the PATCH request. Never throws. */
export async function patchIncident(
  publicId: string,
  body: PatchIncidentBody,
  options: PatchIncidentOptions = {},
): Promise<ApiResult<IncidentDetail>> {
  const encoded = encodeURIComponent(publicId);
  const headers: Record<string, string> = {};
  if (typeof options.version === "number" && options.version >= 0) {
    headers["If-Match"] = `"${options.version}"`;
  }
  return apiFetch<IncidentDetail>(`/api/incidents/${encoded}`, {
    method: "PATCH",
    body,
    headers,
  });
}
