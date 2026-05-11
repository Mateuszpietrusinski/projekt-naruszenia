/**
 * Composed admin-auth hook.
 *
 * Exposes the small operation surface the UI needs:
 *   - `accessToken`     — read-only view of the in-memory token.
 *   - `isAuthenticated` — derived boolean.
 *   - `login(input)`    — POST to /api/auth/login, store access token,
 *                        return the success/failure ApiResult so the form
 *                        can surface inline errors.
 *   - `logout()`        — POST to /api/auth/logout, clear context, evict
 *                        the react-query cache (PRD-026).
 *   - `runSilentRefresh()` — one-shot probe used by `<AuthProvider>` on
 *                        mount (kept here so the API layer stays inside
 *                        the feature).
 *
 * The hook lives in `admin-auth/hooks/` because composing the API and
 * context calls is feature-internal. Cross-feature consumers go through
 * the feature barrel (`index.ts`).
 */
import { useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";

import { setLoggingOut, type ApiResult } from "@/shared/api/apiFetch";

import { loginRequest, type LoginSuccessBody } from "../api/login";
import { logoutRequest } from "../api/logout";
import { refreshRequest } from "../api/refresh";
import type { LoginInput } from "../schemas/loginSchema";
import { useAuthContext } from "../state/AuthContext";

export interface UseAuthResult {
  accessToken: string | null;
  isAuthenticated: boolean;
  login: (input: LoginInput) => Promise<ApiResult<LoginSuccessBody>>;
  logout: () => Promise<void>;
  runSilentRefresh: () => Promise<boolean>;
}

export function useAuth(): UseAuthResult {
  const ctx = useAuthContext();
  const queryClient = useQueryClient();

  const login = useCallback(
    async (input: LoginInput): Promise<ApiResult<LoginSuccessBody>> => {
      const result = await loginRequest(input);
      if (result.ok) {
        ctx.setAccessToken(result.data.access_token);
        ctx.setRefreshFailed(false);
      }
      return result;
    },
    [ctx],
  );

  const logout = useCallback(async (): Promise<void> => {
    // P1.10 / design.md §D7: arm the logout latch BEFORE the network call so
    // any in-flight 401 cannot trigger a transparent refresh that would
    // repopulate `accessToken` after we cleared the query cache.
    setLoggingOut(true);
    try {
      await logoutRequest();
      ctx.setAccessToken(null);
      ctx.setRefreshFailed(false);
      queryClient.clear();
    } finally {
      // Release the latch only after the cache has been cleared, so a fresh
      // `login(...)` immediately after is free to write a new access token.
      setLoggingOut(false);
    }
  }, [ctx, queryClient]);

  const runSilentRefresh = useCallback(async (): Promise<boolean> => {
    const result = await refreshRequest();
    if (result.ok) {
      ctx.setAccessToken(result.data.access_token);
      ctx.setRefreshFailed(false);
      return true;
    }
    ctx.setAccessToken(null);
    ctx.setRefreshFailed(true);
    return false;
  }, [ctx]);

  return {
    accessToken: ctx.accessToken,
    isAuthenticated: ctx.accessToken !== null,
    login,
    logout,
    runSilentRefresh,
  };
}
