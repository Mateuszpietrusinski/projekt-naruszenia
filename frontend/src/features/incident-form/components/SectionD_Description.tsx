/**
 * Section D — Opis incydentu.
 *
 * Renders the temporal coordinates (occurred/detected date+time), the
 * incident location/system, summary, full description and detection
 * source, plus the conditional `notification_delay_reason` textarea
 * (visible whenever the difference between today and
 * `incident_detected_date` exceeds 72 hours — PRD-029).
 *
 * The 72-hour visibility test is mirrored from the Zod `.superRefine`
 * branch so the field appears as soon as the date input changes, without
 * waiting for a submit attempt.
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Field } from "@/shared/ui/Field";
import { Fieldset } from "@/shared/ui/Fieldset";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import {
  DETECTION_SOURCE_OPTIONS,
} from "../schemas/enums";
import { todayIsoDate } from "../schemas/IncidentReportSchema";

import {
  inputClasses,
  selectClasses,
  textareaClasses,
} from "./formControlClasses";

/** Returns true when the detected date is more than 72 hours behind today. */
function isLate(detectedDate: string | undefined): boolean {
  if (!detectedDate) {
    return false;
  }
  const detected = new Date(`${detectedDate}T00:00:00Z`).getTime();
  const today = new Date(`${todayIsoDate()}T00:00:00Z`).getTime();
  if (Number.isNaN(detected) || Number.isNaN(today)) {
    return false;
  }
  return (today - detected) / (1000 * 60 * 60 * 24) > 3;
}

export function SectionD_Description(): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const detectedDate = useWatch({ control, name: "incident_detected_date" });
  const late = isLate(detectedDate);

  return (
    <Fieldset id="section-d" legend="D. Opis incydentu">
      <Field
        label="Data wystąpienia naruszenia"
        htmlFor="incident_occurred_date"
        required
        error={errors.incident_occurred_date?.message}
      >
        <input
          type="date"
          max={todayIsoDate()}
          className={inputClasses}
          {...register("incident_occurred_date")}
        />
      </Field>

      <Field
        label="Godzina wystąpienia (HH:MM)"
        htmlFor="incident_occurred_time"
        error={errors.incident_occurred_time?.message}
        hint="Pomiń, jeśli godzina jest nieznana."
      >
        <input
          type="time"
          className={inputClasses}
          {...register("incident_occurred_time")}
        />
      </Field>

      <Field
        label="Data wykrycia naruszenia"
        htmlFor="incident_detected_date"
        required
        error={errors.incident_detected_date?.message}
      >
        <input
          type="date"
          max={todayIsoDate()}
          className={inputClasses}
          {...register("incident_detected_date")}
        />
      </Field>

      <Field
        label="Godzina wykrycia (HH:MM)"
        htmlFor="incident_detected_time"
        error={errors.incident_detected_time?.message}
      >
        <input
          type="time"
          className={inputClasses}
          {...register("incident_detected_time")}
        />
      </Field>

      <Field
        label="Miejsce zdarzenia lub system informatyczny"
        htmlFor="incident_location_system"
        required
        error={errors.incident_location_system?.message}
      >
        <input
          type="text"
          maxLength={200}
          className={inputClasses}
          {...register("incident_location_system")}
        />
      </Field>

      <Field
        label="Krótki opis naruszenia (tytuł)"
        htmlFor="incident_summary"
        required
        error={errors.incident_summary?.message}
        hint="20–300 znaków."
      >
        <input
          type="text"
          maxLength={300}
          className={inputClasses}
          {...register("incident_summary")}
        />
      </Field>

      <Field
        label="Szczegółowy opis naruszenia"
        htmlFor="incident_description"
        required
        error={errors.incident_description?.message}
        hint="50–4000 znaków. Co się stało, jak, kiedy i kto był zaangażowany."
      >
        <textarea
          rows={8}
          maxLength={4000}
          className={textareaClasses}
          {...register("incident_description")}
        />
      </Field>

      <Field
        label="Źródło wykrycia naruszenia"
        htmlFor="incident_detection_source"
        required
        error={errors.incident_detection_source?.message}
      >
        <select
          className={selectClasses}
          {...register("incident_detection_source")}
        >
          <option value="" disabled>— wybierz —</option>
          {DETECTION_SOURCE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </Field>

      {late ? (
        <Field
          label="Uzasadnienie opóźnienia zgłoszenia ponad 72h"
          htmlFor="notification_delay_reason"
          required
          error={errors.notification_delay_reason?.message}
          hint="20–1000 znaków — wymagane przez art. 33 ust. 1 RODO."
        >
          <textarea
            rows={4}
            maxLength={1000}
            className={textareaClasses}
            {...register("notification_delay_reason")}
          />
        </Field>
      ) : null}
    </Fieldset>
  );
}
