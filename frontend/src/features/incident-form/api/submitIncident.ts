/**
 * Feature API wrapper for `POST /api/incidents`.
 *
 * Translates a validated `IncidentReportInput` into the wire payload the
 * backend `incident-intake` slice expects, then maps the HTTP response into
 * a `SubmitIncidentResult` discriminated union. The mutation hook
 * `useSubmitIncident` consumes this function via TanStack Query.
 *
 * Wire-level cleanup performed here:
 *  - When `reporter_anonymous === true`, the four identity fields are
 *    stripped (PRD-002, PRD-032 anti-leak — backend rejects them as a
 *    consistency check, but we also enforce it client-side).
 *  - When `org_has_dpo === true`, the controller-contact fields are stripped;
 *    when `false`, the DPO fields are stripped (PRD-034).
 *  - When `breach_cause !== "OTHER"`, `breach_cause_detail` is stripped (PRD-030).
 *  - When `subjects_notified === true`, `subjects_notification_reason` is stripped (PRD-031).
 *  - When `supervisory_authority_notified === false`, the date is stripped (PRD-033).
 *  - Empty-string optional values are converted to `undefined` (omitted from
 *    JSON) so the backend Pydantic optional types accept them.
 */
import { parseValidationError } from "@/shared/api/parseValidationError";
import { httpJson } from "@/shared/api/httpClient";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";

import type {
  SubmitIncidentFailure,
  SubmitIncidentResult,
  SubmitIncidentSuccess,
} from "./types";

/** Endpoint path; relative so the Vite dev-proxy in `vite.config.ts` works. */
const INCIDENTS_ENDPOINT = "/api/incidents";

/** Default Polish copy for 500 / network failure paths. */
const GENERIC_SERVER_ERROR =
  "Wystąpił błąd serwera. Spróbuj ponownie za chwilę.";
const NETWORK_ERROR =
  "Nie udało się połączyć z serwerem. Sprawdź połączenie i spróbuj ponownie.";
const RATE_LIMIT_FALLBACK_TEXT =
  "Zbyt wiele prób. Spróbuj ponownie za chwilę.";

/**
 * Build the JSON payload from RHF's raw form values.
 *
 * Conditional stripping mirrors backend conditional-required rules so the
 * wire body never carries fields that the backend would reject anyway.
 */
export function buildPayload(input: IncidentReportInput): Record<string, unknown> {
  const next: Record<string, unknown> = { ...input };

  if (input.reporter_anonymous) {
    delete next["reporter_first_name"];
    delete next["reporter_last_name"];
    delete next["reporter_email"];
    delete next["reporter_phone"];
    delete next["reporter_role"];
  }

  if (input.org_has_dpo) {
    delete next["controller_contact_name"];
    delete next["controller_contact_email"];
  } else {
    delete next["dpo_name"];
    delete next["dpo_email"];
    delete next["dpo_phone"];
  }

  if (input.breach_cause !== "OTHER") {
    delete next["breach_cause_detail"];
  }

  if (input.subjects_notified) {
    delete next["subjects_notification_reason"];
  }

  if (!input.supervisory_authority_notified) {
    delete next["supervisory_notification_date"];
  }

  // Strip empty optional strings — backend Pydantic optional fields reject
  // empty strings on regex/email validators, and `extra="forbid"` does not
  // mind absent keys.
  for (const key of Object.keys(next)) {
    const value = next[key];
    if (value === "" || value === undefined || value === null) {
      delete next[key];
    }
  }

  return next;
}

/** Compose an error payload uniformly so all failure branches look the same. */
function makeFailure(args: {
  status: number;
  fieldErrors?: Record<string, string>;
  generalError?: string;
  retryAfterSeconds?: number;
}): SubmitIncidentFailure {
  const failure: SubmitIncidentFailure = {
    ok: false,
    status: args.status,
    fieldErrors: args.fieldErrors ?? {},
  };
  if (args.generalError !== undefined) {
    failure.generalError = args.generalError;
  }
  if (args.retryAfterSeconds !== undefined) {
    failure.retryAfterSeconds = args.retryAfterSeconds;
  }
  return failure;
}

/**
 * Submit a validated breach-report form.
 *
 * Returns a discriminated union — never throws. Used by `useSubmitIncident`.
 */
export async function submitIncident(
  input: IncidentReportInput,
): Promise<SubmitIncidentResult> {
  const payload = buildPayload(input);
  const result = await httpJson<SubmitIncidentSuccess>(INCIDENTS_ENDPOINT, {
    method: "POST",
    body: payload,
  });

  if (result.ok) {
    return {
      ok: true,
      public_id: result.data.public_id,
      status: "SUBMITTED",
      computed_risk_level: result.data.computed_risk_level,
    };
  }

  if (result.status === 422) {
    const parsed = parseValidationError(result.body);
    const args: Parameters<typeof makeFailure>[0] = {
      status: 422,
      fieldErrors: parsed.fieldErrors,
    };
    if (parsed.generalErrors.length > 0) {
      args.generalError = parsed.generalErrors.join(" ");
    }
    return makeFailure(args);
  }

  if (result.status === 429) {
    const seconds = result.retryAfterSeconds;
    const args: Parameters<typeof makeFailure>[0] = {
      status: 429,
      generalError:
        seconds === undefined
          ? RATE_LIMIT_FALLBACK_TEXT
          : `Zbyt wiele prób. Spróbuj ponownie za ${seconds} sekund.`,
    };
    if (seconds !== undefined) {
      args.retryAfterSeconds = seconds;
    }
    return makeFailure(args);
  }

  if (result.status === 0) {
    return makeFailure({ status: 0, generalError: NETWORK_ERROR });
  }

  return makeFailure({ status: result.status, generalError: GENERIC_SERVER_ERROR });
}
