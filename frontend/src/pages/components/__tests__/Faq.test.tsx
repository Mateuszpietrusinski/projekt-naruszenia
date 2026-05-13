/**
 * Tests for `<Faq>` — port-lovable-frontend-ui.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { Faq } from "../Faq";

describe("<Faq>", () => {
  it("renders the heading and six native details accordion items", () => {
    const { container } = render(<Faq />);
    const section = container.querySelector("section#faq");
    expect(section).not.toBeNull();
    expect(
      screen.getByRole("heading", { level: 2 }).textContent,
    ).toContain("Najczęściej zadawane pytania");
    const detailsElements = section?.querySelectorAll("details.faq") ?? [];
    expect(detailsElements).toHaveLength(6);
  });

  it("opens the first details element when its summary is clicked", async () => {
    const user = userEvent.setup();
    const { container } = render(<Faq />);
    const firstDetails = container.querySelector("details.faq");
    expect(firstDetails).not.toBeNull();
    expect(firstDetails?.hasAttribute("open")).toBe(false);
    const summary = firstDetails?.querySelector("summary");
    if (!summary) throw new Error("summary missing");
    await user.click(summary);
    expect(firstDetails?.hasAttribute("open")).toBe(true);
  });
});
