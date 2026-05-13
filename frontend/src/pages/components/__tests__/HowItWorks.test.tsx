/**
 * Tests for `<HowItWorks>` — port-lovable-frontend-ui.
 */
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HowItWorks } from "../HowItWorks";

describe("<HowItWorks>", () => {
  it("is reachable via the #jak-to-dziala anchor with an h2 + three steps", () => {
    const { container } = render(<HowItWorks />);
    const section = container.querySelector("section#jak-to-dziala");
    expect(section).not.toBeNull();
    expect(
      screen.getByRole("heading", { level: 2 }).textContent,
    ).toContain("Jak to działa");
    const steps = section?.querySelectorAll("ol > li") ?? [];
    expect(steps).toHaveLength(3);
  });
});
