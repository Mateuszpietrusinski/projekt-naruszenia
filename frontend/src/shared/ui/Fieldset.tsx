/**
 * Section wrapper used by every form sub-component.
 *
 * Renders a native `<fieldset>` with a visible `<legend>` so screen readers
 * announce the section name when focus first enters one of its inputs
 * (PRD-024 / WCAG 2.1 SC 1.3.1). The `id` is exposed as an in-page anchor
 * target for the skip-link in `IncidentFormPage`.
 */
import type { ReactNode } from "react";

export interface FieldsetProps {
  /** Polish section heading rendered inside `<legend>`. */
  legend: string;
  /** In-page anchor id (e.g. `section-a`). */
  id: string;
  /** Section content — typically a stack of `<Field>` instances. */
  children: ReactNode;
}

export function Fieldset({ legend, id, children }: FieldsetProps): JSX.Element {
  return (
    <fieldset
      id={id}
      className="mt-8 scroll-mt-20 rounded-md border border-slate-200 bg-white p-5"
    >
      <legend className="float-left w-full pb-3 text-lg font-semibold text-slate-900">
        {legend}
      </legend>
      <div className="clear-both space-y-4">{children}</div>
    </fieldset>
  );
}
