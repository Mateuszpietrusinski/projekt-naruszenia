/**
 * Shield-with-central-lock keyhole — chore-landing-visual-richness.
 *
 * Anonimowość trust-card glyph. Hand-authored 32 × 32 SVG: outer shield
 * silhouette + small inner padlock body + circular keyhole. No fill, 2 px
 * stroke, `currentColor` so the parent controls hue (default `text-primary-600`,
 * `group-hover:text-accent-600` on the trust card).
 *
 * `aria-hidden="true"` — the trust-card heading is the accessible name; the
 * icon is decorative.
 */

/** Props for the inline icon — only `className` forwarded to the `<svg>`. */
export interface IconProps {
  /** Tailwind classes applied to the `<svg>` root (size + color). */
  readonly className?: string;
}

/**
 * Inline shield + lock keyhole icon used on the "Pełna anonimowość" trust card.
 */
export function ShieldLockIcon({ className }: IconProps): JSX.Element {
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
      {/* Shield silhouette (rounded apex, tapering point) */}
      <path d="M16 3 5 7v8c0 6.5 4.6 11.6 11 14 6.4-2.4 11-7.5 11-14V7L16 3z" />
      {/* Padlock body (rectangle inside the shield) */}
      <rect x="11.5" y="15" width="9" height="7" rx="1.2" />
      {/* Padlock shackle (semi-circle arc atop the body) */}
      <path d="M13.5 15v-2a2.5 2.5 0 0 1 5 0v2" />
      {/* Keyhole dot */}
      <circle cx="16" cy="18.5" r="0.9" />
    </svg>
  );
}
