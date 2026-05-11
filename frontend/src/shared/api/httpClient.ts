/* global fetch, Response, RequestInit, AbortSignal */
/**
 * Typed fetch wrapper used by every feature's API client.
 *
 * Centralises three concerns so feature code never sees `fetch`:
 *  1. JSON body encoding / decoding with `Content-Type: application/json`.
 *  2. Discrimination of 2xx vs non-2xx into a `HttpResult<T>` (design.md §D5).
 *  3. Reading the integer `Retry-After` header on HTTP 429 so the UI can
 *     surface the cooldown in Polish (PRD-017, PRD-GAP-FE-03).
 *
 * Network failures (DNS, offline, fetch throws) map to `{ ok: false,
 * status: 0, body: null }` — features then render the generic
 * "wystąpił błąd serwera" hint described in PRD-001's failure path.
 *
 * @see openspec/changes/frontend-public-form/design.md §D5
 */
import type { HttpResult } from "./types";

/** Allowed request options for the typed client (a thin subset of RequestInit). */
export interface HttpJsonInit {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  /** JSON-serialisable body. Omitted for GET. */
  body?: unknown;
  /** Additional headers; `Content-Type: application/json` is added automatically. */
  headers?: Record<string, string>;
  /** Pass-through `AbortSignal` so callers can cancel in-flight requests. */
  signal?: AbortSignal;
}

/**
 * Issue an HTTP request, expecting a JSON body in the response.
 *
 * Returns a discriminated union — never throws on non-2xx; the only `throw`
 * paths are programmer errors (bad URL types). Network failures resolve to
 * `{ ok: false, status: 0, body: null }`.
 */
export async function httpJson<T>(
  url: string,
  init: HttpJsonInit = {},
): Promise<HttpResult<T>> {
  const method = init.method ?? "GET";
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(init.headers ?? {}),
  };
  let bodyText: string | undefined;
  if (init.body !== undefined && method !== "GET") {
    headers["Content-Type"] = "application/json";
    bodyText = JSON.stringify(init.body);
  }

  let response: Response;
  try {
    const fetchInit: RequestInit = { method, headers };
    if (bodyText !== undefined) {
      fetchInit.body = bodyText;
    }
    if (init.signal) {
      fetchInit.signal = init.signal;
    }
    response = await fetch(url, fetchInit);
  } catch {
    return { ok: false, status: 0, body: null };
  }

  // Read the body once; tolerate empty bodies (e.g. 204).
  let parsedBody: unknown = null;
  const rawText = await response.text();
  if (rawText.length > 0) {
    try {
      parsedBody = JSON.parse(rawText);
    } catch {
      parsedBody = rawText;
    }
  }

  if (response.ok) {
    return { ok: true, status: response.status, data: parsedBody as T };
  }

  const retryAfterHeader = response.headers.get("Retry-After");
  const retryAfterSeconds =
    retryAfterHeader !== null && /^\d+$/u.test(retryAfterHeader.trim())
      ? Number.parseInt(retryAfterHeader, 10)
      : undefined;

  return retryAfterSeconds === undefined
    ? { ok: false, status: response.status, body: parsedBody }
    : {
        ok: false,
        status: response.status,
        body: parsedBody,
        retryAfterSeconds,
      };
}
