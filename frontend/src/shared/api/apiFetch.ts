/* global fetch, Response, RequestInit, AbortSignal, FormData, Blob, Headers, BodyInit */
/**
 * Authenticated typed fetch wrapper for the admin panel (design.md §D3).
 *
 * Responsibilities:
 *  1. Add `Authorization: Bearer <access_token>` from the auth bridge
 *     whenever one is registered.
 *  2. Send `credentials: "include"` unconditionally so the backend's
 *     `HttpOnly` refresh cookie travels on every call (PRD-027).
 *  3. On HTTP 401 with body `{"detail":"token_expired"}`, transparently
 *     issue `POST /api/auth/refresh` exactly once, update the auth bridge
 *     with the new access token, and replay the original request.
 *  4. Concurrent 401s share a single in-flight refresh promise
 *     (re-entrancy guard).
 *  5. On a 401 from refresh itself OR a 401 from the replay, clear the
 *     auth state and emit the `redirect-to-login` event.
 *  6. Map every non-2xx into a tagged `ApiError` so callers don't grep
 *     status codes.
 *
 * This wrapper does NOT import React. The auth state is reached through
 * the `authBridge` singleton instead.
 *
 * Returns a discriminated union; never throws on HTTP failure. The only
 * throw paths are programmer errors (bad URL types).
 */
import {
  emitRedirectToLogin,
  getAccessToken,
  notifyRefreshFailed,
  setAccessToken,
} from "./authBridge";
import { mapResponseToError, type ApiError } from "./errors";

/** Discriminated success / failure union returned by `apiFetch`. */
export type ApiResult<T> =
  | { ok: true; status: number; data: T; headers: Headers }
  | { ok: false; error: ApiError };

/** Allowed request options (subset of `RequestInit`). */
export interface ApiFetchInit {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  /** JSON-serialisable body. Use `formData` for `multipart/form-data`. */
  body?: unknown;
  /** Raw FormData body (sent verbatim, no JSON encoding). */
  formData?: FormData;
  /** Additional headers. `Authorization` is appended automatically. */
  headers?: Record<string, string>;
  /** AbortSignal for cancellation. */
  signal?: AbortSignal;
  /**
   * Expected response body shape. Defaults to `"json"`.
   * `"blob"` is used by CSV / PDF download endpoints (design.md §D10).
   * `"none"` is used by 204 responses (logout).
   */
  responseType?: "json" | "blob" | "none";
  /**
   * When true, do NOT attempt a transparent refresh on 401. Used by the
   * refresh endpoint itself to break recursion.
   */
  skipRefresh?: boolean;
}

const REFRESH_ENDPOINT = "/api/auth/refresh";

/**
 * In-flight refresh promise so concurrent 401s share one network call.
 * Cleared once the refresh settles (success or failure).
 */
let inflightRefresh: Promise<boolean> | null = null;

/**
 * Logout latch (P1.10 / design.md §D7).
 *
 * While `true`, the transparent-refresh path in `apiFetch` is bypassed:
 *   - a 401 response does NOT trigger `POST /api/auth/refresh`,
 *   - any pending refresh's `setAccessToken` callback becomes a no-op,
 *   - the failing request resolves to `{ok:false, error:{kind:"unauthorized"}}`
 *     and emits `redirect-to-login` so the router can navigate.
 *
 * `useAuth.logout()` is the canonical caller: it flips the latch true
 * BEFORE awaiting `logoutRequest()`, then clears `queryClient`, then
 * flips it false. This closes the race where a 401 in flight at logout
 * time could refresh and repopulate the access token after
 * `queryClient.clear()` ran.
 */
let loggingOut = false;

/** Flip the logout latch. See module-level docstring above. */
export function setLoggingOut(value: boolean): void {
  loggingOut = value;
}

/** Read-only test helper for the latch. */
export function isLoggingOutForTests(): boolean {
  return loggingOut;
}

interface RawResponse {
  status: number;
  body: unknown;
  headers: Headers;
  rawText: string;
  rawBlob: Blob | null;
}

async function readResponse(
  response: Response,
  responseType: "json" | "blob" | "none",
): Promise<RawResponse> {
  if (responseType === "blob") {
    const blob = await response.blob();
    return {
      status: response.status,
      body: null,
      headers: response.headers,
      rawText: "",
      rawBlob: blob,
    };
  }
  if (responseType === "none") {
    return {
      status: response.status,
      body: null,
      headers: response.headers,
      rawText: "",
      rawBlob: null,
    };
  }
  const rawText = await response.text();
  let parsed: unknown = null;
  if (rawText.length > 0) {
    try {
      parsed = JSON.parse(rawText);
    } catch {
      parsed = rawText;
    }
  }
  return {
    status: response.status,
    body: parsed,
    headers: response.headers,
    rawText,
    rawBlob: null,
  };
}

/** Detect the `{"detail":"token_expired"}` body that triggers a refresh. */
function isTokenExpired(body: unknown): boolean {
  if (body && typeof body === "object" && "detail" in body) {
    return (body as { detail: unknown }).detail === "token_expired";
  }
  return false;
}

/** Execute one HTTP roundtrip (no refresh logic) and read the response. */
async function executeOnce(
  input: string,
  init: ApiFetchInit,
): Promise<RawResponse | { networkError: true }> {
  const method = init.method ?? "GET";
  const headers: Record<string, string> = { ...(init.headers ?? {}) };
  const token = getAccessToken();
  if (token !== null && !("Authorization" in headers)) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let body: BodyInit | undefined;
  if (init.formData) {
    body = init.formData;
  } else if (init.body !== undefined && method !== "GET") {
    headers["Content-Type"] = headers["Content-Type"] ?? "application/json";
    headers["Accept"] = headers["Accept"] ?? "application/json";
    body = JSON.stringify(init.body);
  } else {
    headers["Accept"] = headers["Accept"] ?? "application/json";
  }

  const fetchInit: RequestInit = {
    method,
    headers,
    credentials: "include",
  };
  if (body !== undefined) {
    fetchInit.body = body;
  }
  if (init.signal) {
    fetchInit.signal = init.signal;
  }

  let response: Response;
  try {
    response = await fetch(input, fetchInit);
  } catch {
    return { networkError: true };
  }

  return readResponse(response, init.responseType ?? "json");
}

/** Wire-level refresh roundtrip used by the transparent-refresh path. */
async function performRefresh(): Promise<boolean> {
  if (inflightRefresh !== null) {
    return inflightRefresh;
  }
  inflightRefresh = (async (): Promise<boolean> => {
    const raw = await executeOnce(REFRESH_ENDPOINT, {
      method: "POST",
      skipRefresh: true,
      responseType: "json",
    });
    if ("networkError" in raw) {
      return false;
    }
    if (raw.status >= 200 && raw.status < 300) {
      const body = raw.body;
      if (
        body &&
        typeof body === "object" &&
        "access_token" in body &&
        typeof (body as { access_token: unknown }).access_token === "string"
      ) {
        // P1.10: if logout fired while the refresh was in flight, do NOT
        // write the fresh token back to context — that's the race we close.
        if (loggingOut) {
          return false;
        }
        setAccessToken((body as { access_token: string }).access_token);
        return true;
      }
    }
    return false;
  })();
  try {
    return await inflightRefresh;
  } finally {
    inflightRefresh = null;
  }
}

/**
 * Public entry point used by every feature's API wrapper.
 *
 * Generic `T` is the JSON body shape for 2xx responses. For `responseType:
 * "blob"`, `T` is `Blob`. For `responseType: "none"` (e.g. 204), `T` is
 * `null`.
 */
export async function apiFetch<T>(
  input: string,
  init: ApiFetchInit = {},
): Promise<ApiResult<T>> {
  const responseType = init.responseType ?? "json";
  const first = await executeOnce(input, init);

  if ("networkError" in first) {
    return {
      ok: false,
      error: { kind: "network", status: 0 },
    };
  }

  // 2xx happy path.
  if (first.status >= 200 && first.status < 300) {
    if (responseType === "blob") {
      return {
        ok: true,
        status: first.status,
        data: (first.rawBlob ?? new Blob()) as unknown as T,
        headers: first.headers,
      };
    }
    if (responseType === "none") {
      return {
        ok: true,
        status: first.status,
        data: null as unknown as T,
        headers: first.headers,
      };
    }
    return {
      ok: true,
      status: first.status,
      data: first.body as T,
      headers: first.headers,
    };
  }

  // P1.10: while the logout latch is set, never replay a refreshed request.
  // The latch is owned by `useAuth.logout()` and is released only once
  // the cache has been cleared, so any 401 arriving in this window must
  // resolve as `unauthorized` and trigger the redirect listener.
  if (first.status === 401 && !init.skipRefresh && loggingOut) {
    emitRedirectToLogin();
    return {
      ok: false,
      error: mapResponseToError({
        status: 401,
        body: first.body,
        retryAfterHeader: first.headers.get("Retry-After"),
      }),
    };
  }

  // 401 token_expired → single transparent refresh attempt + replay.
  if (
    first.status === 401 &&
    !init.skipRefresh &&
    isTokenExpired(first.body)
  ) {
    const refreshed = await performRefresh();
    if (!refreshed) {
      notifyRefreshFailed();
      emitRedirectToLogin();
      return {
        ok: false,
        error: mapResponseToError({
          status: 401,
          body: first.body,
          retryAfterHeader: first.headers.get("Retry-After"),
        }),
      };
    }
    const replay = await executeOnce(input, init);
    if ("networkError" in replay) {
      return { ok: false, error: { kind: "network", status: 0 } };
    }
    if (replay.status >= 200 && replay.status < 300) {
      if (responseType === "blob") {
        return {
          ok: true,
          status: replay.status,
          data: (replay.rawBlob ?? new Blob()) as unknown as T,
          headers: replay.headers,
        };
      }
      if (responseType === "none") {
        return {
          ok: true,
          status: replay.status,
          data: null as unknown as T,
          headers: replay.headers,
        };
      }
      return {
        ok: true,
        status: replay.status,
        data: replay.body as T,
        headers: replay.headers,
      };
    }
    // Replay still failed; if 401 again, clear state.
    if (replay.status === 401) {
      notifyRefreshFailed();
      emitRedirectToLogin();
    }
    return {
      ok: false,
      error: mapResponseToError({
        status: replay.status,
        body: replay.body,
        retryAfterHeader: replay.headers.get("Retry-After"),
      }),
    };
  }

  // 401 for any reason other than token_expired → clear state and signal.
  if (first.status === 401 && !init.skipRefresh) {
    notifyRefreshFailed();
    emitRedirectToLogin();
  }

  return {
    ok: false,
    error: mapResponseToError({
      status: first.status,
      body: first.body,
      retryAfterHeader: first.headers.get("Retry-After"),
    }),
  };
}

/** Test helper: reset both refresh and logout latches between specs. */
export function resetApiFetchForTests(): void {
  inflightRefresh = null;
  loggingOut = false;
}
