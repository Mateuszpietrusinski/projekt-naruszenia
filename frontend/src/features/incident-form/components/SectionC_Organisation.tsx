/**
 * Section C — Organizacja, której dotyczy naruszenie.
 *
 * Renders the controller-org block plus the `org_has_dpo` switch (PRD-034).
 * When TRUE, the DPO contact triplet is mounted and required; when FALSE,
 * the controller-contact pair is mounted and required. Exactly one of the
 * two blocks is in the DOM at any time so screen-reader users do not hit
 * "phantom" fields that the schema would never accept.
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";
import { InlineError } from "@/shared/ui/InlineError";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";

import {
  checkboxClasses,
  inputClasses,
  textareaClasses,
} from "./formControlClasses";

export function SectionC_Organisation(): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const hasDpo = useWatch({ control, name: "org_has_dpo" });

  return (
    <Fieldset id="section-c" legend="C. Organizacja, której dotyczy naruszenie">
      <Field
        label="Pełna nazwa organizacji"
        htmlFor="org_name"
        required
        error={errors.org_name?.message}
      >
        <input
          type="text"
          maxLength={250}
          className={inputClasses}
          {...register("org_name")}
        />
      </Field>

      <Field
        label="Numer REGON"
        htmlFor="org_regon"
        error={errors.org_regon?.message}
        hint="9 lub 14 cyfr."
      >
        <input
          type="text"
          inputMode="numeric"
          maxLength={14}
          className={inputClasses}
          {...register("org_regon")}
        />
      </Field>

      <Field
        label="NIP"
        htmlFor="org_nip"
        error={errors.org_nip?.message}
        hint="10 cyfr."
      >
        <input
          type="text"
          inputMode="numeric"
          maxLength={10}
          className={inputClasses}
          {...register("org_nip")}
        />
      </Field>

      <Field
        label="Adres siedziby organizacji"
        htmlFor="org_address"
        error={errors.org_address?.message}
      >
        <textarea
          rows={2}
          maxLength={300}
          className={textareaClasses}
          {...register("org_address")}
        />
      </Field>

      <div>
        <label
          htmlFor="org_has_dpo"
          className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800"
        >
          <input
            type="checkbox"
            id="org_has_dpo"
            className={checkboxClasses}
            aria-describedby="org_has_dpo-hint"
            {...register("org_has_dpo")}
          />
          <span>Organizacja wyznaczyła Inspektora Ochrony Danych (IOD)</span>
        </label>
        <small id="org_has_dpo-hint" className="mt-1 block text-xs text-slate-600">
          Po zaznaczeniu pojawi się blok kontaktowy IOD. W przeciwnym razie należy podać osobę kontaktową administratora.
        </small>
      </div>

      {hasDpo ? (
        <>
          <Field
            label="Imię i nazwisko IOD"
            htmlFor="dpo_name"
            required
            error={errors.dpo_name?.message}
          >
            <input
              type="text"
              maxLength={150}
              className={inputClasses}
              {...register("dpo_name")}
            />
          </Field>
          <Field
            label="Służbowy adres e-mail IOD"
            htmlFor="dpo_email"
            required
            error={errors.dpo_email?.message}
          >
            <input
              type="email"
              className={inputClasses}
              {...register("dpo_email")}
            />
          </Field>
          <Field
            label="Telefon IOD"
            htmlFor="dpo_phone"
            error={errors.dpo_phone?.message}
          >
            <input
              type="tel"
              className={inputClasses}
              {...register("dpo_phone")}
            />
          </Field>
        </>
      ) : (
        <>
          <Field
            label="Imię i nazwisko osoby kontaktowej"
            htmlFor="controller_contact_name"
            required
            error={errors.controller_contact_name?.message}
          >
            <input
              type="text"
              maxLength={150}
              className={inputClasses}
              {...register("controller_contact_name")}
            />
          </Field>
          <Field
            label="E-mail osoby kontaktowej"
            htmlFor="controller_contact_email"
            required
            error={errors.controller_contact_email?.message}
          >
            <input
              type="email"
              className={inputClasses}
              {...register("controller_contact_email")}
            />
          </Field>
        </>
      )}
    </Fieldset>
  );
}
