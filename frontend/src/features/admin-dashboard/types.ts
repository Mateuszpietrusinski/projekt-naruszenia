/**
 * Feature-local response shapes for `admin-dashboard`.
 *
 * Mirrors the JSON contract of `GET /api/incidents` (see
 * `openspec/specs/admin-review/spec.md` Scenarios 1, 2, 3, 21). These
 * types are deliberately NOT shared with `admin-incident-detail` — per
 * design.md §D4, the price of duplication is the price of feature
 * isolation.
 */
import type { IncidentStatus, RiskLevel } from "@/shared/types/admin";

/** Row in the incident list table. */
export interface IncidentSummary {
  public_id: string;
  status: IncidentStatus;
  risk_level: RiskLevel;
  /** ISO-8601 date (no time component). */
  report_date: string;
  org_name: string;
  /** `null` when the incident was reported anonymously. */
  reporter_email: string | null;
}

/** Paginated envelope returned by `GET /api/incidents`. */
export interface IncidentListResponse {
  total: number;
  returned: number;
  offset: number;
  items: ReadonlyArray<IncidentSummary>;
}
