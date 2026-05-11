/**
 * Component-level guarantee that `<IncidentSections>` translates backend
 * enum values into Polish short labels before rendering.
 *
 * The earlier bug: cells showed raw SCREAMING_SNAKE_CASE identifiers
 * ("Typ naruszenia: CONFIDENTIALITY"). This test fails if any such raw
 * value sneaks back into the rendered DOM for the seven enum fields.
 */
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { resetEnumLabelWarningsForTests } from "@/shared/i18n/displayLabels";

import { IncidentSections } from "../components/IncidentSections";
import type { IncidentDetail } from "../types";

/** Build a minimal valid IncidentDetail with every enum field populated. */
function makeDetail(overrides: Partial<IncidentDetail> = {}): IncidentDetail {
  return {
    public_id: "AHE-2026-001",
    status: "SUBMITTED",
    risk_level: "HIGH",
    report_date: "2026-05-11T10:00:00Z",
    org_name: "ACME Sp. z o.o.",
    report_type: "PRELIMINARY",
    reporter_role: "EMPLOYEE",
    breach_type: ["CONFIDENTIALITY", "AVAILABILITY"],
    breach_cause: "HUMAN_ERROR",
    data_categories: ["IDENTIFICATION", "CONTACT"],
    affected_persons_categories: ["EMPLOYEES", "CUSTOMERS"],
    consequences: ["FINANCIAL_LOSS", "REPUTATIONAL_DAMAGE"],
    audit_timeline: [],
    ...overrides,
  };
}

describe("IncidentSections — enum label translation", () => {
  afterEach(() => {
    resetEnumLabelWarningsForTests();
    vi.restoreAllMocks();
  });

  it("renders report_type as the Polish short label", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(screen.getByText("Wstępne")).toBeInTheDocument();
    expect(container.textContent).not.toContain("PRELIMINARY");
  });

  it("renders reporter_role as the Polish short label", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(screen.getByText("Pracownik")).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/\bEMPLOYEE\b/);
  });

  it("renders breach_type array as comma-joined Polish labels in input order", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(
      screen.getByText("Naruszenie poufności, Naruszenie dostępności"),
    ).toBeInTheDocument();
    expect(container.textContent).not.toContain("CONFIDENTIALITY");
    expect(container.textContent).not.toContain("AVAILABILITY");
  });

  it("renders breach_cause as the Polish short label", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(screen.getByText("Błąd ludzki")).toBeInTheDocument();
    expect(container.textContent).not.toContain("HUMAN_ERROR");
  });

  it("renders data_categories array as Polish labels", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(
      screen.getByText("Dane identyfikacyjne, Dane kontaktowe"),
    ).toBeInTheDocument();
    expect(container.textContent).not.toContain("IDENTIFICATION");
    expect(container.textContent).not.toContain("CONTACT,");
  });

  it("renders affected_persons_categories array as Polish labels", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(screen.getByText("Pracownicy, Klienci")).toBeInTheDocument();
    expect(container.textContent).not.toContain("EMPLOYEES");
  });

  it("renders consequences array as Polish labels", () => {
    const { container } = render(<IncidentSections detail={makeDetail()} />);
    expect(
      screen.getByText("Strata finansowa, Szkoda reputacyjna"),
    ).toBeInTheDocument();
    expect(container.textContent).not.toContain("FINANCIAL_LOSS");
    expect(container.textContent).not.toContain("REPUTATIONAL_DAMAGE");
  });

  it("falls back to the raw value AND warns once for an unknown enum value", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    render(
      <IncidentSections
        detail={makeDetail({ breach_cause: "MYSTERY_FUTURE_VALUE" })}
      />,
    );
    expect(screen.getByText("MYSTERY_FUTURE_VALUE")).toBeInTheDocument();
    expect(warn).toHaveBeenCalledTimes(1);
    expect(warn.mock.calls[0]?.[0]).toMatch(/MYSTERY_FUTURE_VALUE/);
  });

  it("omits the row entirely when the enum value is null", () => {
    render(
      <IncidentSections
        detail={makeDetail({
          breach_cause: null,
          breach_type: null,
          report_type: null,
          reporter_role: null,
        })}
      />,
    );
    // The "Przyczyna" label only appears next to a value — if the row
    // were rendered with null, the label would still appear.
    expect(screen.queryByText("Przyczyna")).not.toBeInTheDocument();
    expect(screen.queryByText("Typ naruszenia")).not.toBeInTheDocument();
    expect(screen.queryByText("Typ zgłoszenia")).not.toBeInTheDocument();
    expect(screen.queryByText("Rola")).not.toBeInTheDocument();
  });
});
