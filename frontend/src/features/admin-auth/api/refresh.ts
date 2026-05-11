/**
 * Feature API wrapper for `POST /api/auth/refresh` (slice-auth Scenario 5).
 *
 * The transparent refresh inside `apiFetch` calls the endpoint directly;
 * this wrapper exists for the explicit silent-refresh probe issued by
 * `<AuthProvider>` on mount. Sends `credentials: "include"`.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

/** 2xx body shape from `POST /api/auth/refresh`. */
export interface RefreshSuccessBody {
  access_token: string;
  expires_in: number;
}

/** Issue the silent refresh probe. Never throws. */
export async function refreshRequest(): Promise<ApiResult<RefreshSuccessBody>> {
  return apiFetch<RefreshSuccessBody>("/api/auth/refresh", {
    method: "POST",
    skipRefresh: true,
  });
}
