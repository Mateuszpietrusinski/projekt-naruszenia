/* global Response, RequestInit */
/**
 * Tests for the shared `apiFetch` wrapper.
 *
 * Three branches matter:
 *  1. Refresh-once flow: first request 401 token_expired → POST /refresh
 *     resolves 200 → original request replays → 200.
 *  2. Refresh failure clears state and emits a `redirect-to-login` event.
 *  3. PRD-027 audit: after a mocked successful login, `localStorage` is
 *     empty AND `document.cookie` does not contain the literal
 *     `refresh_token` substring (the cookie is `HttpOnly`; the test
 *     verifies that the frontend never wrote anything to JS-accessible
 *     storage either).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  apiFetch,
  resetApiFetchForTests,
  setLoggingOut,
} from "../apiFetch";
import {
  onRedirectToLogin,
  registerAuthBridge,
  resetAuthBridgeForTests,
  setAccessToken as bridgeSetAccessToken,
} from "../authBridge";

interface BridgeState {
  token: string | null;
  refreshFailed: boolean;
}

function setupBridge(state: BridgeState): () => void {
  return registerAuthBridge({
    getAccessToken: () => state.token,
    setAccessToken: (next) => {
      state.token = next;
    },
    onRefreshFailed: () => {
      state.token = null;
      state.refreshFailed = true;
    },
  });
}

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("apiFetch", () => {
  beforeEach(() => {
    resetAuthBridgeForTests();
    resetApiFetchForTests();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("transparently refreshes the access token on 401 token_expired and replays the request", async () => {
    const state: BridgeState = { token: "stale-token", refreshFailed: false };
    setupBridge(state);

    const fetchSpy = vi
      .fn<(input: string, init: RequestInit) => Promise<Response>>()
      // 1: initial GET — token expired.
      .mockResolvedValueOnce(jsonResponse(401, { detail: "token_expired" }))
      // 2: POST /api/auth/refresh — yields fresh token.
      .mockResolvedValueOnce(
        jsonResponse(200, { access_token: "fresh-token", expires_in: 900 }),
      )
      // 3: replay of the original GET — success.
      .mockResolvedValueOnce(jsonResponse(200, { items: [], total: 0 }));
    vi.stubGlobal("fetch", fetchSpy);

    const result = await apiFetch<{ items: unknown[]; total: number }>(
      "/api/incidents",
    );

    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.data).toEqual({ items: [], total: 0 });
    }
    expect(fetchSpy).toHaveBeenCalledTimes(3);
    expect(state.token).toBe("fresh-token");

    // The replayed call must carry the fresh Authorization header.
    const replayCall = fetchSpy.mock.calls[2];
    expect(replayCall).toBeDefined();
    if (replayCall) {
      const init = replayCall[1] as RequestInit;
      const headers = init.headers as Record<string, string>;
      expect(headers["Authorization"]).toBe("Bearer fresh-token");
    }
  });

  it("emits redirect-to-login when the refresh attempt itself returns 401", async () => {
    const state: BridgeState = { token: "stale-token", refreshFailed: false };
    setupBridge(state);

    let redirectEmits = 0;
    const unsubscribe = onRedirectToLogin(() => {
      redirectEmits += 1;
    });

    const fetchSpy = vi
      .fn<(input: string, init: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(jsonResponse(401, { detail: "token_expired" }))
      .mockResolvedValueOnce(
        jsonResponse(401, { detail: "invalid_refresh_token" }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    const result = await apiFetch<unknown>("/api/incidents");

    expect(result.ok).toBe(false);
    expect(state.token).toBeNull();
    expect(state.refreshFailed).toBe(true);
    expect(redirectEmits).toBeGreaterThanOrEqual(1);
    unsubscribe();
  });

  it("P1.10 logout latch: a 401 arriving while the latch is set does NOT trigger refresh, resolves as unauthorized, and emits redirect-to-login", async () => {
    const state: BridgeState = { token: "stale-token", refreshFailed: false };
    setupBridge(state);

    let redirectEmits = 0;
    const unsubscribe = onRedirectToLogin(() => {
      redirectEmits += 1;
    });

    // Only ONE fetch call should happen — the original GET. The refresh
    // endpoint must NEVER be hit while the logout latch is set.
    const fetchSpy = vi
      .fn<(input: string, init: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(jsonResponse(401, { detail: "token_expired" }));
    vi.stubGlobal("fetch", fetchSpy);

    setLoggingOut(true);

    const result = await apiFetch<unknown>("/api/incidents");

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.error.kind).toBe("unauthorized");
    }
    // No refresh attempt, no replay — only the original request fired.
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const calls = fetchSpy.mock.calls as Array<[string, RequestInit?]>;
    expect(calls.some(([url]) => url === "/api/auth/refresh")).toBe(false);
    // Redirect-to-login was emitted so the router can navigate to /admin/login.
    expect(redirectEmits).toBeGreaterThanOrEqual(1);
    // Auth bridge token was NOT rewritten by a refresh that never ran.
    expect(state.token).toBe("stale-token");
    unsubscribe();
    setLoggingOut(false);
  });

  it("PRD-027 audit: localStorage stays empty and document.cookie carries no refresh_token literal after a successful login", async () => {
    // Start from a clean slate.
    window.localStorage.clear();
    window.sessionStorage.clear();
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);

    const fetchSpy = vi
      .fn<(input: string, init: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(
        jsonResponse(200, { access_token: "in-memory-jwt", expires_in: 900 }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    const state: BridgeState = { token: null, refreshFailed: false };
    setupBridge(state);

    const result = await apiFetch<{
      access_token: string;
      expires_in: number;
    }>("/api/auth/login", {
      method: "POST",
      body: { email: "dpo@example.com", password: "Sup3rS3cret!" },
      skipRefresh: true,
    });

    expect(result.ok).toBe(true);
    if (result.ok) {
      // Even though the bridge writer is exposed, this test deliberately
      // doesn't write the access token into context — the audit checks
      // what *the frontend* would do if asked, not what the form does.
      bridgeSetAccessToken(result.data.access_token);
    }

    // PRD-027: no JS-accessible storage was touched.
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
    expect(document.cookie).not.toContain("refresh_token");
  });
});
