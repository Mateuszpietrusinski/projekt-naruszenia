/**
 * Section H — Działania podjęte.
 *
 * Renders the action narrative fields (containment / remediation /
 * communication-with-subjects) and the `supervisory_authority_notified`
 * toggle with its PRD-033 conditional date input. The date input's `max`
 * attribute is set to today so the native picker prevents future selection;
 * the Zod schema enforces the same rule as defence-in-depth.
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";
import { InlineError } from "@/shared/ui/InlineError";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import { todayIsoDate } from "../schemas/IncidentReportSchema";

import {
  checkboxClasses,
  inputClasses,
  textareaClasses,
} from "./formControlClasses";

export function SectionH_Actions(): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const supervisoryNotified = useWatch({
    control,
    name: "supervisory_authority_notified",
  });

  return (
    <Fieldset id="section-h" legend="H. Działania podjęte">
      <Field
        label="Działania zabezpieczające podjęte natychmiastowo"
        htmlFor="containment_measures"
        required
        error={errors.containment_measures?.message}
        hint="20–3000 znaków. Np. izolacja systemu, zmiana haseł, blokada konta."
      >
        <textarea
          rows={6}
          maxLength={3000}
          className={textareaClasses}
          {...register("containment_measures")}
        />
      </Field>

      <Field
        label="Działania naprawcze (długoterminowe)"
        htmlFor="remediation_measures"
        error={errors.remediation_measures?.message}
        hint="Opcjonalne. Maksymalnie 3000 znaków."
      >
        <textarea
          rows={4}
          maxLength={3000}
          className={textareaClasses}
          {...register("remediation_measures")}
        />
      </Field>

      <Field
        label="Komunikacja z osobami, których dane dotyczą"
        htmlFor="communication_with_subjects"
        error={errors.communication_with_subjects?.message}
        hint="Treść, kanał, termin. Maksymalnie 2000 znaków."
      >
        <textarea
          rows={4}
          maxLength={2000}
          className={textareaClasses}
          {...register("communication_with_subjects")}
        />
      </Field>

      <div>
        <label htmlFor="supervisory_authority_notified" className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800">
          <input
            type="checkbox"
            id="supervisory_authority_notified"
            className={checkboxClasses}
            aria-invalid={Boolean(errors.supervisory_authority_notified)}
            aria-describedby={errors.supervisory_authority_notified ? "supervisory_authority_notified-error" : undefined}
            {...register("supervisory_authority_notified")}
          />
          <span>Czy zgłoszono (lub planuje się zgłoszenie) do organu nadzorczego (UODO)?</span>
        </label>
        {errors.supervisory_authority_notified?.message && (
          <InlineError id="supervisory_authority_notified-error">{errors.supervisory_authority_notified.message}</InlineError>
        )}
      </div>

      {supervisoryNotified ? (
        <Field
          label="Data zgłoszenia do UODO"
          htmlFor="supervisory_notification_date"
          required
          error={errors.supervisory_notification_date?.message}
          hint="Nie później niż dzisiaj."
        >
          <input
            type="date"
            max={todayIsoDate()}
            className={inputClasses}
            {...register("supervisory_notification_date")}
          />
        </Field>
      ) : null}
    </Fieldset>
  );
}
