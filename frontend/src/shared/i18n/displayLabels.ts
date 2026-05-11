/// <reference types="vite/client" />
/**
 * Short Polish display labels for backend enum values, consumed by the
 * admin console.
 *
 * Why this lives in `shared/` rather than in a feature: the canonical
 * long labels exist in `frontend/src/features/incident-form/schemas/
 * enums.ts` as `*_OPTIONS` arrays, but the slice-isolation rule forbids
 * `admin-incident-detail` (or any other feature) from importing them.
 * This module is the cross-feature i18n primitive: SHORT labels — one
 * phrase, no parenthetical hint — suitable for two-column "label : value"
 * panels in the admin detail view and for compact list-table cells.
 *
 * The form's `OPTIONS` arrays remain the source of truth for the long
 * variant rendered as `<option>` text in the public form. Drift between
 * the two dictionaries is accepted as a small known cost (~30 values,
 * stable enum set) and caught by the per-dictionary "every value has a
 * label" tests in this module's `__tests__/displayLabels.test.ts`.
 *
 * Backend wire format is unchanged: API/DB still uses SCREAMING_SNAKE_CASE
 * enum identifiers. Translation happens at the rendering layer only.
 */

// --- Canonical value arrays --------------------------------------------------
//
// Each array mirrors the corresponding Zod enum in incident-form/schemas/
// enums.ts. Duplicating the literal-union here (instead of importing from
// the feature) keeps the slice boundary clean. The test suite asserts the
// two stay in sync.

const REPORT_TYPE_VALUES = ["PRELIMINARY", "COMPLETE", "SUPPLEMENTARY"] as const;
type ReportType = (typeof REPORT_TYPE_VALUES)[number];

const REPORTER_ROLE_VALUES = [
  "EMPLOYEE",
  "MANAGER",
  "IT_STAFF",
  "DPO",
  "EXTERNAL_USER",
  "CONTRACTOR",
  "CUSTOMER",
  "OTHER",
] as const;
type ReporterRole = (typeof REPORTER_ROLE_VALUES)[number];

const BREACH_TYPE_VALUES = ["CONFIDENTIALITY", "INTEGRITY", "AVAILABILITY"] as const;
type BreachType = (typeof BREACH_TYPE_VALUES)[number];

const BREACH_CAUSE_VALUES = [
  "MALICIOUS_EXTERNAL",
  "MALICIOUS_INTERNAL",
  "HUMAN_ERROR",
  "SYSTEM_FAILURE",
  "PHYSICAL_LOSS",
  "INADEQUATE_DISPOSAL",
  "THIRD_PARTY",
  "OTHER",
] as const;
type BreachCause = (typeof BREACH_CAUSE_VALUES)[number];

const DETECTION_SOURCE_VALUES = [
  "INTERNAL_AUDIT",
  "SECURITY_SYSTEM",
  "EMPLOYEE_REPORT",
  "CUSTOMER_REPORT",
  "EXTERNAL_RESEARCHER",
  "THIRD_PARTY_NOTIFICATION",
  "SUPERVISORY_AUTHORITY",
  "MEDIA",
  "OTHER",
] as const;
type DetectionSource = (typeof DETECTION_SOURCE_VALUES)[number];

const PERSON_CATEGORY_VALUES = [
  "EMPLOYEES",
  "CUSTOMERS",
  "PATIENTS",
  "STUDENTS",
  "CHILDREN",
  "PUBLIC",
  "OTHER",
] as const;
type PersonCategory = (typeof PERSON_CATEGORY_VALUES)[number];

const DATA_CATEGORY_VALUES = [
  "IDENTIFICATION",
  "CONTACT",
  "FINANCIAL",
  "LOCATION",
  "BEHAVIORAL",
  "HEALTH",
  "GENETIC",
  "BIOMETRIC",
  "RACIAL_ETHNIC",
  "POLITICAL",
  "RELIGIOUS",
  "TRADE_UNION",
  "SEXUAL",
  "JUDICIAL",
  "CREDENTIALS",
  "OTHER",
] as const;
type DataCategory = (typeof DATA_CATEGORY_VALUES)[number];

const POTENTIAL_CONSEQUENCE_VALUES = [
  "DISCRIMINATION",
  "IDENTITY_THEFT",
  "FINANCIAL_LOSS",
  "REPUTATIONAL_DAMAGE",
  "LOSS_OF_CONFIDENTIALITY",
  "SOCIAL_DISADVANTAGE",
  "PHYSICAL_HARM",
  "PSYCHOLOGICAL_HARM",
  "LOSS_OF_CONTROL",
  "OTHER",
] as const;
type PotentialConsequence = (typeof POTENTIAL_CONSEQUENCE_VALUES)[number];

export const ENUM_VALUE_ARRAYS = {
  REPORT_TYPE: REPORT_TYPE_VALUES,
  REPORTER_ROLE: REPORTER_ROLE_VALUES,
  BREACH_TYPE: BREACH_TYPE_VALUES,
  BREACH_CAUSE: BREACH_CAUSE_VALUES,
  DETECTION_SOURCE: DETECTION_SOURCE_VALUES,
  PERSON_CATEGORY: PERSON_CATEGORY_VALUES,
  DATA_CATEGORY: DATA_CATEGORY_VALUES,
  POTENTIAL_CONSEQUENCE: POTENTIAL_CONSEQUENCE_VALUES,
} as const;

// --- Short Polish labels -----------------------------------------------------

export const REPORT_TYPE_LABELS: Record<ReportType, string> = {
  PRELIMINARY: "Wstępne",
  COMPLETE: "Kompletne",
  SUPPLEMENTARY: "Uzupełniające",
};

export const REPORTER_ROLE_LABELS: Record<ReporterRole, string> = {
  EMPLOYEE: "Pracownik",
  MANAGER: "Kierownik",
  IT_STAFF: "Dział IT",
  DPO: "Inspektor Ochrony Danych",
  EXTERNAL_USER: "Użytkownik zewnętrzny",
  CONTRACTOR: "Kontrahent",
  CUSTOMER: "Klient",
  OTHER: "Inne",
};

export const BREACH_TYPE_LABELS: Record<BreachType, string> = {
  CONFIDENTIALITY: "Naruszenie poufności",
  INTEGRITY: "Naruszenie integralności",
  AVAILABILITY: "Naruszenie dostępności",
};

export const BREACH_CAUSE_LABELS: Record<BreachCause, string> = {
  MALICIOUS_EXTERNAL: "Atak zewnętrzny",
  MALICIOUS_INTERNAL: "Działanie złośliwe wewnętrzne",
  HUMAN_ERROR: "Błąd ludzki",
  SYSTEM_FAILURE: "Awaria systemu",
  PHYSICAL_LOSS: "Zagubienie / kradzież nośnika",
  INADEQUATE_DISPOSAL: "Niewłaściwe usunięcie danych",
  THIRD_PARTY: "Incydent u procesora",
  OTHER: "Inne",
};

export const DETECTION_SOURCE_LABELS: Record<DetectionSource, string> = {
  INTERNAL_AUDIT: "Wewnętrzny audyt",
  SECURITY_SYSTEM: "System bezpieczeństwa",
  EMPLOYEE_REPORT: "Zgłoszenie pracownika",
  CUSTOMER_REPORT: "Zgłoszenie klienta",
  EXTERNAL_RESEARCHER: "Zewnętrzny badacz",
  THIRD_PARTY_NOTIFICATION: "Powiadomienie podmiotu trzeciego",
  SUPERVISORY_AUTHORITY: "Organ nadzorczy",
  MEDIA: "Media",
  OTHER: "Inne",
};

export const PERSON_CATEGORY_LABELS: Record<PersonCategory, string> = {
  EMPLOYEES: "Pracownicy",
  CUSTOMERS: "Klienci",
  PATIENTS: "Pacjenci",
  STUDENTS: "Uczniowie / studenci",
  CHILDREN: "Dzieci",
  PUBLIC: "Szeroka populacja",
  OTHER: "Inne",
};

export const DATA_CATEGORY_LABELS: Record<DataCategory, string> = {
  IDENTIFICATION: "Dane identyfikacyjne",
  CONTACT: "Dane kontaktowe",
  FINANCIAL: "Dane finansowe",
  LOCATION: "Dane lokalizacyjne",
  BEHAVIORAL: "Dane behawioralne",
  HEALTH: "Dane o zdrowiu",
  GENETIC: "Dane genetyczne",
  BIOMETRIC: "Dane biometryczne",
  RACIAL_ETHNIC: "Pochodzenie rasowe / etniczne",
  POLITICAL: "Poglądy polityczne",
  RELIGIOUS: "Przekonania religijne",
  TRADE_UNION: "Przynależność do związków zawodowych",
  SEXUAL: "Orientacja seksualna",
  JUDICIAL: "Wyroki skazujące",
  CREDENTIALS: "Dane uwierzytelniające",
  OTHER: "Inne",
};

export const POTENTIAL_CONSEQUENCE_LABELS: Record<PotentialConsequence, string> = {
  DISCRIMINATION: "Dyskryminacja",
  IDENTITY_THEFT: "Kradzież tożsamości",
  FINANCIAL_LOSS: "Strata finansowa",
  REPUTATIONAL_DAMAGE: "Szkoda reputacyjna",
  LOSS_OF_CONFIDENTIALITY: "Utrata poufności",
  SOCIAL_DISADVANTAGE: "Wykluczenie społeczne",
  PHYSICAL_HARM: "Zagrożenie fizyczne",
  PSYCHOLOGICAL_HARM: "Szkoda psychologiczna",
  LOSS_OF_CONTROL: "Utrata kontroli nad danymi",
  OTHER: "Inne",
};

// --- Helpers -----------------------------------------------------------------

/**
 * Memo of unknown enum values already warned about this session, so
 * misbehaving backends don't flood the console.
 */
const warnedUnknowns = new Set<string>();

function warnOnce(dictName: string, value: string): void {
  if (warnedUnknowns.has(`${dictName}:${value}`)) {
    return;
  }
  warnedUnknowns.add(`${dictName}:${value}`);
  if (import.meta.env.DEV) {
    console.warn(
      `[displayLabels] Unknown value "${value}" for dictionary "${dictName}" — falling back to raw string.`,
    );
  }
}

/**
 * Translate a single enum value to its Polish short label.
 *
 * Returns `null` when the input is null/undefined (callers render the
 * standard em-dash placeholder). Returns the raw string AND warns once
 * per session (dev only) when the value isn't in the dictionary — that
 * way a backend that ships a new enum value before this dictionary
 * catches up degrades gracefully instead of crashing.
 */
export function formatEnum(
  dict: Record<string, string>,
  value: string | null | undefined,
  dictName: string = "dict",
): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  const label = dict[value];
  if (label !== undefined) {
    return label;
  }
  warnOnce(dictName, value);
  return value;
}

/**
 * Translate an array of enum values into a comma-separated Polish string.
 *
 * Returns `null` for null/undefined/empty arrays (callers render the
 * standard placeholder). Preserves the input order.
 */
export function formatEnumList(
  dict: Record<string, string>,
  values: ReadonlyArray<string> | null | undefined,
  dictName: string = "dict",
): string | null {
  if (!values || values.length === 0) {
    return null;
  }
  return values
    .map((v) => formatEnum(dict, v, dictName) ?? "")
    .filter((s) => s.length > 0)
    .join(", ");
}

/**
 * Test-only helper that clears the unknown-value memo so each test starts
 * with a fresh slate. Not exported via any feature barrel — vitest imports
 * it directly from this module.
 */
export function resetEnumLabelWarningsForTests(): void {
  warnedUnknowns.clear();
}
