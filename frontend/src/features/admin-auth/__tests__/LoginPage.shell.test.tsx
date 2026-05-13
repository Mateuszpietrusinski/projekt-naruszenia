/**
 * Tests for the `/admin/login` page chrome — port-lovable-frontend-ui.
 *
 * Asserts the new shell (SkipToMain + AppHeader + centered card with
 * Panel IOD headline + shield-lock glyph + AppFooter) renders, and the
 * existing form fields are still present with the new styling. Auth
 * wiring tests live elsewhere — this suite covers only chrome.
 */
/* global HTMLElement */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { AuthProvider } from "../state/AuthContext";
import { LoginPage } from "../components/LoginPage";

vi.mock("../api/login", () => ({
  loginRequest: vi.fn(),
}));

function renderPage(): HTMLElement {
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false }, queries: { retry: false } },
  });
  const { container } = render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={["/admin/login"]}>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return container;
}

describe("/admin/login shell — port-lovable-frontend-ui", () => {
  it("renders the AppHeader and AppFooter chrome", () => {
    renderPage();
    expect(screen.getByRole("banner")).toBeInTheDocument();
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
  });

  it("renders the 'Panel IOD' h1 headline", () => {
    renderPage();
    expect(
      screen.getByRole("heading", { level: 1, name: "Panel IOD" }),
    ).toBeInTheDocument();
  });

  it("renders the subtitle 'Wyłącznie dla Inspektorów Ochrony Danych'", () => {
    renderPage();
    expect(
      screen.getByText("Wyłącznie dla Inspektorów Ochrony Danych"),
    ).toBeInTheDocument();
  });

  it("renders an inline shield-lock SVG glyph adjacent to the headline", () => {
    const container = renderPage();
    const main = container.querySelector("main");
    const svgs = main?.querySelectorAll("svg") ?? [];
    expect(svgs.length).toBeGreaterThanOrEqual(1);
    expect(svgs[0]?.getAttribute("aria-hidden")).toBe("true");
  });

  it("wraps the form inside a card with civic-md shadow + rounded-xl border", () => {
    const container = renderPage();
    const card = container.querySelector("main .shadow-civic-md");
    expect(card).not.toBeNull();
    expect(card?.className).toContain("rounded-xl");
    expect(card?.className).toContain("border-border");
  });

  it("renders the email and password inputs with the lovable styling", () => {
    renderPage();
    const email = screen.getByLabelText("Adres e-mail");
    const password = screen.getByLabelText("Hasło");
    expect(email).toHaveAttribute("type", "email");
    expect(password).toHaveAttribute("type", "password");
    expect(email.className).toContain("border-border");
    expect(email.className).toContain("bg-surface");
  });
});
