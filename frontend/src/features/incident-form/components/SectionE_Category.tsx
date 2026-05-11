/**
 * Section E — Kategoria naruszenia.
 *
 * Renders the breach categorisation: CIA-triad multiselect
 * (`breach_type`), `breach_cause` select with PRD-030 conditional
 * `breach_cause_detail` textarea, and the `malicious_intent` toggle
 * (an ENISA Severity input).
 *
 * `breach_type` is rendered as a checkbox group inside a nested
 * `<fieldset role="group">` so screen readers announce both the section
 * legend and the group label.
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";
import { InlineError } from "@/shared/ui/InlineError";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import {
  BREACH_CAUSE_OPTIONS,
  BREACH_TYPE_OPTIONS,
} from "../schemas/enums";

import {
  checkboxClasses,
  selectClasses,
  textareaClasses,
} from "./formControlClasses";

export function SectionE_Category(): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const breachCause = useWatch({ control, name: "breach_cause" });
  const breachTypeError = errors.breach_type?.message;
  const breachTypeErrorId = breachTypeError
    ? "breach_type-error"
    : undefined;

  return (
    <Fieldset id="section-e" legend="E. Kategoria naruszenia">
      <fieldset
        aria-describedby={breachTypeErrorId}
        aria-invalid={Boolean(breachTypeError)}
      >
        <legend className="text-sm font-medium text-slate-800">
          Rodzaj naruszenia (wybierz co najmniej jeden) *
        </legend>
        <div className="mt-2 space-y-2">
          {BREACH_TYPE_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-slate-800"
            >
              <input
                type="checkbox"
                value={option.value}
                className={checkboxClasses}
                {...register("breach_type")}
              />
              <span>{option.label}</span>
            </label>
          ))}
        </div>
        {breachTypeError && breachTypeErrorId ? (
          <InlineError id={breachTypeErrorId}>{breachTypeError}</InlineError>
        ) : null}
      </fieldset>

      <Field
        label="Przyczyna naruszenia"
        htmlFor="breach_cause"
        required
        error={errors.breach_cause?.message}
      >
        <select className={selectClasses} {...register("breach_cause")}>
          <option value="">— wybierz —</option>
          {BREACH_CAUSE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </Field>

      {breachCause === "OTHER" ? (
        <Field
          label='Doprecyzowanie przyczyny (gdy wybrano "Inne")'
          htmlFor="breach_cause_detail"
          required
          error={errors.breach_cause_detail?.message}
          hint="Maksymalnie 1000 znaków."
        >
          <textarea
            rows={3}
            maxLength={1000}
            className={textareaClasses}
            {...register("breach_cause_detail")}
          />
        </Field>
      ) : null}

      <Field
        label="Naruszenie było wynikiem celowego działania (złośliwego)"
        htmlFor="malicious_intent"
        hint="Kryterium ENISA Severity wpływające na ocenę ryzyka."
        error={errors.malicious_intent?.message}
      >
        <input
          type="checkbox"
          className={checkboxClasses}
          {...register("malicious_intent")}
        />
      </Field>
    </Fieldset>
  );
}
