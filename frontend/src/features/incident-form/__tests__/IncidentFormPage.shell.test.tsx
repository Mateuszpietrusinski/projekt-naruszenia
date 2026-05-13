/**
 * Tests for the `/report` page chrome — port-lovable-frontend-ui.
 *
 * Asserts the new shell (AppHeader + back-link + h1 + intro + 72h
 * callout + AppFooter) renders ABOVE the form body, and the form body
 * preserves its existing controls.
 */
/* global HTMLElement, Node */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { IncidentFormPage } from "../IncidentFormPage";

function renderPage(): HTMLElement {
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false }, queries: { retry: false } },
  });
  const { container } = render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={["/report"]}>
        <IncidentFormPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return container;
}

describe("/report shell — port-lovable-frontend-ui", () => {
  it("renders the AppHeader and AppFooter chrome", () => {
    renderPage();
    expect(screen.getByRole("banner")).toBeInTheDocument();
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
    expect(screen.getAllByText("UODOprep").length).toBeGreaterThanOrEqual(1);
  });

  it("renders the '← Powrót na stronę główną' back link pointing at /", () => {
    renderPage();
    const link = screen.getByRole("link", {
      name: /Powrót na stronę główną/,
    });
    expect(link).toHaveAttribute("href", "/");
  });

  it("renders the 'Formularz zgłoszenia' h1", () => {
    renderPage();
    expect(
      screen.getByRole("heading", { level: 1 }).textContent,
    ).toContain("Formularz zgłoszenia");
  });

  it("renders the 72h callout card with the bolded 'Termin 72 godzin' phrase", () => {
    const container = renderPage();
    const callout = container.querySelector(".border-l-4");
    expect(callout).not.toBeNull();
    const strong = callout?.querySelector("strong");
    expect(strong?.textContent).toContain("Termin 72 godzin");
    const svg = callout?.querySelector("svg");
    expect(svg?.getAttribute("aria-hidden")).toBe("true");
  });

  it("renders the <form> BELOW the callout in DOM order", () => {
    const container = renderPage();
    const callout = container.querySelector(".border-l-4");
    const form = container.querySelector("form");
    expect(form).not.toBeNull();
    expect(callout).not.toBeNull();
    if (callout && form) {
      const position = callout.compareDocumentPosition(form);
      expect(position & Node.DOCUMENT_POSITION_FOLLOWING).not.toBe(0);
    }
  });
});
