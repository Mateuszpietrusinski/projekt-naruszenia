/**
 * Cross-feature enum primitives for the admin panel.
 *
 * These four enums are referenced by `shared/ui/StatusBadge.tsx`,
 * `shared/ui/RiskLevelPill.tsx`, and by the three sibling admin features
 * (`admin-auth`, `admin-dashboard`, `admin-incident-detail`). They live in
 * `shared/types/` rather than inside any one feature because `shared/ui/`
 * primitives may NOT import from features — see `docs/architecture.md`
 * § "Frontend / Dependency rules".
 *
 * The richer projections (`IncidentSummary`, `IncidentDetail`,
 * `AttachmentSummary`, `AuditEvent`) are deliberately duplicated in each
 * feature's local `types.ts` per `design.md` §D4.
 */
import { z } from "zod";

/** Backend `IncidentStatus` enum — every value `slice-admin-review` produces. */
export const IncidentStatusEnum = z.enum([
  "SUBMITTED",
  "IN_REVIEW",
  "PENDING_INFO",
  "ESCALATED_UODO",
  "CLOSED_NO_BREACH",
  "CLOSED_RESOLVED",
  "ARCHIVED",
]);

/** Stringly-typed status. Mirrors backend `IncidentStatus`. */
export type IncidentStatus = z.infer<typeof IncidentStatusEnum>;

/** Backend `RiskLevel` enum — four-step ENISA severity ladder. */
export const RiskLevelEnum = z.enum(["LOW", "MEDIUM", "HIGH", "VERY_HIGH"]);

/** Stringly-typed risk level. */
export type RiskLevel = z.infer<typeof RiskLevelEnum>;

/** UUID for an admin account. Branded so callers cannot mix it up with other ids. */
export type AdminId = string & { readonly __brand: "AdminId" };

/** Backend `AuditEventKind` — superset spanning every slice that writes events. */
export const AuditEventKindEnum = z.enum([
  "INCIDENT_CREATED",
  "STATUS_CHANGED",
  "NOTE_ADDED",
  "RISK_LEVEL_SET",
  "SUPERVISORY_DATE_SET",
  "ATTACHMENT_UPLOADED",
  "ATTACHMENT_DOWNLOADED",
  "LOGIN_SUCCESS",
  "LOGIN_FAILURE",
  "LOGOUT",
  "REFRESH_FAILURE",
  "EXPORT_CSV",
  "EXPORT_UODO_DRAFT",
  "IP_ANONYMISED",
  "ARCHIVAL_DELETION",
]);

/** Stringly-typed audit event kind. */
export type AuditEventKind = z.infer<typeof AuditEventKindEnum>;
