/**
 * Zod schema for the PATCH form. Encodes the load-bearing PRD-033
 * invariant:
 *
 *   When `supervisory_authority_notified` is TRUE,
 *   `supervisory_notification_date` is required AND must be on or before
 *   today. When FALSE (or unset), the date is optional.
 *
 * The schema mirrors the backend's Scenario 16/17 expectations and lives
 * here as the single source of truth for the form's validity flag. The
 * unit test in `patchSchema.test.ts` references this rule directly.
 */
import { z } from "zod";

import { IncidentStatusEnum, RiskLevelEnum } from "@/shared/types/admin";

/** Polish error messages mirroring the spec text verbatim. */
export const PATCH_DATE_REQUIRED_MSG =
  "Wymagane, gdy zgłoszenie do UODO jest zaznaczone.";
export const PATCH_DATE_FUTURE_MSG = "Data nie może być w przyszłości.";

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/u;

/** Parse a `YYYY-MM-DD` form input string into a `Date` (local midnight). */
function parseDateInput(value: string): Date | null {
  if (!ISO_DATE_RE.test(value)) {
    return null;
  }
  const parsed = new Date(`${value}T00:00:00`);
  return Number.isNaN(parsed.valueOf()) ? null : parsed;
}

/** Today at local midnight, used by the future-date check. */
function today(): Date {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}

export const patchSchema = z
  .object({
    status: IncidentStatusEnum.optional(),
    internal_note: z
      .string()
      .max(2000, "Notatka nie może przekraczać 2000 znaków.")
      .optional(),
    risk_level: RiskLevelEnum.optional(),
    supervisory_authority_notified: z.boolean().optional(),
    /**
     * Date as an ISO `YYYY-MM-DD` string, since `<input type="date">`
     * delivers strings; the Zod `superRefine` does the conditional check.
     */
    supervisory_notification_date: z
      .string()
      .regex(ISO_DATE_RE, "Wymagany format YYYY-MM-DD.")
      .optional()
      .or(z.literal("")),
  })
  .superRefine((data, ctx) => {
    if (data.supervisory_authority_notified === true) {
      const rawDate = data.supervisory_notification_date;
      if (rawDate === undefined || rawDate === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["supervisory_notification_date"],
          message: PATCH_DATE_REQUIRED_MSG,
        });
        return;
      }
      const parsed = parseDateInput(rawDate);
      if (parsed === null) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["supervisory_notification_date"],
          message: "Wymagany format YYYY-MM-DD.",
        });
        return;
      }
      if (parsed.valueOf() > today().valueOf()) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["supervisory_notification_date"],
          message: PATCH_DATE_FUTURE_MSG,
        });
      }
    }
  });

/** RHF-shaped form values. */
export type PatchInput = z.infer<typeof patchSchema>;
