/**
 * Tests for `AppFooter` — port-lovable-frontend-ui.
 *
 * The footer now renders a 3-column upper band (brand · Podstawa prawna ·
 * Bezpieczeństwo) and a bottom bar with the dated copyright and the
 * "WCAG 2.2 AA · Polska wersja językowa" tagline. The previous
 * accessibility-statement / GDPR-notice navigation is intentionally
 * removed (lovable does not include those links; this is acceptable
 * since the static pages they pointed at were placeholders).
 */
/* global SVGElement */
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AppFooter } from "../AppFooter";

function renderFooter() {
  return render(
    <MemoryRouter>
      <AppFooter />
    </MemoryRouter>,
  );
}

describe("<AppFooter>", () => {
  it("exposes the contentinfo landmark", () => {
    renderFooter();
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
  });

  it("renders the UODOprep brand wordmark", () => {
    renderFooter();
    expect(screen.getByText("UODOprep")).toBeInTheDocument();
  });

  it("renders the Podstawa prawna column heading", () => {
    renderFooter();
    expect(
      screen.getByRole("heading", { name: "Podstawa prawna", level: 4 }),
    ).toBeInTheDocument();
  });

  it("renders the Bezpieczeństwo column heading", () => {
    renderFooter();
    expect(
      screen.getByRole("heading", { name: "Bezpieczeństwo", level: 4 }),
    ).toBeInTheDocument();
  });

  it("cites RODO Art. 33 in the Podstawa prawna list", () => {
    renderFooter();
    expect(
      screen.getByText(/RODO \(UE\) 2016\/679 — Art\. 33, 34/),
    ).toBeInTheDocument();
  });

  it("cites the EU data-residency commitment in the Bezpieczeństwo list", () => {
    renderFooter();
    expect(screen.getByText("Dane wyłącznie w UE")).toBeInTheDocument();
  });

  it("renders the dated copyright line in the bottom bar", () => {
    renderFooter();
    const year = new Date().getFullYear();
    expect(
      screen.getByText(new RegExp(`© ${year} UODOprep`)),
    ).toBeInTheDocument();
  });

  it("renders the WCAG / Polish-version tagline", () => {
    renderFooter();
    expect(
      screen.getByText("WCAG 2.2 AA · Polska wersja językowa"),
    ).toBeInTheDocument();
  });

  it("renders shield SVG glyphs marked aria-hidden", () => {
    const { container } = renderFooter();
    const svgs = container.querySelectorAll("svg");
    expect(svgs.length).toBeGreaterThanOrEqual(1);
    svgs.forEach((svg: SVGElement) => {
      expect(svg.getAttribute("aria-hidden")).toBe("true");
    });
  });
});
