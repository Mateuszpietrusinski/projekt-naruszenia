/**
 * Feature API wrapper for `POST /api/auth/login` (slice-auth Scenario 1).
 *
 * Posts `{email, password}` with `credentials: "include"` so the backend's
 * `Set-Cookie: refresh_token` is captured by the browser. Returns the
 * 2xx body (access token + expiry) or the mapped `ApiError`.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

import type { LoginInput } from "../schemas/loginSchema";

/** 2xx body shape from `POST /api/auth/login`. */
export interface LoginSuccessBody {
  access_token: string;
  /** Token lifetime in seconds (~900). */
  expires_in: number;
}

/**
 * Issue the login request. Never throws — wrap `ApiResult` branching at
 * the call site.
 */
export async function loginRequest(
  input: LoginInput,
): Promise<ApiResult<LoginSuccessBody>> {
  return apiFetch<LoginSuccessBody>("/api/auth/login", {
    method: "POST",
    body: input,
    skipRefresh: true,
  });
}
