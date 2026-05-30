/**
 * Section J — Zgody i oświadczenia.
 *
 * Renders the two mandatory checkboxes (`consent_data_processing`,
 * `declaration_truthfulness`) next to their canonical Polish legal text
 * (imported from `schemas/consentText.ts`), followed by the submit button.
 *
 * The submit button is disabled until BOTH checkboxes are checked AND the
 * page is not currently submitting (PRD-022). When `cooldownSeconds > 0`,
 * the button is also disabled — that branch covers the HTTP 429
 * rate-limit cooldown (PRD-017 / PRD-GAP-FE-03).
 */
import { useFormContext, useWatch } from "react-hook-form";

import { Fieldset } from "@/shared/ui/Fieldset";
import { InlineError } from "@/shared/ui/InlineError";
import { RequiredMarker } from "@/shared/ui/RequiredMarker";

import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import {
  CONSENT_DATA_PROCESSING_TEXT,
  DECLARATION_TRUTHFULNESS_TEXT,
} from "../schemas/consentText";

import { checkboxClasses } from "./formControlClasses";

export interface SectionJ_ConsentProps {
  /** True while the TanStack mutation is in flight. */
  isSubmitting: boolean;
  /** Remaining HTTP 429 cooldown in seconds; 0 when no cooldown is active. */
  cooldownSeconds: number;
}

export function SectionJ_Consent({
  isSubmitting,
  cooldownSeconds,
}: SectionJ_ConsentProps): JSX.Element {
  const {
    control,
    register,
    formState: { errors },
  } = useFormContext<IncidentReportInput>();

  const consent = useWatch({ control, name: "consent_data_processing" });
  const declaration = useWatch({ control, name: "declaration_truthfulness" });

  const disabled =
    isSubmitting || cooldownSeconds > 0 || !consent || !declaration;

  const submitLabel =
    cooldownSeconds > 0
      ? `Wyślij zgłoszenie (poczekaj ${cooldownSeconds} s)`
      : "Wyślij zgłoszenie";

  return (
    <Fieldset id="section-j" legend="J. Zgody i oświadczenia">
      <p className="text-justify text-sm leading-relaxed text-slate-700">
        {CONSENT_DATA_PROCESSING_TEXT}
      </p>
      <div>
        <label
          htmlFor="consent_data_processing"
          className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800"
        >
          <input
            type="checkbox"
            id="consent_data_processing"
            className={checkboxClasses}
            aria-required
            aria-invalid={Boolean(errors.consent_data_processing)}
            aria-describedby={errors.consent_data_processing ? "consent_data_processing-error" : undefined}
            {...register("consent_data_processing")}
          />
          <span>
            Wyrażam zgodę na przetwarzanie danych zgodnie z powyższą klauzulą informacyjną
            <RequiredMarker />
          </span>
        </label>
        {errors.consent_data_processing?.message && (
          <InlineError id="consent_data_processing-error">
            {errors.consent_data_processing.message}
          </InlineError>
        )}
      </div>

      <p className="text-justify text-sm leading-relaxed text-slate-700">
        {DECLARATION_TRUTHFULNESS_TEXT}
      </p>
      <div>
        <label
          htmlFor="declaration_truthfulness"
          className="flex cursor-pointer items-start gap-3 text-sm font-medium text-slate-800"
        >
          <input
            type="checkbox"
            id="declaration_truthfulness"
            className={checkboxClasses}
            aria-required
            aria-invalid={Boolean(errors.declaration_truthfulness)}
            aria-describedby={errors.declaration_truthfulness ? "declaration_truthfulness-error" : undefined}
            {...register("declaration_truthfulness")}
          />
          <span>
            Oświadczam zgodność powyższych informacji z prawdą
            <RequiredMarker />
          </span>
        </label>
        {errors.declaration_truthfulness?.message && (
          <InlineError id="declaration_truthfulness-error">
            {errors.declaration_truthfulness.message}
          </InlineError>
        )}
      </div>

      <div className="pt-4">
        <button
          type="submit"
          disabled={disabled}
          className="inline-flex items-center justify-center rounded-md bg-blue-700 px-6 py-3 text-base font-semibold text-white shadow-sm hover:bg-blue-800 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:ring-offset-2 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-800"
        >
          {submitLabel}
        </button>
      </div>
    </Fieldset>
  );
}
