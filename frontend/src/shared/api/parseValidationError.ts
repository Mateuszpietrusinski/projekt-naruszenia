/**
 * Parser for FastAPI's validation-error envelope.
 *
 * Given an arbitrary HTTP 422 body, this function:
 *  1. Verifies it has the FastAPI `{ detail: [...] }` shape.
 *  2. For every entry, strips the leading `"body"` segment from `loc` (so
 *     `["body", "reporter_email"]` becomes the key `"reporter_email"`).
 *  3. Routes well-formed entries into `fieldErrors`; anything else into
 *     `generalErrors` so the page-level live region can surface it.
 *
 * Doctest:
 *   const out = parseValidationError({
 *     detail: [{ loc: ["body", "reporter_email"], msg: "Field required", type: "missing" }],
 *   });
 *   // out.fieldErrors === { reporter_email: "Field required" }
 *
 * Reused by future features (admin-panel) so it lives in `shared/api/`.
 */
import type { ValidationErrorEnvelope } from "./types";

export interface ParsedValidationError {
  /** `{ field_name: polish_message }` ready for RHF `setError`. */
  fieldErrors: Record<string, string>;
  /** Messages that could not be tied to a known field; rendered in live region. */
  generalErrors: string[];
}

/** Type guard for the FastAPI validation envelope shape. */
export function isValidationErrorEnvelope(
  candidate: unknown,
): candidate is ValidationErrorEnvelope {
  if (typeof candidate !== "object" || candidate === null) {
    return false;
  }
  const detail = (candidate as { detail?: unknown }).detail;
  if (!Array.isArray(detail)) {
    return false;
  }
  return detail.every((entry) => {
    if (typeof entry !== "object" || entry === null) {
      return false;
    }
    const { loc, msg } = entry as { loc?: unknown; msg?: unknown };
    return Array.isArray(loc) && typeof msg === "string";
  });
}

/**
 * Convert a FastAPI 422 envelope into RHF-shaped errors.
 *
 * Unknown body shapes (e.g. `{ detail: "rate_limit_exceeded" }`) yield an
 * empty result so the caller can fall back to a generic message.
 */
export function parseValidationError(body: unknown): ParsedValidationError {
  const fieldErrors: Record<string, string> = {};
  const generalErrors: string[] = [];

  if (!isValidationErrorEnvelope(body)) {
    return { fieldErrors, generalErrors };
  }

  for (const entry of body.detail) {
    const loc = entry.loc;
    // Drop the leading "body" / "query" / "path" segment FastAPI prepends.
    const fieldSegments = loc[0] === "body" ? loc.slice(1) : [...loc];
    const fieldName = fieldSegments
      .filter((segment) => typeof segment === "string")
      .join(".");

    if (fieldName.length > 0) {
      // Preserve the first message per field — later duplicates fall through
      // into the general bucket so they remain visible.
      if (fieldName in fieldErrors) {
        generalErrors.push(`${fieldName}: ${entry.msg}`);
      } else {
        fieldErrors[fieldName] = entry.msg;
      }
    } else {
      generalErrors.push(entry.msg);
    }
  }

  return { fieldErrors, generalErrors };
}
