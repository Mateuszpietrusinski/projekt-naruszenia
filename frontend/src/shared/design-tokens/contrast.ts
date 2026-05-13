/**
 * WCAG 2.x contrast helpers for the design-tokens audit test.
 *
 * Responsibilities:
 *   - Convert an `oklch(L% C H)` author syntax string to an sRGB triplet
 *     using the OKLab → linear sRGB → gamma-encoded sRGB pipeline documented
 *     in CSS Color 4 (Björn Ottosson's Oklab matrices).
 *   - Compute WCAG 2.x relative luminance and the 2.x contrast ratio.
 *   - Provide a single entry point `wcagContrast(fg, bg)` that accepts either
 *     `oklch(...)` strings or `#rrggbb` hex strings.
 *
 * Intentionally library-free (no `culori`, no `color.js`) — the test must
 * run with zero new npm deps per the OpenSpec proposal.
 *
 * The matrices and formulas come from:
 *   https://www.w3.org/TR/css-color-4/#color-conversion-code  (CSS Color 4)
 *   https://bottosson.github.io/posts/oklab/                  (OKLab paper)
 */

/** Parsed sRGB triplet, each channel in the 0..1 range (linear after `srgbLinear`). */
export interface RgbTriplet {
  readonly r: number;
  readonly g: number;
  readonly b: number;
}

/**
 * Parse an `oklch(L% C H)` CSS string.
 *
 * Accepts the author syntax used in design-tokens.css:
 *   - `oklch(97% 0.012 233)`
 *   - `oklch(100% 0 250)`
 * Whitespace between components is tolerated; the alpha channel is ignored.
 */
function parseOklch(value: string): { l: number; c: number; h: number } {
  const match = value
    .trim()
    .match(/^oklch\(\s*([\d.]+)%\s+([\d.]+)\s+([\d.]+)\s*\)$/i);
  if (match === null) {
    throw new Error(`Not a recognised oklch() value: ${value}`);
  }
  // L is in % (0..100), the formula uses 0..1.
  const lRaw = match[1];
  const cRaw = match[2];
  const hRaw = match[3];
  if (lRaw === undefined || cRaw === undefined || hRaw === undefined) {
    throw new Error(`Malformed oklch() value: ${value}`);
  }
  return {
    l: Number.parseFloat(lRaw) / 100,
    c: Number.parseFloat(cRaw),
    h: Number.parseFloat(hRaw),
  };
}

/**
 * Convert OKLCH to OKLab (polar → cartesian).
 */
function oklchToOklab(l: number, c: number, h: number): {
  L: number;
  a: number;
  b: number;
} {
  const hRad = (h * Math.PI) / 180;
  return { L: l, a: c * Math.cos(hRad), b: c * Math.sin(hRad) };
}

/**
 * Convert OKLab to linear sRGB via the inverse OKLab matrices.
 *
 * Matrices are the documented CSS Color 4 constants (M1⁻¹ then M2⁻¹).
 */
function oklabToLinearSrgb(L: number, a: number, b: number): RgbTriplet {
  // M2⁻¹ — OKLab to LMS (non-linear).
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = L - 0.0894841775 * a - 1.291485548 * b;
  // Undo the cube root.
  const l = l_ ** 3;
  const m = m_ ** 3;
  const s = s_ ** 3;
  // M1⁻¹ — LMS to linear sRGB.
  return {
    r: 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    g: -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    b: -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  };
}

/**
 * Gamma-encode a single linear sRGB channel to the 0..1 gamma-corrected
 * range used by WCAG luminance and by the browser's pixel pipeline.
 */
function gammaEncode(channel: number): number {
  const clamped = Math.max(0, Math.min(1, channel));
  return clamped <= 0.0031308
    ? 12.92 * clamped
    : 1.055 * clamped ** (1 / 2.4) - 0.055;
}

/**
 * Convert any supported author syntax (`oklch(...)` or `#rrggbb`) to a
 * gamma-encoded sRGB triplet in the 0..1 range.
 */
export function toSrgb(value: string): RgbTriplet {
  if (value.startsWith("#")) {
    const hex = value.slice(1);
    if (hex.length !== 6) {
      throw new Error(`Only #rrggbb hex is supported: ${value}`);
    }
    const r = Number.parseInt(hex.slice(0, 2), 16) / 255;
    const g = Number.parseInt(hex.slice(2, 4), 16) / 255;
    const b = Number.parseInt(hex.slice(4, 6), 16) / 255;
    return { r, g, b };
  }
  const { l, c, h } = parseOklch(value);
  const { L, a, b } = oklchToOklab(l, c, h);
  const linear = oklabToLinearSrgb(L, a, b);
  return {
    r: gammaEncode(linear.r),
    g: gammaEncode(linear.g),
    b: gammaEncode(linear.b),
  };
}

/**
 * Compute WCAG 2.x relative luminance from gamma-encoded sRGB.
 * https://www.w3.org/TR/WCAG21/#dfn-relative-luminance
 */
function relativeLuminance({ r, g, b }: RgbTriplet): number {
  const linearise = (channel: number): number =>
    channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  const R = linearise(r);
  const G = linearise(g);
  const B = linearise(b);
  return 0.2126 * R + 0.7152 * G + 0.0722 * B;
}

/**
 * Compute the WCAG 2.x contrast ratio between two colors.
 *
 * Accepts `oklch(L% C H)` author syntax or `#rrggbb` hex. Returns a number
 * in the [1, 21] range — values ≥4.5 pass AA, ≥7 pass AAA, ≥3 pass focus
 * indicators (SC 2.4.13).
 */
export function wcagContrast(fg: string, bg: string): number {
  const l1 = relativeLuminance(toSrgb(fg));
  const l2 = relativeLuminance(toSrgb(bg));
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}
