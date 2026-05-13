/**
 * Tests for the inline icon components — chore-landing-visual-richness.
 *
 * Asserts each of the four hand-authored 32 × 32 SVG icons:
 *   - renders an `<svg>` element with `viewBox="0 0 32 32"`
 *   - is decorative (`aria-hidden="true"`)
 *   - forwards a `className` prop to the `<svg>` root
 *   - uses `stroke="currentColor"` so the parent controls color
 */
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { GlobeStarsIcon } from "../GlobeStarsIcon";
import { ShieldLockIcon } from "../ShieldLockIcon";
import { Stopwatch72Icon } from "../Stopwatch72Icon";
import { UserXIcon } from "../UserXIcon";

const ICONS = [
  { name: "ShieldLockIcon", Component: ShieldLockIcon },
  { name: "GlobeStarsIcon", Component: GlobeStarsIcon },
  { name: "Stopwatch72Icon", Component: Stopwatch72Icon },
  { name: "UserXIcon", Component: UserXIcon },
] as const;

describe("inline icons (chore-landing-visual-richness)", () => {
  for (const { name, Component } of ICONS) {
    describe(`<${name}>`, () => {
      it("renders an <svg> root", () => {
        const { container } = render(<Component />);
        const svg = container.querySelector("svg");
        expect(svg).not.toBeNull();
      });

      it("uses the 32 × 32 viewBox", () => {
        const { container } = render(<Component />);
        const svg = container.querySelector("svg");
        expect(svg?.getAttribute("viewBox")).toBe("0 0 32 32");
      });

      it("is decorative (aria-hidden='true')", () => {
        const { container } = render(<Component />);
        const svg = container.querySelector("svg");
        expect(svg?.getAttribute("aria-hidden")).toBe("true");
      });

      it("forwards className to the <svg> root", () => {
        const { container } = render(<Component className="h-8 w-8 text-primary-600" />);
        const svg = container.querySelector("svg");
        expect(svg?.getAttribute("class")).toContain("h-8");
        expect(svg?.getAttribute("class")).toContain("w-8");
        expect(svg?.getAttribute("class")).toContain("text-primary-600");
      });

      it("uses currentColor stroke so parent controls hue", () => {
        const { container } = render(<Component />);
        const svg = container.querySelector("svg");
        expect(svg?.getAttribute("stroke")).toBe("currentColor");
      });
    });
  }
});
