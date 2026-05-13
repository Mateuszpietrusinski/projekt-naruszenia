/**
 * Tests for `<TrustStrip>` — port-lovable-frontend-ui.
 */
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TrustStrip } from "../TrustStrip";

describe("<TrustStrip>", () => {
  it("renders four labelled trust items", () => {
    const { container } = render(<TrustStrip />);
    const labels = [
      "Anonimowe zgłoszenie",
      "Dane w UE",
      "72-godzinny termin",
      "Bez konta",
    ];
    for (const label of labels) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    // Every icon SVG is decorative.
    const svgs = container.querySelectorAll("svg");
    expect(svgs.length).toBeGreaterThanOrEqual(4);
    svgs.forEach((svg) => {
      expect(svg.getAttribute("aria-hidden")).toBe("true");
    });
  });
});
