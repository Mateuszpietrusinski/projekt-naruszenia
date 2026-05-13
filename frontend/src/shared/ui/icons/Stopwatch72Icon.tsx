/**
 * Stopwatch with 72-marker indication — chore-landing-visual-richness.
 *
 * "Termin 72 godzin" trust-card glyph. Hand-authored 32 × 32 SVG: a clock
 * face (circle), a crown stem on top, a side button, and a single clock
 * hand pointing roughly to the "4 o'clock" position (the 72-hour metaphor
 * in a 12-hour-face). The geometry is cramped enough that no "72" text
 * label is rendered inside — the trust-card heading carries the literal
 * "72 godzin" so the icon stays purely glyphic.
 *
 * `aria-hidden="true"` — decorative; the heading is the accessible name.
 */
import type { IconProps } from "./ShieldLockIcon";

/**
 * Inline stopwatch icon used on the "Termin 72 godzin" trust card.
 */
export function Stopwatch72Icon({ className }: IconProps): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 32 32"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      {/* Crown stem (small rectangle perched on top of the face) */}
      <path d="M14 3.5h4" />
      <path d="M16 3.5v3" />
      {/* Side button at top-right of the face */}
      <path d="M23.5 7.8l1.8-1.8" />
      {/* Clock face */}
      <circle cx="16" cy="18" r="10" />
      {/* Hour marker tick — 12 o'clock (top of face) */}
      <path d="M16 9.5v1.5" />
      {/* Single hand pointing to ~4 o'clock (72-hour metaphor) */}
      <path d="M16 18l5 3" />
      {/* Centre pivot */}
      <circle cx="16" cy="18" r="0.9" fill="currentColor" />
    </svg>
  );
}
