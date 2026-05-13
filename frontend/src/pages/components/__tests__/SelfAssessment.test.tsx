/* global localStorage, sessionStorage, HTMLInputElement */
/**
 * Tests for `<SelfAssessment>` — chore-landing-enhanced.
 *
 * Mirrors every Gherkin scenario from
 * `openspec/changes/chore-landing-enhanced/specs/frontend-self-assessment/spec.md`.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { SelfAssessment } from "../SelfAssessment";

function renderSelfAssessment(): void {
  render(
    <MemoryRouter>
      <SelfAssessment />
    </MemoryRouter>,
  );
}

describe("<SelfAssessment>", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  afterEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  describe("structural contract", () => {
    it("renders the heading and three fieldsets in DOM order", () => {
      renderSelfAssessment();
      expect(
        screen.getByRole("heading", {
          level: 2,
          name: "Czy to naruszenie? Sprawdź w 3 krokach.",
        }),
      ).toBeInTheDocument();
      const legends = screen.getAllByText(/^Krok [123]/);
      expect(legends.map((l) => l.textContent)).toEqual([
        "Krok 1 — Co się stało?",
        "Krok 2 — Jakie dane?",
        "Krok 3 — Czy dane były zaszyfrowane?",
      ]);
    });

    it("Krok 1 contains exactly five checkbox inputs", () => {
      renderSelfAssessment();
      const checkboxes = document.querySelectorAll<HTMLInputElement>(
        'input[name="self-assessment-step1"]',
      );
      expect(checkboxes).toHaveLength(5);
      for (const cb of checkboxes) {
        expect(cb.type).toBe("checkbox");
      }
    });

    it("Krok 2 contains exactly six checkbox inputs", () => {
      renderSelfAssessment();
      const checkboxes = document.querySelectorAll<HTMLInputElement>(
        'input[name="self-assessment-step2"]',
      );
      expect(checkboxes).toHaveLength(6);
      for (const cb of checkboxes) {
        expect(cb.type).toBe("checkbox");
      }
    });

    it("Krok 3 contains exactly three radio inputs sharing a name attribute", () => {
      renderSelfAssessment();
      const radios = document.querySelectorAll<HTMLInputElement>(
        'input[name="self-assessment-step3"]',
      );
      expect(radios).toHaveLength(3);
      for (const r of radios) {
        expect(r.type).toBe("radio");
      }
    });

    it("renders a <section> labelled by the H2 — anchor id lives on the HomePage wrapper", () => {
      const { container } = render(
        <MemoryRouter>
          <SelfAssessment />
        </MemoryRouter>,
      );
      const section = container.querySelector("section");
      expect(section).not.toBeNull();
      expect(section?.getAttribute("aria-labelledby")).toBe(
        "self-assessment-heading",
      );
    });
  });

  describe("incomplete selections", () => {
    it("does not render the outcome panel before all steps have a selection", () => {
      renderSelfAssessment();
      const outcome = screen.getByTestId("self-assessment-outcome");
      expect(outcome.textContent ?? "").toBe("");
      expect(
        screen.queryByText(
          /Wynik nie zastępuje opinii Inspektora Ochrony Danych/,
        ),
      ).not.toBeInTheDocument();
    });

    it("Krok 1 only — outcome remains suppressed", async () => {
      const user = userEvent.setup();
      renderSelfAssessment();
      await user.click(
        screen.getByLabelText("Nieautoryzowany dostęp do danych"),
      );
      const outcome = screen.getByTestId("self-assessment-outcome");
      expect(outcome.textContent ?? "").toBe("");
    });
  });

  describe("internal-only outcome path", () => {
    it("K1+K2 with K3=encrypted_safe shows the internal-only headline", async () => {
      const user = userEvent.setup();
      renderSelfAssessment();
      await user.click(
        screen.getByLabelText("Nieautoryzowany dostęp do danych"),
      );
      await user.click(
        screen.getByLabelText("Dane finansowe (numery kont, karty)"),
      );
      await user.click(screen.getByLabelText("Tak, klucz jest bezpieczny"));
      expect(
        screen.getByRole("heading", {
          level: 3,
          name: "Może to nie być naruszenie wymagające zgłoszenia do UODO.",
        }),
      ).toBeInTheDocument();
      const cta = screen.getByRole("link", { name: /Zgłoś wewnętrznie/ });
      expect(cta).toHaveAttribute("href", "/report");
    });
  });

  describe("probable-uodo outcome path", () => {
    it("K1+K2 with K3=exposed shows the probable-notify headline and 72h body", async () => {
      const user = userEvent.setup();
      renderSelfAssessment();
      await user.click(
        screen.getByLabelText("Kradzież urządzenia (laptop, nośnik)"),
      );
      await user.click(screen.getByLabelText("Dane zdrowotne"));
      await user.click(screen.getByLabelText("Nie, dostęp był możliwy"));
      expect(
        screen.getByRole("heading", {
          level: 3,
          name: "Prawdopodobnie powinieneś/naś zgłosić naruszenie do UODO.",
        }),
      ).toBeInTheDocument();
      const cta = screen.getByRole("link", {
        name: /Otwórz formularz zgłoszeniowy/,
      });
      expect(cta).toHaveAttribute("href", "/report");
      expect(screen.getByText(/72 godzin/)).toBeInTheDocument();
    });

    it("K3=unknown still routes to probable-uodo (because not 'encrypted_safe')", async () => {
      const user = userEvent.setup();
      renderSelfAssessment();
      await user.click(screen.getByLabelText("Utrata lub zniszczenie danych"));
      await user.click(screen.getByLabelText("Imiona i nazwiska"));
      await user.click(screen.getByLabelText("Nie wiem"));
      expect(
        screen.getByRole("heading", {
          level: 3,
          name: "Prawdopodobnie powinieneś/naś zgłosić naruszenie do UODO.",
        }),
      ).toBeInTheDocument();
    });
  });

  describe("disclaimer", () => {
    it("renders the IOD disclaimer on every outcome", async () => {
      const user = userEvent.setup();
      renderSelfAssessment();
      await user.click(screen.getByLabelText("Przypadkowe ujawnienie danych"));
      await user.click(screen.getByLabelText("Inne"));
      await user.click(screen.getByLabelText("Tak, klucz jest bezpieczny"));
      expect(
        screen.getByText(
          /Wynik nie zastępuje opinii Inspektora Ochrony Danych/,
        ),
      ).toBeInTheDocument();
    });
  });

  describe("no persistence", () => {
    it("does not write to localStorage or sessionStorage", async () => {
      const user = userEvent.setup();
      renderSelfAssessment();
      await user.click(
        screen.getByLabelText("Nieautoryzowany dostęp do danych"),
      );
      await user.click(screen.getByLabelText("Imiona i nazwiska"));
      await user.click(screen.getByLabelText("Nie, dostęp był możliwy"));
      expect(localStorage.length).toBe(0);
      expect(sessionStorage.length).toBe(0);
    });
  });

  describe("accessibility", () => {
    it("exposes aria-live polite on the outcome container", () => {
      renderSelfAssessment();
      const outcome = screen.getByTestId("self-assessment-outcome");
      expect(outcome).toHaveAttribute("aria-live", "polite");
    });
  });
});
