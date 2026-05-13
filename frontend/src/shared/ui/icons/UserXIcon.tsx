/**
 * User silhouette with a small X overlay — chore-landing-visual-richness.
 *
 * "Bez zakładania konta" trust-card glyph. Hand-authored 32 × 32 SVG: a
 * circular head + a rounded-shoulder torso + a small X cross in the
 * bottom-right corner indicating "no account / not required".
 *
 * `aria-hidden="true"` — decorative; the heading is the accessible name.
 */
import type { IconProps } from "./ShieldLockIcon";

/**
 * Inline user-x icon used on the "Bez zakładania konta" trust card.
 */
export function UserXIcon({ className }: IconProps): JSX.Element {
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
      {/* Head — circle in the upper-left of the field */}
      <circle cx="12" cy="11" r="5" />
      {/* Torso — rounded shoulder line */}
      <path d="M3 28v-2.5C3 22 7 19 12 19s9 3 9 6.5V28" />
      {/* X overlay in the bottom-right corner */}
      <path d="M22 22l6 6" />
      <path d="M28 22l-6 6" />
    </svg>
  );
}
