/**
 * Section F — Dane objęte naruszeniem.
 *
 * Renders the affected-person and affected-data category multiselects, the
 * art. 9 RODO special-categories flag, the two count estimates (which accept
 * either an integer >= 0 or the literal Polish "nieznana"), plus the three
 * ENISA-relevant booleans (`children_involved`, `data_encrypted`,
 * `data_pseudonymised`).
 */
import { useFormContext } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";
import { InlineError } from "@/shared/ui/InlineError";
import { RequiredMarker } from "@/shared/ui/RequiredMarker";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import {
  DATA_CATEGORY_OPTIONS,
  PERSON_CATEGORY_OPTIONS,
} from "../schemas/enums";

import { checkboxClasses, inputClasses } from "./formControlClasses";

export function SectionF_Data(): JSX.Element {
  const {
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const personError = errors.affected_person_categories?.message;
  const dataError = errors.affected_data_categories?.message;
  const personErrorId = personError ? "affected_person_categories-error" : undefined;
  const dataErrorId = dataError ? "affected_data_categories-error" : undefined;

  return (
    <Fieldset id="section-f" legend="F. Dane objęte naruszeniem">
      <fieldset
        role="group"
        aria-describedby={personErrorId}
        aria-invalid={Boolean(personError)}
      >
        <legend className="text-sm font-medium text-slate-800">
          Kategorie osób, których dane dotyczą<RequiredMarker />
        </legend>
        <div className="mt-2 space-y-2">
          {PERSON_CATEGORY_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-slate-800"
            >
              <input
                type="checkbox"
                value={option.value}
                className={checkboxClasses}
                {...register("affected_person_categories")}
              />
              <span>{option.label}</span>
            </label>
          ))}
        </div>
        {personError && personErrorId ? (
          <InlineError id={personErrorId}>{personError}</InlineError>
        ) : null}
      </fieldset>

      <fieldset
        role="group"
        aria-describedby={dataErrorId}
        aria-invalid={Boolean(dataError)}
      >
        <legend className="text-sm font-medium text-slate-800">
          Kategorie danych osobowych objętych naruszeniem<RequiredMarker />
        </legend>
        <div className="mt-2 grid grid-cols-1 gap-2 md:grid-cols-2">
          {DATA_CATEGORY_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-slate-800"
            >
              <input
                type="checkbox"
                value={option.value}
                className={checkboxClasses}
                {...register("affected_data_categories")}
              />
              <span>{option.label}</span>
            </label>
          ))}
        </div>
        {dataError && dataErrorId ? (
          <InlineError id={dataErrorId}>{dataError}</InlineError>
        ) : null}
      </fieldset>

      <div>
        <label htmlFor="special_categories_art9" className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800">
          <input
            type="checkbox"
            id="special_categories_art9"
            className={checkboxClasses}
            aria-invalid={Boolean(errors.special_categories_art9)}
            aria-describedby={errors.special_categories_art9 ? "special_categories_art9-error" : undefined}
            {...register("special_categories_art9")}
          />
          <span>Czy wśród danych są szczególne kategorie (art. 9 RODO)?</span>
        </label>
        {errors.special_categories_art9?.message && (
          <InlineError id="special_categories_art9-error">{errors.special_categories_art9.message}</InlineError>
        )}
      </div>

      <Field
        label="Szacowana liczba osób, których dane dotyczą"
        htmlFor="affected_persons_count_estimate"
        required
        error={errors.affected_persons_count_estimate?.message}
        hint='Wpisz liczbę całkowitą (np. "120") lub dokładnie słowo "nieznana".'
      >
        <input
          type="text"
          inputMode="numeric"
          className={inputClasses}
          {...register("affected_persons_count_estimate")}
        />
      </Field>

      <Field
        label="Szacowana liczba rekordów danych objętych naruszeniem"
        htmlFor="affected_records_count_estimate"
        required
        error={errors.affected_records_count_estimate?.message}
        hint='Wpisz liczbę całkowitą lub dokładnie słowo "nieznana".'
      >
        <input
          type="text"
          inputMode="numeric"
          className={inputClasses}
          {...register("affected_records_count_estimate")}
        />
      </Field>

      <div>
        <label htmlFor="children_involved" className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800">
          <input
            type="checkbox"
            id="children_involved"
            className={checkboxClasses}
            aria-invalid={Boolean(errors.children_involved)}
            aria-describedby={errors.children_involved ? "children_involved-error" : undefined}
            {...register("children_involved")}
          />
          <span>Czy wśród poszkodowanych są dzieci (poniżej 18 lat)?</span>
        </label>
        {errors.children_involved?.message && (
          <InlineError id="children_involved-error">{errors.children_involved.message}</InlineError>
        )}
      </div>

      <div>
        <label htmlFor="data_encrypted" className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800">
          <input
            type="checkbox"
            id="data_encrypted"
            className={checkboxClasses}
            aria-invalid={Boolean(errors.data_encrypted)}
            aria-describedby={errors.data_encrypted ? "data_encrypted-error" : undefined}
            {...register("data_encrypted")}
          />
          <span>Czy naruszone dane były zaszyfrowane?</span>
        </label>
        {errors.data_encrypted?.message && (
          <InlineError id="data_encrypted-error">{errors.data_encrypted.message}</InlineError>
        )}
      </div>

      <div>
        <label htmlFor="data_pseudonymised" className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800">
          <input
            type="checkbox"
            id="data_pseudonymised"
            className={checkboxClasses}
            aria-invalid={Boolean(errors.data_pseudonymised)}
            aria-describedby={errors.data_pseudonymised ? "data_pseudonymised-error" : undefined}
            {...register("data_pseudonymised")}
          />
          <span>Czy naruszone dane były pseudonimizowane?</span>
        </label>
        {errors.data_pseudonymised?.message && (
          <InlineError id="data_pseudonymised-error">{errors.data_pseudonymised.message}</InlineError>
        )}
      </div>
    </Fieldset>
  );
}
