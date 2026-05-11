/**
 * Single source of truth for client-side validation of the breach-report form.
 *
 * Mirrors `IncidentCreateRequest` from
 * `backend/src/naruszenia/slices/incident_intake/adapters/driving/schemas.py`.
 * Field names, lengths, regexes and enum values are kept in lock-step with the
 * backend Pydantic model so that backend HTTP 422 envelopes line up 1:1 with
 * React Hook Form field paths.
 *
 * Conditional rules (PRD-029..PRD-034 + PRD-022) live in a single
 * `.superRefine` block below. Each branch carries a `// PRD-###` comment so
 * a reader can map a rule back to its requirement.
 */
import { z } from "zod";

import {
  BreachCause,
  BreachType,
  DataCategory,
  DetectionSource,
  PersonCategory,
  PotentialConsequence,
  ReportType,
  ReporterRole,
} from "./enums";

/** HH:MM (24-hour) optional time pattern shared between occurred/detected. */
const HHMM_RE = /^([01]\d|2[0-3]):[0-5]\d$/u;

/** Non-negative integer or the literal Polish "nieznana" — never blank. */
const COUNT_RE = /^\d+$|^nieznana$/u;

/** REGON: either 9 digits (REGON-9) or 14 digits (REGON-14). */
const REGON_RE = /^\d{9}(\d{5})?$/u;

/** NIP: exactly 10 digits. */
const NIP_RE = /^\d{10}$/u;

/** International-friendly phone — 7–15 digits with optional spaces/dashes. */
const PHONE_RE = /^\+?[0-9\s-]{7,15}$/u;

/** RFC 5321 e-mail — Zod's built-in `.email()` is the boundary check. */
const emailString = z.string().email("Niepoprawny adres e-mail");

/** ISO date string `YYYY-MM-DD`. The schema receives strings (HTML date inputs return strings). */
const isoDate = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/u, "Data musi być w formacie RRRR-MM-DD");

/**
 * Today's date as `YYYY-MM-DD` in the user's local timezone.
 *
 * Exported so the SectionH date input's `max` attribute and the schema's
 * PRD-033 future-date rejection use the same boundary value.
 */
export function todayIsoDate(): string {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

/**
 * Number of full days between two ISO date strings (a − b).
 *
 * Returns a positive number when `a` is after `b`. Used by the PRD-029
 * branch to detect 72-hour-late submissions client-side.
 */
function daysBetween(a: string, b: string): number {
  const ad = new Date(`${a}T00:00:00Z`).getTime();
  const bd = new Date(`${b}T00:00:00Z`).getTime();
  return (ad - bd) / (1000 * 60 * 60 * 24);
}

// ---------------------------------------------------------------------------
// Field-level schema (mirrors backend Pydantic field-by-field)
// ---------------------------------------------------------------------------

export const IncidentReportSchema = z
  .object({
    // --- A. Identyfikacja zgłoszenia ---------------------------------------
    report_type: ReportType,

    // --- B. Zgłaszający -----------------------------------------------------
    reporter_anonymous: z.boolean(),
    reporter_first_name: z
      .string()
      .max(100, "Maksymalnie 100 znaków")
      .optional(),
    reporter_last_name: z
      .string()
      .max(100, "Maksymalnie 100 znaków")
      .optional(),
    reporter_email: emailString.optional(),
    reporter_phone: z
      .string()
      .regex(PHONE_RE, "Niepoprawny numer telefonu")
      .optional()
      .or(z.literal("")),
    reporter_role: ReporterRole.optional(),

    // --- C. Organizacja -----------------------------------------------------
    org_name: z
      .string()
      .min(1, "Nazwa organizacji jest wymagana")
      .max(250, "Maksymalnie 250 znaków"),
    org_regon: z
      .string()
      .regex(REGON_RE, "REGON musi mieć 9 lub 14 cyfr")
      .optional()
      .or(z.literal("")),
    org_nip: z
      .string()
      .regex(NIP_RE, "NIP musi mieć 10 cyfr")
      .optional()
      .or(z.literal("")),
    org_address: z.string().max(300, "Maksymalnie 300 znaków").optional(),
    org_has_dpo: z.boolean(),
    dpo_name: z.string().max(150, "Maksymalnie 150 znaków").optional(),
    dpo_email: emailString.optional(),
    dpo_phone: z
      .string()
      .regex(PHONE_RE, "Niepoprawny numer telefonu")
      .optional()
      .or(z.literal("")),
    controller_contact_name: z
      .string()
      .max(150, "Maksymalnie 150 znaków")
      .optional(),
    controller_contact_email: emailString.optional(),

    // --- D. Opis incydentu --------------------------------------------------
    incident_occurred_date: isoDate,
    incident_occurred_time: z
      .string()
      .regex(HHMM_RE, "Godzina musi być w formacie HH:MM")
      .optional()
      .or(z.literal("")),
    incident_detected_date: isoDate,
    incident_detected_time: z
      .string()
      .regex(HHMM_RE, "Godzina musi być w formacie HH:MM")
      .optional()
      .or(z.literal("")),
    incident_location_system: z
      .string()
      .min(1, "Pole wymagane")
      .max(200, "Maksymalnie 200 znaków"),
    incident_summary: z
      .string()
      .min(20, "Minimum 20 znaków")
      .max(300, "Maksymalnie 300 znaków"),
    incident_description: z
      .string()
      .min(50, "Minimum 50 znaków")
      .max(4000, "Maksymalnie 4000 znaków"),
    incident_detection_source: DetectionSource,
    notification_delay_reason: z
      .string()
      .max(1000, "Maksymalnie 1000 znaków")
      .optional(),

    // --- E. Kategoria naruszenia -------------------------------------------
    breach_type: z.array(BreachType).min(1, "Wybierz co najmniej jeden rodzaj"),
    breach_cause: BreachCause,
    breach_cause_detail: z
      .string()
      .max(1000, "Maksymalnie 1000 znaków")
      .optional(),
    malicious_intent: z.boolean(),

    // --- F. Dane objęte naruszeniem ----------------------------------------
    affected_person_categories: z
      .array(PersonCategory)
      .min(1, "Wybierz co najmniej jedną kategorię"),
    affected_data_categories: z
      .array(DataCategory)
      .min(1, "Wybierz co najmniej jedną kategorię"),
    special_categories_art9: z.boolean(),
    affected_persons_count_estimate: z
      .string()
      .regex(COUNT_RE, 'Wpisz liczbę całkowitą ≥ 0 lub "nieznana"'),
    affected_records_count_estimate: z
      .string()
      .regex(COUNT_RE, 'Wpisz liczbę całkowitą ≥ 0 lub "nieznana"'),
    children_involved: z.boolean(),
    data_encrypted: z.boolean(),
    data_pseudonymised: z.boolean(),

    // --- G. Skutki i ryzyko -------------------------------------------------
    // NOTE: `risk_level` is computed server-side via ENISA Severity
    // (`computed_risk_level` in the 201 response). It is NOT a user-input
    // field — `IncidentCreateRequest` in the backend does not accept it, so
    // it would be rejected by `extra="forbid"`.
    risk_justification: z
      .string()
      .min(30, "Minimum 30 znaków")
      .max(2000, "Maksymalnie 2000 znaków"),
    potential_consequences: z
      .array(PotentialConsequence)
      .min(1, "Wybierz co najmniej jedną konsekwencję"),
    consequences_description: z
      .string()
      .min(20, "Minimum 20 znaków")
      .max(2000, "Maksymalnie 2000 znaków"),
    subjects_notified: z.boolean(),
    subjects_notification_reason: z
      .string()
      .max(1000, "Maksymalnie 1000 znaków")
      .optional(),

    // --- H. Działania podjęte ----------------------------------------------
    containment_measures: z
      .string()
      .min(20, "Minimum 20 znaków")
      .max(3000, "Maksymalnie 3000 znaków"),
    remediation_measures: z
      .string()
      .max(3000, "Maksymalnie 3000 znaków")
      .optional(),
    communication_with_subjects: z
      .string()
      .max(2000, "Maksymalnie 2000 znaków")
      .optional(),
    supervisory_authority_notified: z.boolean(),
    supervisory_notification_date: isoDate.optional().or(z.literal("")),

    // --- J. Zgody i oświadczenia -------------------------------------------
    consent_data_processing: z.boolean(),
    declaration_truthfulness: z.boolean(),
  })
  .strict()
  .superRefine((data, ctx) => {
    // PRD-022 — both Section J checkboxes must be checked.
    if (!data.consent_data_processing) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["consent_data_processing"],
        message: "Zgoda na przetwarzanie danych jest wymagana, aby złożyć zgłoszenie",
      });
    }
    if (!data.declaration_truthfulness) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["declaration_truthfulness"],
        message: "Oświadczenie o prawdziwości informacji jest wymagane",
      });
    }

    // PRD-032 — identified mode requires first name, last name, email, role.
    if (!data.reporter_anonymous) {
      if (!data.reporter_first_name || data.reporter_first_name.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["reporter_first_name"],
          message: "Imię jest wymagane w trybie nieanonimowym",
        });
      }
      if (!data.reporter_last_name || data.reporter_last_name.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["reporter_last_name"],
          message: "Nazwisko jest wymagane w trybie nieanonimowym",
        });
      }
      if (!data.reporter_email || data.reporter_email.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["reporter_email"],
          message: "Adres e-mail jest wymagany w trybie nieanonimowym",
        });
      }
      if (!data.reporter_role) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["reporter_role"],
          message: "Rola zgłaszającego jest wymagana w trybie nieanonimowym",
        });
      }
    }

    // PRD-034 — DPO contact block conditional on org_has_dpo.
    if (data.org_has_dpo) {
      if (!data.dpo_name || data.dpo_name.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["dpo_name"],
          message: "Imię i nazwisko IOD jest wymagane",
        });
      }
      if (!data.dpo_email || data.dpo_email.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["dpo_email"],
          message: "Służbowy adres e-mail IOD jest wymagany",
        });
      }
    } else {
      if (!data.controller_contact_name || data.controller_contact_name.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["controller_contact_name"],
          message: "Imię i nazwisko osoby kontaktowej jest wymagane, gdy organizacja nie ma IOD",
        });
      }
      if (!data.controller_contact_email || data.controller_contact_email.trim() === "") {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["controller_contact_email"],
          message: "E-mail osoby kontaktowej jest wymagany, gdy organizacja nie ma IOD",
        });
      }
    }

    // PRD-029 — > 72 h between detection and today requires a delay reason.
    if (data.incident_detected_date) {
      const ageDays = daysBetween(todayIsoDate(), data.incident_detected_date);
      if (ageDays > 3) {
        const reason = data.notification_delay_reason ?? "";
        if (reason.length < 20) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["notification_delay_reason"],
            message:
              "Uzasadnienie opóźnienia jest wymagane (20–1000 znaków) — od wykrycia minęły ponad 72 godziny",
          });
        } else if (reason.length > 1000) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["notification_delay_reason"],
            message: "Maksymalnie 1000 znaków",
          });
        }
      }
    }

    // PRD-030 — breach_cause = OTHER requires breach_cause_detail.
    if (data.breach_cause === "OTHER") {
      const detail = data.breach_cause_detail ?? "";
      if (detail.trim().length < 1) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["breach_cause_detail"],
          message: 'Doprecyzowanie jest wymagane, gdy wybrano "Inne"',
        });
      }
    }

    // PRD-031 — subjects_notified = false requires a reason.
    if (!data.subjects_notified) {
      const reason = data.subjects_notification_reason ?? "";
      if (reason.trim().length < 1) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["subjects_notification_reason"],
          message: "Uzasadnienie braku powiadomienia osób jest wymagane",
        });
      }
    }

    // PRD-033 — supervisory_authority_notified = true requires a non-future date.
    if (data.supervisory_authority_notified) {
      const dateValue = data.supervisory_notification_date ?? "";
      if (!dateValue) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["supervisory_notification_date"],
          message: "Data zgłoszenia do UODO jest wymagana",
        });
      } else if (daysBetween(dateValue, todayIsoDate()) > 0) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["supervisory_notification_date"],
          message: "Data zgłoszenia do UODO nie może być w przyszłości",
        });
      }
    }
  });

/** Inferred TypeScript shape that the form binds to via React Hook Form. */
export type IncidentReportInput = z.input<typeof IncidentReportSchema>;

/** Inferred shape after parsing (post-coercion). Currently identical to input. */
export type IncidentReportOutput = z.output<typeof IncidentReportSchema>;
