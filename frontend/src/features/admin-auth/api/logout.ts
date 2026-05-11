/**
 * Feature API wrapper for `POST /api/auth/logout` (slice-auth Scenario 8).
 *
 * Sends `credentials: "include"` so the backend can revoke the matching
 * refresh-token row. The endpoint is idempotent (Scenario 9). The
 * response body is empty (HTTP 204).
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

/** Issue the logout request. Returns success even for HTTP 204. */
export async function logoutRequest(): Promise<ApiResult<null>> {
  return apiFetch<null>("/api/auth/logout", {
    method: "POST",
    responseType: "none",
    skipRefresh: true,
  });
}
