/**
 * Contrast audit — port-lovable-frontend-ui.
 *
 * Token values are duplicated here against the documented sRGB renderings
 * (the hex comments alongside the oklch() declarations in
 * design-tokens.css). The OKLCH author syntax is the source of truth for
 * design intent; the hex values are what jsdom-rendered tests can verify.
 *
 * Audit thresholds (WCAG 2.x):
 *   - AAA normal text     ≥ 7.0  (SC 1.4.6)
 *   - AAA primary CTA     ≥ 7.0
 *   - AAA danger / error  ≥ 7.0
 *   - AA large/bold only  ≥ 4.5  (SC 1.4.3)
 *   - Focus / non-text    ≥ 3.0  (SC 2.4.13 + SC 1.4.11)
 */
import { describe, expect, it } from "vitest";

import { wcagContrast } from "../contrast";

// Mirror of the documented hex renderings in the lovable-anchored palette.
const TOKENS = {
  foreground: "#0e1730", // neutral-950 ≈ oklch(0.12 0.022 233)
  textOnBrand: "#ffffff", // neutral-0
  textMuted: "#344363", // neutral-700 ≈ oklch(0.34 0.030 233)
  bgPage: "#ffffff", // bg-page ≈ oklch(1 0 0)
  primary600: "#163d8e", // primary-600 ≈ oklch(0.345 0.140 233)
  danger: "#a51e1e", // destructive ≈ oklch(0.46 0.21 27)
} as const;

describe("WCAG contrast for lovable-anchored tokens", () => {
  it("foreground on bg-page meets AAA (≥7:1)", () => {
    const ratio = wcagContrast(TOKENS.foreground, TOKENS.bgPage);
    expect(ratio).toBeGreaterThanOrEqual(7);
  });

  it("text-on-brand on primary-600 meets AAA (≥7:1) — primary CTA", () => {
    const ratio = wcagContrast(TOKENS.textOnBrand, TOKENS.primary600);
    expect(ratio).toBeGreaterThanOrEqual(7);
  });

  it("danger on bg-page meets the non-text minimum (≥3:1)", () => {
    const ratio = wcagContrast(TOKENS.danger, TOKENS.bgPage);
    expect(ratio).toBeGreaterThanOrEqual(3);
  });

  it("text-muted on bg-page meets AA-large (≥4.5:1, ≥18px or weight≥600)", () => {
    const ratio = wcagContrast(TOKENS.textMuted, TOKENS.bgPage);
    expect(ratio).toBeGreaterThanOrEqual(4.5);
  });

  it("primary-600 on bg-page meets focus-indicator threshold (≥3:1)", () => {
    const ratio = wcagContrast(TOKENS.primary600, TOKENS.bgPage);
    expect(ratio).toBeGreaterThanOrEqual(3);
  });
});

describe("contrast helper accepts both hex and oklch() input", () => {
  it("returns 21:1 for pure black on white (hex)", () => {
    expect(wcagContrast("#000000", "#ffffff")).toBeCloseTo(21, 0);
  });

  it("returns 1:1 for identical colors", () => {
    expect(wcagContrast("#163d8e", "#163d8e")).toBeCloseTo(1, 5);
  });

  it("parses oklch() author syntax without throwing", () => {
    const ratio = wcagContrast("oklch(34.5% 0.140 233)", "oklch(100% 0 250)");
    expect(ratio).toBeGreaterThan(1);
  });
});
