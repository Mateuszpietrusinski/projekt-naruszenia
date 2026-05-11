/**
 * Discriminated union for the outcome of `submitIncident`.
 *
 * Mirrors the four shapes the backend `POST /api/incidents` endpoint can
 * produce per `openspec/specs/incident-intake/spec.md`:
 *
 *  - 201 — `SubmitIncidentSuccess` carries the issued `public_id` and the
 *          server-computed risk level.
 *  - 422 — `SubmitIncidentFailure` with a populated `fieldErrors` map.
 *  - 429 — `SubmitIncidentFailure` with `retryAfterSeconds` from the header.
 *  - 500 / network error — `SubmitIncidentFailure` with `generalError`.
 *
 * The page-level state machine in `useSubmitIncident` switches on `ok` and
 * (when `false`) on `status` to choose which UI affordance to render.
 */

export interface SubmitIncidentSuccess {
  ok: true;
  public_id: string;
  status: "SUBMITTED";
  computed_risk_level: string;
}

export interface SubmitIncidentFailure {
  ok: false;
  status: number;
  fieldErrors: Record<string, string>;
  generalError?: string;
  retryAfterSeconds?: number;
}

export type SubmitIncidentResult = SubmitIncidentSuccess | SubmitIncidentFailure;
