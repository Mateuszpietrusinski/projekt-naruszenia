/**
 * Tests for `<Hero>` — port-lovable-frontend-ui.
 *
 * Covers: h1 canonical headline, RODO badge, primary CTA href + classes,
 * secondary anchor href, 3-stat dl with final values, breathing-orb
 * aria-hidden element.
 */
/* global HTMLElement */
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Hero } from "../Hero";

function renderHero(): HTMLElement {
  const { container } = render(
    <MemoryRouter>
      <Hero />
    </MemoryRouter>,
  );
  return container;
}

describe("<Hero>", () => {
  it("renders the canonical h1 headline", () => {
    renderHero();
    const heading = screen.getByRole("heading", { level: 1 });
    expect(heading.textContent ?? "").toContain(
      "Zgłoś naruszenie ochrony",
    );
    expect(heading.textContent ?? "").toContain("danych osobowych");
  });

  it("renders the RODO compliance badge above the h1", () => {
    renderHero();
    expect(
      screen.getByText("Zgodne z RODO Art. 33 i 34"),
    ).toBeInTheDocument();
  });

  it("primary CTA routes to /report with civic-md shadow", () => {
    renderHero();
    const cta = screen.getByRole("link", { name: /Rozpocznij zgłoszenie/ });
    expect(cta).toHaveAttribute("href", "/report");
    expect(cta.className).toContain("bg-primary-600");
    expect(cta.className).toContain("shadow-civic-md");
  });

  it("secondary anchor scrolls to #samoocena", () => {
    renderHero();
    const link = screen.getByRole("link", {
      name: "Sprawdź, czy to naruszenie",
    });
    expect(link).toHaveAttribute("href", "#samoocena");
  });

  it("renders the 3-stat dl with final values on first paint", () => {
    const container = renderHero();
    const dl = container.querySelector("dl");
    expect(dl).not.toBeNull();
    const dds = dl?.querySelectorAll("dd") ?? [];
    expect(dds).toHaveLength(3);
    expect(dds[0]?.textContent).toContain("14");
    expect(dds[0]?.textContent).toContain("842");
    expect(dds[1]?.textContent).toContain("72");
    expect(dds[2]?.textContent).toContain("brak");
  });

  it("renders the decorative orb element marked aria-hidden", () => {
    const container = renderHero();
    const orb = container.querySelector(".orb-breathe");
    expect(orb).not.toBeNull();
    expect(orb?.getAttribute("aria-hidden")).toBe("true");
  });
});
