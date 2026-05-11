/**
 * Vitest unit suite for the master Zod schema.
 *
 * One `describe` per PRD conditional rule. Each `it` runs the schema
 * against a minimally complete fixture payload and asserts the issue paths
 * line up with the expected field names.
 */
import { describe, expect, it } from "vitest";

import {
  IncidentReportSchema,
  todayIsoDate,
} from "../schemas/IncidentReportSchema";
import type { IncidentReportInput } from "../schemas/IncidentReportSchema";

/** Returns an ISO date `n` days before today (local time). */
function isoDateDaysAgo(daysAgo: number): string {
  const d = new Date();
  d.setDate(d.getDate() - daysAgo);
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

/**
 * Minimally valid input fixture.
 *
 * Anonymous reporter, organisation without IOD, detected today, breach
 * cause HUMAN_ERROR, subjects notified. Targeted tests override specific
 * fields to probe individual rules.
 */
function validInput(overrides: Partial<IncidentReportInput> = {}): IncidentReportInput {
  return {
    report_type: "COMPLETE",
    reporter_anonymous: true,

    org_name: "Akademia Humanistyczno-Ekonomiczna w Łodzi",
    org_has_dpo: false,
    controller_contact_name: "Jan Kowalski",
    controller_contact_email: "jan.kowalski@example.com",

    incident_occurred_date: isoDateDaysAgo(1),
    incident_detected_date: isoDateDaysAgo(1),
    incident_location_system: "System ERP — moduł kadrowy",
    incident_summary: "Nieuprawniony dostęp do plików kadrowych przez stażystę",
    incident_description:
      "W dniu wczorajszym stażysta uzyskał dostęp do udziału sieciowego z plikami " +
      "kadrowymi 12 pracowników. Plik zawierał imię, nazwisko i numer PESEL. Dostęp " +
      "trwał około 30 minut, po czym został zablokowany przez administratora.",
    incident_detection_source: "INTERNAL_AUDIT",

    breach_type: ["CONFIDENTIALITY"],
    breach_cause: "HUMAN_ERROR",
    malicious_intent: false,

    affected_person_categories: ["EMPLOYEES"],
    affected_data_categories: ["IDENTIFICATION"],
    special_categories_art9: false,
    affected_persons_count_estimate: "12",
    affected_records_count_estimate: "12",
    children_involved: false,
    data_encrypted: false,
    data_pseudonymised: false,

    risk_justification:
      "Ryzyko niskie — dane były na wewnętrznym udziale sieciowym, dostęp krótki.",
    potential_consequences: ["LOSS_OF_CONFIDENTIALITY"],
    consequences_description: "Możliwa krótkotrwała utrata poufności danych kadrowych.",
    subjects_notified: true,

    containment_measures:
      "Natychmiastowa zmiana uprawnień stażysty oraz audit logów dostępu.",
    supervisory_authority_notified: false,

    consent_data_processing: true,
    declaration_truthfulness: true,

    ...overrides,
  };
}

function issuePaths(input: IncidentReportInput): string[] {
  const result = IncidentReportSchema.safeParse(input);
  if (result.success) {
    return [];
  }
  return result.error.issues.map((issue) => issue.path.join("."));
}

describe("IncidentReportSchema — baseline", () => {
  it("accepts a minimally valid input", () => {
    const result = IncidentReportSchema.safeParse(validInput());
    expect(result.success).toBe(true);
  });
});

describe("PRD-022 — Section J consent gate", () => {
  it("rejects when consent_data_processing is false", () => {
    const paths = issuePaths(validInput({ consent_data_processing: false }));
    expect(paths).toContain("consent_data_processing");
  });

  it("rejects when declaration_truthfulness is false", () => {
    const paths = issuePaths(validInput({ declaration_truthfulness: false }));
    expect(paths).toContain("declaration_truthfulness");
  });
});

describe("PRD-029 — 72h delay reason", () => {
  it("requires notification_delay_reason when detected > 72h ago", () => {
    const paths = issuePaths(
      validInput({ incident_detected_date: isoDateDaysAgo(5) }),
    );
    expect(paths).toContain("notification_delay_reason");
  });

  it("accepts when notification_delay_reason is filled in", () => {
    const result = IncidentReportSchema.safeParse(
      validInput({
        incident_detected_date: isoDateDaysAgo(5),
        notification_delay_reason:
          "Trwało wewnętrzne dochodzenie wymagające ustalenia zakresu naruszenia.",
      }),
    );
    expect(result.success).toBe(true);
  });
});

describe("PRD-030 — breach_cause OTHER requires detail", () => {
  it("rejects breach_cause=OTHER without detail", () => {
    const paths = issuePaths(
      validInput({ breach_cause: "OTHER" }),
    );
    expect(paths).toContain("breach_cause_detail");
  });

  it("accepts breach_cause=OTHER with detail", () => {
    const result = IncidentReportSchema.safeParse(
      validInput({
        breach_cause: "OTHER",
        breach_cause_detail: "Awaria dostawcy chmurowego.",
      }),
    );
    expect(result.success).toBe(true);
  });
});

describe("PRD-031 — subjects_notified=false requires reason", () => {
  it("rejects when subjects_notified=false and reason is missing", () => {
    const paths = issuePaths(validInput({ subjects_notified: false }));
    expect(paths).toContain("subjects_notification_reason");
  });

  it("accepts when subjects_notified=false and reason is provided", () => {
    const result = IncidentReportSchema.safeParse(
      validInput({
        subjects_notified: false,
        subjects_notification_reason: "Dane były zaszyfrowane.",
      }),
    );
    expect(result.success).toBe(true);
  });
});

describe("PRD-032 — identified reporter requires identity fields", () => {
  it("rejects identified mode without identity fields", () => {
    const paths = issuePaths(
      validInput({
        reporter_anonymous: false,
      }),
    );
    expect(paths).toEqual(
      expect.arrayContaining([
        "reporter_first_name",
        "reporter_last_name",
        "reporter_email",
        "reporter_role",
      ]),
    );
  });

  it("accepts identified mode with all identity fields populated", () => {
    const result = IncidentReportSchema.safeParse(
      validInput({
        reporter_anonymous: false,
        reporter_first_name: "Anna",
        reporter_last_name: "Kowalska",
        reporter_email: "anna.kowalska@example.com",
        reporter_role: "EMPLOYEE",
      }),
    );
    expect(result.success).toBe(true);
  });
});

describe("PRD-033 — supervisory_authority_notified requires non-future date", () => {
  it("rejects when notified=true and date is missing", () => {
    const paths = issuePaths(
      validInput({
        supervisory_authority_notified: true,
      }),
    );
    expect(paths).toContain("supervisory_notification_date");
  });

  it("rejects when notified=true and date is in the future", () => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const year = tomorrow.getFullYear();
    const month = String(tomorrow.getMonth() + 1).padStart(2, "0");
    const day = String(tomorrow.getDate()).padStart(2, "0");
    const future = `${year}-${month}-${day}`;
    const paths = issuePaths(
      validInput({
        supervisory_authority_notified: true,
        supervisory_notification_date: future,
      }),
    );
    expect(paths).toContain("supervisory_notification_date");
  });

  it("accepts when notified=true and date is today", () => {
    const result = IncidentReportSchema.safeParse(
      validInput({
        supervisory_authority_notified: true,
        supervisory_notification_date: todayIsoDate(),
      }),
    );
    expect(result.success).toBe(true);
  });
});

describe("PRD-034 — DPO conditional contact block", () => {
  it("rejects org_has_dpo=true without dpo fields", () => {
    const paths = issuePaths(
      validInput({
        org_has_dpo: true,
        controller_contact_name: undefined,
        controller_contact_email: undefined,
      }),
    );
    expect(paths).toEqual(
      expect.arrayContaining(["dpo_name", "dpo_email"]),
    );
  });

  it("rejects org_has_dpo=false without controller contact fields", () => {
    const paths = issuePaths(
      validInput({
        org_has_dpo: false,
        controller_contact_name: undefined,
        controller_contact_email: undefined,
      }),
    );
    expect(paths).toEqual(
      expect.arrayContaining([
        "controller_contact_name",
        "controller_contact_email",
      ]),
    );
  });
});
