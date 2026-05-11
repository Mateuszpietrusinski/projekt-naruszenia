/**
 * Zod enums mirroring the backend `slice-incident-intake` StrEnums.
 *
 * Each enum is paired with an `*_OPTIONS` `as const` array of
 * `{ value, label }` records so React components can render `<option>`
 * lists or checkbox groups without losing exhaustive typing. Polish
 * labels come straight from `docs/research/schema-formularza.md` §2.
 *
 * If a backend enum gains a new value the corresponding test in
 * `IncidentReportSchema.test.ts` flags the divergence (design.md §D12).
 *
 * We intentionally use the Zod idiom of declaring the schema and the
 * inferred type under the same identifier (`export const Foo = z.enum(...)`
 * followed by `export type Foo = z.infer<typeof Foo>`). ESLint's native
 * `no-redeclare` rule cannot tell types from values apart, so the rule is
 * disabled file-locally — TypeScript's own checker validates correctness.
 */
/* eslint-disable no-redeclare */
import { z } from "zod";

/** Polish-labelled option record used by select/checkbox/radio components. */
export interface EnumOption<V extends string> {
  readonly value: V;
  readonly label: string;
}

// -- ReportType -------------------------------------------------------------

export const ReportType = z.enum(["PRELIMINARY", "COMPLETE", "SUPPLEMENTARY"]);
export type ReportType = z.infer<typeof ReportType>;

export const REPORT_TYPE_OPTIONS: readonly EnumOption<ReportType>[] = [
  { value: "PRELIMINARY", label: "Wstępne (brak pełnych danych, ryzyko przekroczenia 72h)" },
  { value: "COMPLETE", label: "Kompletne (pełny obraz naruszenia)" },
  { value: "SUPPLEMENTARY", label: "Uzupełniające (dosłanie brakujących informacji)" },
] as const;

// -- ReporterRole -----------------------------------------------------------

export const ReporterRole = z.enum([
  "EMPLOYEE",
  "MANAGER",
  "IT_STAFF",
  "DPO",
  "EXTERNAL_USER",
  "CONTRACTOR",
  "CUSTOMER",
  "OTHER",
]);
export type ReporterRole = z.infer<typeof ReporterRole>;

export const REPORTER_ROLE_OPTIONS: readonly EnumOption<ReporterRole>[] = [
  { value: "EMPLOYEE", label: "Pracownik organizacji" },
  { value: "MANAGER", label: "Kierownik / przełożony" },
  { value: "IT_STAFF", label: "Pracownik działu IT" },
  { value: "DPO", label: "Inspektor Ochrony Danych (IOD)" },
  { value: "EXTERNAL_USER", label: "Użytkownik zewnętrzny systemu" },
  { value: "CONTRACTOR", label: "Kontrahent / podwykonawca" },
  { value: "CUSTOMER", label: "Klient" },
  { value: "OTHER", label: "Inne" },
] as const;

// -- BreachType (CIA-triad) -------------------------------------------------

export const BreachType = z.enum(["CONFIDENTIALITY", "INTEGRITY", "AVAILABILITY"]);
export type BreachType = z.infer<typeof BreachType>;

export const BREACH_TYPE_OPTIONS: readonly EnumOption<BreachType>[] = [
  { value: "CONFIDENTIALITY", label: "Naruszenie poufności (nieuprawniony dostęp / ujawnienie)" },
  { value: "INTEGRITY", label: "Naruszenie integralności (nieuprawniona modyfikacja / uszkodzenie)" },
  { value: "AVAILABILITY", label: "Naruszenie dostępności (zniszczenie / utrata dostępu do danych)" },
] as const;

// -- BreachCause ------------------------------------------------------------

export const BreachCause = z.enum([
  "MALICIOUS_EXTERNAL",
  "MALICIOUS_INTERNAL",
  "HUMAN_ERROR",
  "SYSTEM_FAILURE",
  "PHYSICAL_LOSS",
  "INADEQUATE_DISPOSAL",
  "THIRD_PARTY",
  "OTHER",
]);
export type BreachCause = z.infer<typeof BreachCause>;

export const BREACH_CAUSE_OPTIONS: readonly EnumOption<BreachCause>[] = [
  { value: "MALICIOUS_EXTERNAL", label: "Atak zewnętrzny (hacking, malware, phishing)" },
  { value: "MALICIOUS_INTERNAL", label: "Działanie złośliwe wewnątrz organizacji" },
  { value: "HUMAN_ERROR", label: "Błąd ludzki (przypadkowe ujawnienie, wysyłka do złego odbiorcy)" },
  { value: "SYSTEM_FAILURE", label: "Awaria systemu / oprogramowania" },
  { value: "PHYSICAL_LOSS", label: "Zagubienie / kradzież nośnika fizycznego" },
  { value: "INADEQUATE_DISPOSAL", label: "Niewłaściwe usunięcie danych / sprzętu" },
  { value: "THIRD_PARTY", label: "Incydent u podmiotu przetwarzającego (procesora)" },
  { value: "OTHER", label: "Inne (wymagane doprecyzowanie)" },
] as const;

// -- DetectionSource --------------------------------------------------------

export const DetectionSource = z.enum([
  "INTERNAL_AUDIT",
  "SECURITY_SYSTEM",
  "EMPLOYEE_REPORT",
  "CUSTOMER_REPORT",
  "EXTERNAL_RESEARCHER",
  "THIRD_PARTY_NOTIFICATION",
  "SUPERVISORY_AUTHORITY",
  "MEDIA",
  "OTHER",
]);
export type DetectionSource = z.infer<typeof DetectionSource>;

export const DETECTION_SOURCE_OPTIONS: readonly EnumOption<DetectionSource>[] = [
  { value: "INTERNAL_AUDIT", label: "Wewnętrzny audyt / monitoring" },
  { value: "SECURITY_SYSTEM", label: "System bezpieczeństwa (SIEM, IDS/IPS)" },
  { value: "EMPLOYEE_REPORT", label: "Zgłoszenie pracownika" },
  { value: "CUSTOMER_REPORT", label: "Zgłoszenie klienta / użytkownika" },
  { value: "EXTERNAL_RESEARCHER", label: "Zgłoszenie zewnętrznego badacza bezpieczeństwa" },
  { value: "THIRD_PARTY_NOTIFICATION", label: "Powiadomienie przez podmiot trzeci" },
  { value: "SUPERVISORY_AUTHORITY", label: "Informacja od organu nadzorczego" },
  { value: "MEDIA", label: "Media / publiczne ujawnienie" },
  { value: "OTHER", label: "Inne" },
] as const;

// -- PersonCategory ---------------------------------------------------------

export const PersonCategory = z.enum([
  "EMPLOYEES",
  "CUSTOMERS",
  "PATIENTS",
  "STUDENTS",
  "CHILDREN",
  "PUBLIC",
  "OTHER",
]);
export type PersonCategory = z.infer<typeof PersonCategory>;

export const PERSON_CATEGORY_OPTIONS: readonly EnumOption<PersonCategory>[] = [
  { value: "EMPLOYEES", label: "Pracownicy organizacji" },
  { value: "CUSTOMERS", label: "Klienci" },
  { value: "PATIENTS", label: "Pacjenci" },
  { value: "STUDENTS", label: "Uczniowie / studenci" },
  { value: "CHILDREN", label: "Dzieci (poniżej 18 lat)" },
  { value: "PUBLIC", label: "Osoby z szerokiej populacji" },
  { value: "OTHER", label: "Inne" },
] as const;

// -- DataCategory -----------------------------------------------------------

export const DataCategory = z.enum([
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
]);
export type DataCategory = z.infer<typeof DataCategory>;

export const DATA_CATEGORY_OPTIONS: readonly EnumOption<DataCategory>[] = [
  { value: "IDENTIFICATION", label: "Dane identyfikacyjne (imię, nazwisko, PESEL, nr dokumentu)" },
  { value: "CONTACT", label: "Dane kontaktowe (adres, e-mail, telefon)" },
  { value: "FINANCIAL", label: "Dane finansowe (numery kont, transakcje, wynagrodzenie)" },
  { value: "LOCATION", label: "Dane lokalizacyjne" },
  { value: "BEHAVIORAL", label: "Dane behawioralne / profilowanie" },
  { value: "HEALTH", label: "Dane dotyczące zdrowia (art. 9 RODO)" },
  { value: "GENETIC", label: "Dane genetyczne (art. 9 RODO)" },
  { value: "BIOMETRIC", label: "Dane biometryczne (art. 9 RODO)" },
  { value: "RACIAL_ETHNIC", label: "Pochodzenie rasowe lub etniczne (art. 9 RODO)" },
  { value: "POLITICAL", label: "Poglądy polityczne (art. 9 RODO)" },
  { value: "RELIGIOUS", label: "Przekonania religijne (art. 9 RODO)" },
  { value: "TRADE_UNION", label: "Przynależność do związków zawodowych (art. 9 RODO)" },
  { value: "SEXUAL", label: "Orientacja seksualna / życie seksualne (art. 9 RODO)" },
  { value: "JUDICIAL", label: "Wyroki skazujące i naruszenia prawa (art. 10 RODO)" },
  { value: "CREDENTIALS", label: "Dane uwierzytelniające (loginy, hasła)" },
  { value: "OTHER", label: "Inne" },
] as const;

// -- RiskLevel --------------------------------------------------------------

export const RiskLevel = z.enum(["LOW", "MEDIUM", "HIGH", "VERY_HIGH"]);
export type RiskLevel = z.infer<typeof RiskLevel>;

export const RISK_LEVEL_OPTIONS: readonly EnumOption<RiskLevel>[] = [
  { value: "LOW", label: "Niskie (ENISA < 2)" },
  { value: "MEDIUM", label: "Średnie (ENISA 2–3)" },
  { value: "HIGH", label: "Wysokie (ENISA 3–4)" },
  { value: "VERY_HIGH", label: "Bardzo wysokie (ENISA > 4)" },
] as const;

// -- PotentialConsequence ---------------------------------------------------

export const PotentialConsequence = z.enum([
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
]);
export type PotentialConsequence = z.infer<typeof PotentialConsequence>;

export const POTENTIAL_CONSEQUENCE_OPTIONS: readonly EnumOption<PotentialConsequence>[] = [
  { value: "DISCRIMINATION", label: "Dyskryminacja" },
  { value: "IDENTITY_THEFT", label: "Kradzież tożsamości / oszustwo" },
  { value: "FINANCIAL_LOSS", label: "Strata finansowa" },
  { value: "REPUTATIONAL_DAMAGE", label: "Szkoda reputacyjna" },
  { value: "LOSS_OF_CONFIDENTIALITY", label: "Utrata poufności (tajemnica zawodowa)" },
  { value: "SOCIAL_DISADVANTAGE", label: "Wykluczenie społeczne / stygmatyzacja" },
  { value: "PHYSICAL_HARM", label: "Zagrożenie fizyczne" },
  { value: "PSYCHOLOGICAL_HARM", label: "Szkoda psychologiczna" },
  { value: "LOSS_OF_CONTROL", label: "Utrata kontroli nad danymi" },
  { value: "OTHER", label: "Inne" },
] as const;
