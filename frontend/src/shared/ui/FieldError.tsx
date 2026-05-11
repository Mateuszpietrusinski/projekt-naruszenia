/**
 * Field-level error renderer for admin forms.
 *
 * Mirrors `<InlineError>` from the public-form bundle but lives in a
 * separate file because the admin panel's design.md §D11 explicitly names
 * it as the linkage point for `aria-describedby` on PATCH-form fields.
 *
 * Renders `<p role="alert">` so the message is announced as soon as it
 * appears. Caller owns the stable `id`.
 */
import type { ReactNode } from "react";

export interface FieldErrorProps {
  /** Stable DOM id wired into the input's `aria-describedby`. */
  id: string;
  /** Polish error message. */
  children: ReactNode;
}

export function FieldError({ id, children }: FieldErrorProps): JSX.Element {
  return (
    <p id={id} role="alert" className="mt-1 text-sm text-red-700">
      {children}
    </p>
  );
}
