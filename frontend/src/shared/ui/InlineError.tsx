/**
 * Accessible inline error renderer for a single form field.
 *
 * Renders a `<p role="alert">` so the message is announced by screen readers
 * as soon as it appears (PRD-024 / WCAG 2.1 SC 3.3.1). The caller supplies a
 * stable `id` so the parent `<Field>` can wire `aria-describedby` to it.
 */
import type { ReactNode } from "react";

export interface InlineErrorProps {
  /** Stable DOM id used by the field's `aria-describedby`. */
  id: string;
  /** Polish error message — usually a Zod or backend-422 issue. */
  children: ReactNode;
}

export function InlineError({ id, children }: InlineErrorProps): JSX.Element {
  return (
    <p
      id={id}
      role="alert"
      className="mt-1 text-sm text-red-700"
    >
      {children}
    </p>
  );
}
