/**
 * Tests for `<DpoCallout>` — port-lovable-frontend-ui.
 */
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { DpoCallout } from "../DpoCallout";

function renderCallout(): void {
  render(
    <MemoryRouter>
      <DpoCallout />
    </MemoryRouter>,
  );
}

describe("<DpoCallout>", () => {
  it("renders the heading", () => {
    renderCallout();
    expect(
      screen.getByRole("heading", { level: 2 }),
    ).toBeInTheDocument();
  });

  it("body references Art. 33 ust. 5 RODO", () => {
    renderCallout();
    expect(screen.getByText(/Art\. 33 ust\. 5/)).toBeInTheDocument();
  });

  it("renders an /admin/login link with CTA text 'Otwórz panel IOD'", () => {
    renderCallout();
    const link = screen.getByRole("link", { name: /Otwórz panel IOD/ });
    expect(link).toHaveAttribute("href", "/admin/login");
    expect(link.className).toContain("bg-primary-600");
    expect(link.className).toContain("shadow-civic-md");
  });

  it("section uses the tinted surface (primary-50 tint)", () => {
    const { container } = render(
      <MemoryRouter>
        <DpoCallout />
      </MemoryRouter>,
    );
    const card = container.querySelector(".bg-primary-50");
    expect(card).not.toBeNull();
  });
});
