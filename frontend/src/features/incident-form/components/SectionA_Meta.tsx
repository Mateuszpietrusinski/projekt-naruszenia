/**
 * Section A — Identyfikacja zgłoszenia.
 *
 * Renders the single user-controllable meta field `report_type` as a select
 * with three Polish-labelled options. `report_id`, `report_date`, `status`
 * and `declaration_date` are server-generated and not shown here.
 */
import { useFormContext } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import { REPORT_TYPE_OPTIONS } from "../schemas/enums";

import { selectClasses } from "./formControlClasses";

export function SectionA_Meta(): JSX.Element {
  const {
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  return (
    <Fieldset id="section-a" legend="A. Identyfikacja zgłoszenia">
      <Field
        label="Typ zgłoszenia"
        htmlFor="report_type"
        required
        error={errors.report_type?.message}
        hint='Domyślnie "Kompletne". Wybierz "Wstępne" jeżeli grozi przekroczenie 72h.'
      >
        <select className={selectClasses} {...register("report_type")}>
          {REPORT_TYPE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </Field>
    </Fieldset>
  );
}
