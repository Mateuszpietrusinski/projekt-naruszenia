/**
 * Feature API wrapper for `GET /api/incidents/{public_id}` (slice-admin-review
 * Scenario 12).
 *
 * P1.4 / design.md §D3: extracts the `ETag` response header — a quoted
 * integer like `"3"` — parses it into a number, and merges it into the
 * returned `IncidentDetail` as `version`. The PATCH form then sends that
 * value back as `If-Match` so the backend can detect lost-update races.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

import type { IncidentDetail } from "../types";

/**
 * Parse a header like `"3"` (or the unquoted `3`) into a positive integer.
 * Returns `null` when the header is missing or malformed.
 */
function parseEtag(headerValue: string | null): number | null {
  if (headerValue === null) {
    return null;
  }
  const stripped = headerValue.trim().replace(/^W\//u, "").replace(/^"|"$/gu, "");
  if (!/^\d+$/u.test(stripped)) {
    return null;
  }
  const parsed = Number.parseInt(stripped, 10);
  return Number.isSafeInteger(parsed) && parsed >= 0 ? parsed : null;
}

/** Issue the detail fetch. Never throws. */
export async function getIncident(
  publicId: string,
): Promise<ApiResult<IncidentDetail>> {
  const encoded = encodeURIComponent(publicId);
  const result = await apiFetch<IncidentDetail>(`/api/incidents/${encoded}`, {
    method: "GET",
  });
  if (!result.ok) {
    return result;
  }

  // The ETag header is the canonical source of `version`; only fall back to
  // the body's own `version` if the header is absent (transitional rollout).
  const etag = parseEtag(result.headers.get("ETag"));
  const bodyVersion =
    typeof result.data.version === "number" ? result.data.version : null;
  const version = etag ?? bodyVersion;

  if (version !== null) {
    return {
      ...result,
      data: { ...result.data, version },
    };
  }
  return result;
}
