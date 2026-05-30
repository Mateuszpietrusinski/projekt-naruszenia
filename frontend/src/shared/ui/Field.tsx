/* global HTMLElement */
/**
 * Labelled form-field wrapper enforcing the WCAG 2.1 AA label/error contract.
 *
 * Responsibilities:
 *  - Render a visible `<label htmlFor>` (mandatory — no escape hatch).
 *  - Render an asterisk marker via `<RequiredMarker>` when `required`.
 *  - Render an optional Polish `hint` line under the input.
 *  - Render an `<InlineError>` with a stable `id` when `error` is set.
 *  - Wire the child input via `React.cloneElement` so it carries
 *    `id={htmlFor}`, `aria-invalid={!!error}` and `aria-describedby={errorId}`
 *    without each caller re-implementing the boilerplate.
 *
 * The single child MUST be a native form control (`<input>`, `<select>`,
 * `<textarea>`) or a component that forwards those props onto a native
 * control. Anything else will fail accessibility audits.
 */
import { Children, cloneElement, isValidElement } from "react";
import type { HTMLAttributes, ReactElement, ReactNode } from "react";

import { InlineError } from "./InlineError";
import { RequiredMarker } from "./RequiredMarker";

export interface FieldProps {
  /** Polish label rendered inside `<label htmlFor={htmlFor}>`. */
  label: string;
  /** Stable DOM id shared by `<label htmlFor>` and the input's `id`. */
  htmlFor: string;
  /** When true, a visible `*` marker is rendered next to the label. */
  required?: boolean | undefined;
  /** Polish field-level error; absence means the field is currently valid. */
  error?: string | undefined;
  /** Optional Polish hint rendered under the input. */
  hint?: string | undefined;
  /** The single child input/select/textarea. */
  children: ReactNode;
}

/** Augmented props the wrapped input will receive after cloning. */
type ChildInputProps = HTMLAttributes<HTMLElement> & {
  id?: string;
  name?: string;
  required?: boolean;
  "aria-invalid"?: boolean;
  "aria-describedby"?: string;
  "aria-required"?: boolean;
};

export function Field({
  label,
  htmlFor,
  required = false,
  error,
  hint,
  children,
}: FieldProps): JSX.Element {
  const child = Children.only(children);
  if (!isValidElement(child)) {
    throw new Error("Field expects exactly one form-control child element.");
  }

  const errorId = error ? `${htmlFor}-error` : undefined;
  const hintId = hint ? `${htmlFor}-hint` : undefined;
  const describedBy = [errorId, hintId].filter(Boolean).join(" ") || undefined;

  const childWithA11y = cloneElement(child as ReactElement<ChildInputProps>, {
    id: htmlFor,
    "aria-invalid": Boolean(error),
    ...(describedBy !== undefined ? { "aria-describedby": describedBy } : {}),
    ...(required ? { "aria-required": true, required: true } : {}),
  });

  return (
    <div>
      <label
        htmlFor={htmlFor}
        className="block text-sm font-medium text-slate-800"
      >
        {label}
        {required ? <RequiredMarker /> : null}
      </label>
      <div className="mt-1">{childWithA11y}</div>
      {hint && hintId ? (
        <small id={hintId} className="mt-1 block text-xs text-slate-600">
          {hint}
        </small>
      ) : null}
      {error && errorId ? <InlineError id={errorId}>{error}</InlineError> : null}
    </div>
  );
}
