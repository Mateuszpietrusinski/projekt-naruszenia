/**
 * Section B — Zgłaszający.
 *
 * Renders the `reporter_anonymous` toggle. When unchecked, the identity
 * block (`reporter_first_name`, `reporter_last_name`, `reporter_email`,
 * `reporter_phone`, `reporter_role`) is mounted and the first four become
 * required (PRD-002 + PRD-032).
 *
 * `useWatch` subscribes only to `reporter_anonymous` so re-renders are
 * tightly scoped — typing into other fields does not re-render this block.
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import { REPORTER_ROLE_OPTIONS } from "../schemas/enums";

import {
  checkboxClasses,
  inputClasses,
  selectClasses,
} from "./formControlClasses";

export function SectionB_Reporter(): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const anonymous = useWatch({ control, name: "reporter_anonymous" });

  return (
    <Fieldset id="section-b" legend="B. Zgłaszający">
      <div>
        <label
          htmlFor="reporter_anonymous"
          className="flex cursor-pointer items-center gap-3 text-sm font-medium text-slate-800"
        >
          <input
            type="checkbox"
            id="reporter_anonymous"
            className={checkboxClasses}
            aria-describedby="reporter_anonymous-hint"
            {...register("reporter_anonymous")}
          />
          <span>Zgłoszenie anonimowe</span>
        </label>
        <small id="reporter_anonymous-hint" className="mt-1 block text-xs text-slate-600">
          Po zaznaczeniu pola identyfikacyjne nie zostaną zapisane.
        </small>
      </div>

      {!anonymous ? (
        <>
          <Field
            label="Imię"
            htmlFor="reporter_first_name"
            required
            error={errors.reporter_first_name?.message}
          >
            <input
              type="text"
              maxLength={100}
              className={inputClasses}
              {...register("reporter_first_name")}
            />
          </Field>

          <Field
            label="Nazwisko"
            htmlFor="reporter_last_name"
            required
            error={errors.reporter_last_name?.message}
          >
            <input
              type="text"
              maxLength={100}
              className={inputClasses}
              {...register("reporter_last_name")}
            />
          </Field>

          <Field
            label="Adres e-mail"
            htmlFor="reporter_email"
            required
            error={errors.reporter_email?.message}
          >
            <input
              type="email"
              className={inputClasses}
              {...register("reporter_email")}
            />
          </Field>

          <Field
            label="Telefon"
            htmlFor="reporter_phone"
            error={errors.reporter_phone?.message}
            hint="Opcjonalnie, format międzynarodowy +48… lub krajowy."
          >
            <input
              type="tel"
              className={inputClasses}
              {...register("reporter_phone")}
            />
          </Field>

          <Field
            label="Rola zgłaszającego"
            htmlFor="reporter_role"
            required
            error={errors.reporter_role?.message}
          >
            <select className={selectClasses} {...register("reporter_role")}>
              <option value="" disabled>— wybierz —</option>
              {REPORTER_ROLE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </Field>
        </>
      ) : null}
    </Fieldset>
  );
}
