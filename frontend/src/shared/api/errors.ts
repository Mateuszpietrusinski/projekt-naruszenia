/**
 * Tagged `ApiError` union and a `mapResponseToError` helper consumed by the
 * authenticated `apiFetch` wrapper (design.md §D3).
 *
 * Callers branch on `error.kind` instead of stringifying-and-greping HTTP
 * status codes. The union covers every status the admin-panel features can
 * surface end-to-end:
 *   - `validation`     — HTTP 422 with FastAPI `{ detail: [...] }`.
 *   - `unauthorized`   — HTTP 401 after refresh has already been tried.
 *   - `forbidden`      — HTTP 403 (e.g. account_inactive).
 *   - `not_found`      — HTTP 404.
 *   - `conflict`       — HTTP 409 (e.g. attachment count limit).
 *   - `payload_too_large` — HTTP 413 (attachment > 10 MB).
 *   - `unsupported_media_type` — HTTP 415 (attachment wrong MIME).
 *   - `rate_limited`   — HTTP 429 with `Retry-After`.
 *   - `server_error`   — HTTP 5xx.
 *   - `network`        — fetch threw or status was 0.
 */
import { parseValidationError, type ParsedValidationError } from "./parseValidationError";

export type ApiError =
  | {
      kind: "validation";
      status: 422;
      fieldErrors: ParsedValidationError["fieldErrors"];
      generalErrors: ParsedValidationError["generalErrors"];
      body: unknown;
    }
  | { kind: "unauthorized"; status: 401; detail: string | null; body: unknown }
  | { kind: "forbidden"; status: 403; detail: string | null; body: unknown }
  | { kind: "not_found"; status: 404; body: unknown }
  | {
      /**
       * P1.4 optimistic-concurrency conflict (design.md §D3).
       *
       * Backend returns 409 with `{detail:"version_conflict", current_version,
       * current_state, submitted_state}` when the `If-Match` header does not
       * match the row's current `version`. The frontend `<ConflictResolver>`
       * surfaces a per-field picker so the admin can keep server values or
       * re-apply their own.
       */
      kind: "version_conflict";
      status: 409;
      currentVersion: number;
      currentState: Record<string, unknown>;
      submittedState: Record<string, unknown>;
      body: unknown;
    }
  | { kind: "conflict"; status: 409; detail: string | null; body: unknown }
  | { kind: "payload_too_large"; status: 413; detail: string | null; body: unknown }
  | { kind: "unsupported_media_type"; status: 415; detail: string | null; body: unknown }
  | {
      kind: "rate_limited";
      status: 429;
      retryAfterSeconds: number | null;
      body: unknown;
    }
  | { kind: "server_error"; status: number; body: unknown }
  | { kind: "network"; status: 0 };

/** Pull the `detail` string from a FastAPI error envelope, if shaped that way. */
function readDetail(body: unknown): string | null {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") {
      return detail;
    }
  }
  return null;
}

/**
 * Map a non-2xx `Response` (already parsed into status + body) to an
 * `ApiError`. The wrapper consumes this so callers don't repeat the switch.
 */
export function mapResponseToError(args: {
  status: number;
  body: unknown;
  retryAfterHeader: string | null;
}): ApiError {
  const { status, body, retryAfterHeader } = args;

  if (status === 422) {
    const parsed = parseValidationError(body);
    return {
      kind: "validation",
      status: 422,
      fieldErrors: parsed.fieldErrors,
      generalErrors: parsed.generalErrors,
      body,
    };
  }

  if (status === 401) {
    return { kind: "unauthorized", status: 401, detail: readDetail(body), body };
  }
  if (status === 403) {
    return { kind: "forbidden", status: 403, detail: readDetail(body), body };
  }
  if (status === 404) {
    return { kind: "not_found", status: 404, body };
  }
  if (status === 409) {
    // P1.4: tag the optimistic-concurrency variant so callers can route the
    // diff envelope to the conflict-resolution surface without re-parsing.
    if (
      body !== null &&
      typeof body === "object" &&
      readDetail(body) === "version_conflict"
    ) {
      const envelope = body as {
        current_version?: unknown;
        current_state?: unknown;
        submitted_state?: unknown;
      };
      const currentVersion =
        typeof envelope.current_version === "number"
          ? envelope.current_version
          : 0;
      const currentState =
        envelope.current_state !== null &&
        typeof envelope.current_state === "object"
          ? (envelope.current_state as Record<string, unknown>)
          : {};
      const submittedState =
        envelope.submitted_state !== null &&
        typeof envelope.submitted_state === "object"
          ? (envelope.submitted_state as Record<string, unknown>)
          : {};
      return {
        kind: "version_conflict",
        status: 409,
        currentVersion,
        currentState,
        submittedState,
        body,
      };
    }
    return { kind: "conflict", status: 409, detail: readDetail(body), body };
  }
  if (status === 413) {
    return {
      kind: "payload_too_large",
      status: 413,
      detail: readDetail(body),
      body,
    };
  }
  if (status === 415) {
    return {
      kind: "unsupported_media_type",
      status: 415,
      detail: readDetail(body),
      body,
    };
  }
  if (status === 429) {
    const parsed = retryAfterHeader && /^\d+$/u.test(retryAfterHeader.trim())
      ? Number.parseInt(retryAfterHeader, 10)
      : null;
    return { kind: "rate_limited", status: 429, retryAfterSeconds: parsed, body };
  }
  if (status === 0) {
    return { kind: "network", status: 0 };
  }
  return { kind: "server_error", status, body };
}
