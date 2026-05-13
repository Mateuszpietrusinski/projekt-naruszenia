/**
 * Tests for `<AfterSubmit>` — port-lovable-frontend-ui.
 */
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AfterSubmit } from "../AfterSubmit";

describe("<AfterSubmit>", () => {
  it("renders the heading and four numbered steps", () => {
    const { container } = render(<AfterSubmit />);
    const section = container.querySelector("section#po-wyslaniu");
    expect(section).not.toBeNull();
    expect(
      screen.getByRole("heading", { level: 2 }).textContent,
    ).toContain("Co się stanie po wysłaniu");
    const items = section?.querySelectorAll("ol > li") ?? [];
    expect(items).toHaveLength(4);
  });

  it("references the canonical phrases across the four steps", () => {
    const { container } = render(<AfterSubmit />);
    const text = container.textContent ?? "";
    expect(text).toContain("numer referencyjny");
    expect(text).toContain("24 godzin");
    expect(text).toContain("72 godzin");
    expect(text).toContain("UODO");
  });
});
