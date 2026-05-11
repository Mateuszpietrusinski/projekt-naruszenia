/**
 * Read-only render of the full incident detail across sections A–J.
 *
 * Sections are collapsible (`<details>` / `<summary>`) so the admin can
 * scan the page and expand only what they need. Polish section titles
 * mirror the public form. Empty sections (every field null) are omitted.
 *
 * Each row uses a `<dl>` (definition list) for accessibility — screen
 * readers read "label: value" naturally.
 */
import type { ReactNode } from "react";

import {
  BREACH_CAUSE_LABELS,
  BREACH_TYPE_LABELS,
  DATA_CATEGORY_LABELS,
  PERSON_CATEGORY_LABELS,
  POTENTIAL_CONSEQUENCE_LABELS,
  REPORTER_ROLE_LABELS,
  REPORT_TYPE_LABELS,
  formatEnum,
  formatEnumList,
} from "@/shared/i18n/displayLabels";

import type { IncidentDetail } from "../types";

interface SectionBlock {
  /** In-page anchor id (e.g. `section-a`). */
  id: string;
  /** Polish heading. */
  title: string;
  /** List of `[label, value]` pairs to render. */
  rows: ReadonlyArray<[string, ReactNode | null | undefined]>;
}

/** Render a `[label, value]` pair, hiding rows whose value is empty. */
function renderRows(
  rows: ReadonlyArray<[string, ReactNode | null | undefined]>,
): JSX.Element[] | null {
  const renderable = rows.filter(([, value]) => {
    if (value === null || value === undefined) return false;
    if (typeof value === "string" && value.length === 0) return false;
    if (Array.isArray(value) && value.length === 0) return false;
    return true;
  });
  if (renderable.length === 0) return null;
  return renderable.map(([label, value]) => (
    <div key={label} className="flex flex-col gap-1 py-1 sm:flex-row sm:gap-3">
      <dt className="w-56 shrink-0 text-sm font-medium text-slate-700">{label}</dt>
      <dd className="text-sm text-slate-900">{value}</dd>
    </div>
  ));
}

/** Format a boolean as "Tak"/"Nie" with the empty-state fallback. */
function formatBool(value: boolean | undefined): string | null {
  if (value === undefined) return null;
  return value ? "Tak" : "Nie";
}

/** Format an array as a semicolon-separated string. */
function formatList(value: ReadonlyArray<string> | null | undefined): string | null {
  if (!value || value.length === 0) return null;
  return value.join("; ");
}

export interface IncidentSectionsProps {
  detail: IncidentDetail;
}

export function IncidentSections({ detail }: IncidentSectionsProps): JSX.Element {
  const blocks: ReadonlyArray<SectionBlock> = [
    {
      id: "section-a",
      title: "A. Metadane zgłoszenia",
      rows: [
        ["Numer zgłoszenia", detail.public_id],
        ["Data zgłoszenia", detail.report_date],
        ["Data wystąpienia naruszenia", detail.incident_occurred_date ?? null],
        ["Typ zgłoszenia", formatEnum(REPORT_TYPE_LABELS, detail.report_type, "REPORT_TYPE")],
      ],
    },
    {
      id: "section-b",
      title: "B. Zgłaszający",
      rows: [
        ["Zgłoszenie anonimowe", formatBool(detail.reporter_anonymous)],
        ["Imię", detail.reporter_first_name ?? null],
        ["Nazwisko", detail.reporter_last_name ?? null],
        ["Email", detail.reporter_email ?? null],
        ["Telefon", detail.reporter_phone ?? null],
        ["Rola", formatEnum(REPORTER_ROLE_LABELS, detail.reporter_role, "REPORTER_ROLE")],
      ],
    },
    {
      id: "section-c",
      title: "C. Administrator danych",
      rows: [
        ["Nazwa organizacji", detail.org_name],
        ["Adres", detail.org_address ?? null],
        ["NIP", detail.org_nip ?? null],
        ["IOD wyznaczony", formatBool(detail.org_has_dpo)],
        ["Kontakt – imię i nazwisko", detail.controller_contact_name ?? null],
        ["Kontakt – email", detail.controller_contact_email ?? null],
        ["IOD – imię i nazwisko", detail.dpo_name ?? null],
        ["IOD – email", detail.dpo_email ?? null],
        ["IOD – telefon", detail.dpo_phone ?? null],
      ],
    },
    {
      id: "section-d",
      title: "D. Opis naruszenia",
      rows: [
        ["Opis", detail.description ?? null],
        ["Lokalizacja", detail.incident_location ?? null],
      ],
    },
    {
      id: "section-e",
      title: "E. Kategoria naruszenia",
      rows: [
        ["Typ naruszenia", formatEnumList(BREACH_TYPE_LABELS, detail.breach_type, "BREACH_TYPE")],
        ["Przyczyna", formatEnum(BREACH_CAUSE_LABELS, detail.breach_cause, "BREACH_CAUSE")],
        ["Opis przyczyny", detail.breach_cause_detail ?? null],
      ],
    },
    {
      id: "section-f",
      title: "F. Dane objęte naruszeniem",
      rows: [
        ["Kategorie danych", formatEnumList(DATA_CATEGORY_LABELS, detail.data_categories, "DATA_CATEGORY")],
        ["Kategorie szczególne (Art. 9)", formatList(detail.special_categories)],
        [
          "Liczba osób, których dotyczy",
          detail.affected_persons_count ?? null,
        ],
        [
          "Kategorie osób",
          formatEnumList(PERSON_CATEGORY_LABELS, detail.affected_persons_categories, "PERSON_CATEGORY"),
        ],
      ],
    },
    {
      id: "section-g",
      title: "G. Skutki i ryzyko",
      rows: [
        ["Możliwe skutki", formatEnumList(POTENTIAL_CONSEQUENCE_LABELS, detail.consequences, "POTENTIAL_CONSEQUENCE")],
        ["Notatki o ryzyku", detail.risk_assessment_notes ?? null],
      ],
    },
    {
      id: "section-h",
      title: "H. Działania naprawcze",
      rows: [
        ["Środki podjęte", detail.remediation_measures ?? null],
        ["Środki zapobiegawcze", detail.preventive_measures ?? null],
      ],
    },
    {
      id: "section-i",
      title: "I. Zawiadomienie UODO i osób",
      rows: [
        [
          "Zgłoszono do UODO",
          formatBool(detail.supervisory_authority_notified),
        ],
        [
          "Data zgłoszenia do UODO",
          detail.supervisory_notification_date ?? null,
        ],
        [
          "Powiadomiono osoby",
          formatBool(detail.subjects_notified),
        ],
        [
          "Powód braku powiadomienia osób",
          detail.subjects_notification_reason ?? null,
        ],
      ],
    },
    {
      id: "section-j",
      title: "J. Notatki wewnętrzne",
      rows:
        detail.notes && detail.notes.length > 0
          ? detail.notes.map<[string, string]>((note, index) => [
              `Notatka #${index + 1}`,
              note,
            ])
          : [["Notatki", null]],
    },
  ];

  return (
    <div className="space-y-2">
      {blocks.map((block) => {
        const rows = renderRows(block.rows);
        if (rows === null) return null;
        return (
          <details
            key={block.id}
            id={block.id}
            open
            className="rounded-md border border-slate-200 bg-white"
          >
            <summary className="cursor-pointer rounded-md px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600">
              {block.title}
            </summary>
            <dl className="space-y-1 border-t border-slate-100 px-4 py-3">
              {rows}
            </dl>
          </details>
        );
      })}
    </div>
  );
}
