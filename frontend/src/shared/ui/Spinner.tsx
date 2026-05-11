/**
 * Minimal SVG spinner used by buttons and protected-route fallbacks.
 *
 * Renders an accessible spinner: a visible animation plus a hidden
 * `aria-label` (Polish: "ładowanie") so screen readers announce that
 * something is loading. The component is purely presentational — it does
 * not own loading state.
 */
export interface SpinnerProps {
  /** Width / height in px. Defaults to 16 (button-inline size). */
  size?: number | undefined;
  /** Polish hidden label. Defaults to "Ładowanie". */
  label?: string | undefined;
}

export function Spinner({ size = 16, label = "Ładowanie" }: SpinnerProps): JSX.Element {
  return (
    <span
      role="status"
      aria-live="polite"
      className="inline-flex items-center"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        width={size}
        height={size}
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="animate-spin"
        aria-hidden="true"
      >
        <path d="M21 12a9 9 0 1 1-6.219-8.56" />
      </svg>
      <span className="sr-only">{label}</span>
    </span>
  );
}
