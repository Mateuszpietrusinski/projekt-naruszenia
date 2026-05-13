/* global HTMLElement, HTMLInputElement, HTMLSelectElement, HTMLOptionElement */
/**
 * Vitest suite for the assembled `IncidentFormPage`.
 *
 * Smoke-renders the page inside the providers it needs and asserts:
 *  - The h1 reads "Formularz zgłoszenia" (port-lovable-frontend-ui shell).
 *  - At least 30 labelled form controls render across sections A–J.
 *  - The anonymous toggle controls visibility of the four identity fields.
 *  - The DPO toggle swaps the two contact blocks (controller ↔ dpo).
 *  - Every `<fieldset>` carries a visible `<legend>` (section grouping).
 *  - Every native input/select/textarea has an associated `<label>` (a
 *    structural axe-equivalent — `jest-axe` is not installed in this
 *    project; documented in the change report).
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { IncidentFormPage } from "../IncidentFormPage";

function renderPage(): void {
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false }, queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={["/report"]}>
        <IncidentFormPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("IncidentFormPage", () => {
  it("renders the top-level heading", () => {
    renderPage();
    expect(
      screen.getByRole("heading", { name: /Formularz zgłoszenia/iu, level: 1 }),
    ).toBeInTheDocument();
  });

  it("mounts at least 30 form controls", () => {
    renderPage();
    const inputs = document.querySelectorAll("input, select, textarea");
    expect(inputs.length).toBeGreaterThanOrEqual(30);
  });

  it("every input has an associated label or aria-label", () => {
    renderPage();
    const inputs = document.querySelectorAll<HTMLElement>(
      "input, select, textarea",
    );
    inputs.forEach((control) => {
      const id = control.getAttribute("id");
      const ariaLabel = control.getAttribute("aria-label");
      const ariaLabelledBy = control.getAttribute("aria-labelledby");
      let hasLabelEl = false;
      if (id) {
        hasLabelEl = document.querySelector(`label[for="${id}"]`) !== null;
      }
      // Also accept wrapping <label> ancestors (used by the checkbox lists).
      const wrappedByLabel = control.closest("label") !== null;
      expect(
        hasLabelEl || wrappedByLabel || ariaLabel || ariaLabelledBy,
      ).toBeTruthy();
    });
  });

  it("renders one <fieldset> with <legend> per section A–H, J", () => {
    renderPage();
    const fieldsets = document.querySelectorAll("fieldset");
    // 9 top-level sections + nested groups for breach_type / categories.
    expect(fieldsets.length).toBeGreaterThanOrEqual(9);
    fieldsets.forEach((fieldset) => {
      expect(fieldset.querySelector("legend")).not.toBeNull();
    });
  });

  it("hides identity fields when reporter_anonymous is true (default)", () => {
    renderPage();
    expect(document.querySelector("input[name='reporter_first_name']")).toBeNull();
    expect(document.querySelector("input[name='reporter_last_name']")).toBeNull();
    expect(document.querySelector("input[name='reporter_email']")).toBeNull();
    expect(document.querySelector("select[name='reporter_role']")).toBeNull();
  });

  it("reveals identity fields when reporter_anonymous is unchecked", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByLabelText(/Zgłoszenie anonimowe/u));
    expect(
      document.querySelector("input[name='reporter_first_name']"),
    ).not.toBeNull();
    expect(
      document.querySelector("input[name='reporter_last_name']"),
    ).not.toBeNull();
    expect(document.querySelector("input[name='reporter_email']")).not.toBeNull();
    expect(document.querySelector("select[name='reporter_role']")).not.toBeNull();
  });

  it("swaps controller-contact for DPO fields when org_has_dpo is checked", async () => {
    const user = userEvent.setup();
    renderPage();

    // Default: controller-contact block visible.
    expect(
      document.querySelector("input[name='controller_contact_name']"),
    ).not.toBeNull();
    expect(document.querySelector("input[name='dpo_name']")).toBeNull();

    await user.click(
      document.querySelector(
        "input[name='org_has_dpo']",
      ) as HTMLInputElement,
    );

    expect(document.querySelector("input[name='dpo_name']")).not.toBeNull();
    expect(
      document.querySelector("input[name='controller_contact_name']"),
    ).toBeNull();
  });

  it("renders three options on report_type with COMPLETE selected", () => {
    renderPage();
    const select = screen.getByLabelText(/Typ zgłoszenia/u) as HTMLSelectElement;
    const options = within(select).getAllByRole("option");
    expect(options.map((o) => (o as HTMLOptionElement).value)).toEqual([
      "PRELIMINARY",
      "COMPLETE",
      "SUPPLEMENTARY",
    ]);
    expect(select.value).toBe("COMPLETE");
  });
});
