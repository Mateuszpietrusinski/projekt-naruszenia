/**
 * Shared HTTP types for the feature API wrappers.
 *
 * - `HttpResult<T>` is the discriminated union returned by `httpJson`.
 *   Features post-process it into their domain-shaped failures. Documented
 *   in `openspec/changes/frontend-public-form/design.md` §D5.
 * - `ValidationErrorEnvelope` is the FastAPI default validation error body
 *   used by the backend `incident-intake` slice (and every other slice
 *   built on FastAPI). `parseValidationError` consumes it.
 */

/**
 * Discriminated union returned by the typed fetch wrapper.
 *
 * `ok: true` carries the JSON-decoded body typed as `T`. `ok: false` carries
 * the raw status (or 0 for network errors), the raw decoded body (or null
 * if the body could not be parsed) and — when the server returns HTTP 429 —
 * the integer `Retry-After` header.
 */
export type HttpResult<T> =
  | { ok: true; status: number; data: T }
  | {
      ok: false;
      status: number;
      body: unknown;
      retryAfterSeconds?: number;
    };

/** One entry from FastAPI's `detail` list. */
export interface ValidationErrorItem {
  /** Path to the offending field, e.g. `["body", "reporter_email"]`. */
  loc: ReadonlyArray<string | number>;
  /** Polish human-readable error message from the backend. */
  msg: string;
  /** Pydantic error code, e.g. `"missing"`, `"value_error"`. */
  type: string;
}

/** Shape of an HTTP 422 body from FastAPI's default validator. */
export interface ValidationErrorEnvelope {
  detail: ReadonlyArray<ValidationErrorItem>;
}
