/**
 * Tests for `SkipToMain` — port-lovable-frontend-ui.
 */
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SkipToMain } from "../SkipToMain";

describe("<SkipToMain>", () => {
  it("renders a link to #tresc with the Polish copy", () => {
    render(<SkipToMain />);
    const link = screen.getByRole("link", { name: "Przejdź do treści" });
    expect(link).toBeInTheDocument();
    expect(link).toHaveAttribute("href", "#tresc");
  });

  it("is visually hidden by default via the sr-only utility", () => {
    render(<SkipToMain />);
    const link = screen.getByRole("link");
    expect(link.className).toMatch(/sr-only/);
  });
});
