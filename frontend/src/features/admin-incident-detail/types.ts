/**
 * Feature-local response shapes for `admin-incident-detail`.
 *
 * Mirrors the JSON contract of `GET /api/incidents/{public_id}`,
 * `PATCH /api/incidents/{public_id}`,
 * `GET /api/incidents/{public_id}/audit`, and
 * `GET /api/incidents/{public_id}/attachments` (see
 * `openspec/specs/admin-review/spec.md` Scenarios 12-18 and
 * `openspec/specs/attachments/spec.md`).
 *
 * These types overlap with `admin-dashboard/types.ts`. Duplication is
 * intentional — see `design.md` §D4. Hoisting them to `shared/` would
 * re-couple two features through a shared header.
 */
import type {
  AuditEventKind,
  IncidentStatus,
  RiskLevel,
} from "@/shared/types/admin";

/** One audit event row inside the detail payload. */
export interface AuditEvent {
  event_id: string;
  event_type: AuditEventKind;
  /** Admin UUID or null for system-job events. */
  actor_id: string | null;
  /** ISO-8601 timestamp. */
  created_at: string;
  /** Anonymised CIDR after the IP-retention job has run. */
  actor_ip: string | null;
  /** Event-type-specific payload. Shape varies per `event_type`. */
  payload: Record<string, unknown>;
}

/** One attachment row in the manager. */
export interface AttachmentSummary {
  id: string;
  filename_original: string;
  mime_type: string;
  size_bytes: number;
  /** ISO-8601 timestamp. */
  uploaded_at: string;
}

/**
 * Full incident detail returned by GET /api/incidents/{public_id}.
 *
 * The set of fields mirrors the union of all A–J sections plus the audit
 * timeline. Fields not yet filled in are `null` (or `undefined` for
 * arrays). The shape is loose by design — the panel renders whatever the
 * backend ships.
 */
export interface IncidentDetail {
  public_id: string;
  /**
   * Optimistic-concurrency counter (P1.4 / design.md §D3). Sourced from the
   * GET response's `ETag` header (parsed as an integer) so the PATCH form
   * can replay it back as `If-Match`. The JSON body MAY also carry the
   * field; the header is the source of truth and overrides it.
   */
  version?: number;
  status: IncidentStatus;
  risk_level: RiskLevel;
  /** ISO-8601 date when the incident was filed. */
  report_date: string;
  /** ISO-8601 timestamp when the underlying breach was discovered. */
  incident_occurred_date?: string | null;

  // Section A – meta
  report_type?: string | null;

  // Section B – reporter
  reporter_anonymous?: boolean;
  reporter_first_name?: string | null;
  reporter_last_name?: string | null;
  reporter_email?: string | null;
  reporter_phone?: string | null;
  reporter_role?: string | null;

  // Section C – organisation
  org_name: string;
  org_address?: string | null;
  org_nip?: string | null;
  org_has_dpo?: boolean;
  controller_contact_name?: string | null;
  controller_contact_email?: string | null;
  dpo_name?: string | null;
  dpo_email?: string | null;
  dpo_phone?: string | null;

  // Section D – description
  description?: string | null;
  incident_location?: string | null;

  // Section E – breach category
  breach_type?: ReadonlyArray<string> | null;
  breach_cause?: string | null;
  breach_cause_detail?: string | null;

  // Section F – data
  data_categories?: ReadonlyArray<string> | null;
  special_categories?: ReadonlyArray<string> | null;
  affected_persons_count?: number | null;
  affected_persons_categories?: ReadonlyArray<string> | null;

  // Section G – risk
  consequences?: ReadonlyArray<string> | null;
  risk_assessment_notes?: string | null;

  // Section H – actions
  remediation_measures?: string | null;
  preventive_measures?: string | null;

  // Section I/J – supervisory + consent
  supervisory_authority_notified?: boolean;
  supervisory_notification_date?: string | null;
  subjects_notified?: boolean;
  subjects_notification_reason?: string | null;

  /** Internal note feed (NOTE_ADDED audit events surface here too). */
  notes?: ReadonlyArray<string> | null;

  /** Audit timeline projection, oldest-first. */
  audit_timeline: ReadonlyArray<AuditEvent>;
}
