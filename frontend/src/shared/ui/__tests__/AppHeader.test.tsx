/**
 * Tests for `AppHeader` — port-lovable-frontend-ui.
 *
 * The header now renders the UODOprep wordmark with a shield-with-checkmark
 * glyph plus a 5-item navigation. The previous Nowość announcement badge
 * is removed.
 */
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AppHeader } from "../AppHeader";

function renderHeader(): void {
  render(
    <MemoryRouter>
      <AppHeader />
    </MemoryRouter>,
  );
}

describe("<AppHeader>", () => {
  it("exposes the banner landmark", () => {
    renderHeader();
    expect(screen.getByRole("banner")).toBeInTheDocument();
  });

  it("renders the UODOprep wordmark", () => {
    renderHeader();
    expect(screen.getByText("UODOprep")).toBeInTheDocument();
  });

  it("renders the shield SVG glyph adjacent to the wordmark", () => {
    renderHeader();
    const banner = screen.getByRole("banner");
    const svg = banner.querySelector("svg");
    expect(svg).not.toBeNull();
    expect(svg?.getAttribute("aria-hidden")).toBe("true");
    expect(svg?.innerHTML).toContain("M16 3");
  });

  it("renders the 5-item navigation in document order", () => {
    renderHeader();
    const nav = screen.getByRole("navigation", { name: "Główna nawigacja" });
    const items = nav.querySelectorAll("a");
    const labels = Array.from(items).map((a) => a.textContent?.trim());
    expect(labels).toEqual([
      "Strona główna",
      "Jak to działa",
      "FAQ",
      "Panel IOD",
      "Zgłoś naruszenie",
    ]);
  });

  it("Zgłoś naruszenie CTA routes to /report", () => {
    renderHeader();
    const cta = screen.getByRole("link", { name: "Zgłoś naruszenie" });
    expect(cta).toHaveAttribute("href", "/report");
    expect(cta.className).toContain("bg-primary");
    expect(cta.className).toContain("shadow-civic-md");
  });

  it("Panel IOD link routes to /admin/login", () => {
    renderHeader();
    const link = screen.getByRole("link", { name: "Panel IOD" });
    expect(link).toHaveAttribute("href", "/admin/login");
  });

  it("Jak to działa link routes to /#jak-to-dziala", () => {
    renderHeader();
    const link = screen.getByRole("link", { name: "Jak to działa" });
    expect(link).toHaveAttribute("href", "/#jak-to-dziala");
  });

  it("FAQ link routes to /#faq", () => {
    renderHeader();
    const link = screen.getByRole("link", { name: "FAQ" });
    expect(link).toHaveAttribute("href", "/#faq");
  });

  it("renders no Nowość announcement badge", () => {
    const { container } = render(
      <MemoryRouter>
        <AppHeader />
      </MemoryRouter>,
    );
    expect(
      container.querySelector('[data-todo="changelog"]'),
    ).toBeNull();
    expect(screen.queryByText(/Nowość/)).not.toBeInTheDocument();
  });
});
