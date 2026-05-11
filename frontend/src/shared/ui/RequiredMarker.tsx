/**
 * Tiny visual marker for required form fields.
 *
 * Renders a red `*` with `aria-label="wymagane"` so sighted users see the
 * asterisk and screen readers announce "wymagane" — both required by
 * WCAG 2.1 SC 3.3.2 (Labels or Instructions).
 *
 * The wrapping `Field` primitive places this next to the `<label>` so the
 * marker is part of the labelled accessible name.
 */
export function RequiredMarker(): JSX.Element {
  return (
    <span
      aria-label="wymagane"
      title="wymagane"
      className="ml-1 text-red-600"
    >
      *
    </span>
  );
}
