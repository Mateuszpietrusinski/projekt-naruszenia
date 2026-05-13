/**
 * Schematic globe with EU stars — chore-landing-visual-richness.
 *
 * "Dane przechowywane w UE" trust-card glyph. Hand-authored 32 × 32 SVG: a
 * circle (globe) + a single inner horizontal arc (equator) + five star-dot
 * marks scattered around the upper hemisphere. Five dots is enough to read
 * as "stars" schematically without attempting the literal EU 12-star ring,
 * which would not fit cleanly in 32 px.
 *
 * `aria-hidden="true"` — decorative; the heading is the accessible name.
 */
import type { IconProps } from "./ShieldLockIcon";

/**
 * Inline globe + stars icon used on the "Dane przechowywane w UE" trust card.
 */
export function GlobeStarsIcon({ className }: IconProps): JSX.Element {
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
      {/* Globe outline */}
      <circle cx="16" cy="17" r="10" />
      {/* Equator (single horizontal great-circle line) */}
      <path d="M6 17h20" />
      {/* Vertical great-circle suggesting longitude curvature */}
      <path d="M16 7c3 2.6 4.5 6.1 4.5 10s-1.5 7.4-4.5 10c-3-2.6-4.5-6.1-4.5-10S13 9.6 16 7z" />
      {/* Five star dots scattered around the upper hemisphere (EU schematic) */}
      <circle cx="9" cy="6.5" r="0.9" fill="currentColor" />
      <circle cx="14" cy="3.5" r="0.9" fill="currentColor" />
      <circle cx="20" cy="3.8" r="0.9" fill="currentColor" />
      <circle cx="25" cy="7" r="0.9" fill="currentColor" />
      <circle cx="27.5" cy="11" r="0.9" fill="currentColor" />
    </svg>
  );
}
