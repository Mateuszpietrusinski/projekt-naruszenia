/**
 * Section G — Skutki i ryzyko.
 *
 * Renders the risk justification narrative (`risk_justification`), the
 * potential-consequences multiselect, the consequences description, and
 * the `subjects_notified` toggle with its PRD-031 conditional reason
 * textarea.
 *
 * `risk_level` is intentionally not collected from the user — the backend
 * computes it via ENISA Severity (DPC×EI×CB) and returns it as
 * `computed_risk_level` in the 201 response.
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";
import { InlineError } from "@/shared/ui/InlineError";
import { RequiredMarker } from "@/shared/ui/RequiredMarker";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import { POTENTIAL_CONSEQUENCE_OPTIONS } from "../schemas/enums";

import { checkboxClasses, textareaClasses } from "./formControlClasses";

export function SectionG_Risk(): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const subjectsNotified = useWatch({ control, name: "subjects_notified" });
  const consequencesError = errors.potential_consequences?.message;
  const consequencesErrorId = consequencesError
    ? "potential_consequences-error"
    : undefined;

  return (
    <Fieldset id="section-g" legend="G. Skutki i ryzyko">
      <Field
        label="Uzasadnienie oceny ryzyka"
        htmlFor="risk_justification"
        required
        error={errors.risk_justification?.message}
        hint="30–2000 znaków. Opisz metodykę oceny ryzyka (np. ENISA: DPC, EI, CB)."
      >
        <textarea
          rows={6}
          maxLength={2000}
          className={textareaClasses}
          {...register("risk_justification")}
        />
      </Field>

      <fieldset
        role="group"
        aria-describedby={consequencesErrorId}
        aria-invalid={Boolean(consequencesError)}
      >
        <legend className="text-sm font-medium text-slate-800">
          Potencjalne skutki naruszenia dla osób fizycznych<RequiredMarker />
        </legend>
        <div className="mt-2 grid grid-cols-1 gap-2 md:grid-cols-2">
          {POTENTIAL_CONSEQUENCE_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-slate-800"
            >
              <input
                type="checkbox"
                value={option.value}
                className={checkboxClasses}
                {...register("potential_consequences")}
              />
              <span>{option.label}</span>
            </label>
          ))}
        </div>
        {consequencesError && consequencesErrorId ? (
          <InlineError id={consequencesErrorId}>{consequencesError}</InlineError>
        ) : null}
      </fieldset>

      <Field
        label="Opisowe rozwinięcie skutków dla osób fizycznych"
        htmlFor="consequences_description"
        required
        error={errors.consequences_description?.message}
        hint="20–2000 znaków."
      >
        <textarea
          rows={4}
          maxLength={2000}
          className={textareaClasses}
          {...register("consequences_description")}
        />
      </Field>

      <div>
        <label htmlFor="subjects_notified" className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800">
          <input
            type="checkbox"
            id="subjects_notified"
            className={checkboxClasses}
            aria-invalid={Boolean(errors.subjects_notified)}
            aria-describedby={errors.subjects_notified ? "subjects_notified-error" : undefined}
            {...register("subjects_notified")}
          />
          <span>Czy osoby, których dane dotyczą, zostały (lub zostaną) powiadomione (art. 34 RODO)?</span>
        </label>
        {errors.subjects_notified?.message && (
          <InlineError id="subjects_notified-error">{errors.subjects_notified.message}</InlineError>
        )}
      </div>

      {!subjectsNotified ? (
        <Field
          label="Uzasadnienie braku powiadomienia osób"
          htmlFor="subjects_notification_reason"
          required
          error={errors.subjects_notification_reason?.message}
          hint='Np. "Dane były zaszyfrowane; ryzyko dla osób jest niskie". Maksymalnie 1000 znaków.'
        >
          <textarea
            rows={3}
            maxLength={1000}
            className={textareaClasses}
            {...register("subjects_notification_reason")}
          />
        </Field>
      ) : null}
    </Fieldset>
  );
}
