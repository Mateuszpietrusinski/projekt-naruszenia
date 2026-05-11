/* global URLSearchParams */
/**
 * Zod schema parsing the dashboard's URL query string into a typed filter.
 *
 * The URL is the source of truth for filter + pagination state
 * (design.md §D5, PRD-GAP-FA-02). Unknown enum values are rejected and
 * fall back to the defaults so a malformed bookmark cannot crash the
 * dashboard.
 *
 * Note: `parseFilters` consumes raw URL params (always strings); the
 * resulting `ListFilter` carries strongly-typed enums and ints.
 */
import { z } from "zod";

import { IncidentStatusEnum, RiskLevelEnum } from "@/shared/types/admin";

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/u;

export const filterSchema = z.object({
  status: IncidentStatusEnum.optional(),
  risk_level: RiskLevelEnum.optional(),
  date_from: z
    .string()
    .regex(ISO_DATE_RE, "Wymagany format ISO YYYY-MM-DD.")
    .optional(),
  date_to: z
    .string()
    .regex(ISO_DATE_RE, "Wymagany format ISO YYYY-MM-DD.")
    .optional(),
  reporter_email: z.string().min(1).optional(),
  limit: z
    .number({ coerce: true })
    .int()
    .min(1)
    .max(100)
    .default(20),
  offset: z
    .number({ coerce: true })
    .int()
    .min(0)
    .default(0),
});

/** Strongly-typed filter snapshot after parsing. */
export type ListFilter = z.infer<typeof filterSchema>;

/**
 * Parse `URLSearchParams` (or any iterable record) into a `ListFilter`.
 *
 * Empty / unknown values fall through to schema defaults — the dashboard
 * shows the first page with no filter applied. Returns the typed filter
 * directly; never throws.
 */
export function parseFilters(params: URLSearchParams): ListFilter {
  const raw: Record<string, string> = {};
  for (const [key, value] of params.entries()) {
    if (value.length > 0) {
      raw[key] = value;
    }
  }
  const parsed = filterSchema.safeParse(raw);
  if (parsed.success) {
    return parsed.data;
  }
  // Drop offending keys and re-parse for defaults.
  const cleaned: Record<string, string> = {};
  for (const [key, value] of Object.entries(raw)) {
    const probe = filterSchema.pick({ [key]: true } as never).safeParse({
      [key]: value,
    });
    if (probe.success) {
      cleaned[key] = value;
    }
  }
  return filterSchema.parse(cleaned);
}

/** Serialise a `ListFilter` back into URL params, omitting defaults. */
export function serialiseFilters(filter: ListFilter): URLSearchParams {
  const params = new URLSearchParams();
  if (filter.status) params.set("status", filter.status);
  if (filter.risk_level) params.set("risk_level", filter.risk_level);
  if (filter.date_from) params.set("date_from", filter.date_from);
  if (filter.date_to) params.set("date_to", filter.date_to);
  if (filter.reporter_email) params.set("reporter_email", filter.reporter_email);
  params.set("limit", String(filter.limit));
  params.set("offset", String(filter.offset));
  return params;
}
