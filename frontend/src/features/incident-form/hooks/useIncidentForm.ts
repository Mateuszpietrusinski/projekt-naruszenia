/**
 * Hook that owns React Hook Form state for the breach-report form.
 *
 * Returns the RHF `methods` plus a small page-level state machine
 * (`mode` ∈ `"editing" | "submitting" | "confirmed"`) and the
 * `public_id` to display after a successful submission.
 *
 * Default values seed `reporter_anonymous=true` and `org_has_dpo=false` so
 * the first render is minimal — only the always-visible identity-free
 * inputs are mounted (design.md §D8 keyboard contract).
 */
import { useState } from "react";
import { useForm } from "react-hook-form";
import type { UseFormReturn } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";

import { IncidentReportSchema } from "../schemas/IncidentReportSchema";
import type { IncidentReportInput } from "../schemas/IncidentReportSchema";

/** Page-level rendering mode. */
export type IncidentFormMode = "editing" | "submitting" | "confirmed";

export interface UseIncidentFormResult {
  methods: UseFormReturn<IncidentReportInput>;
  mode: IncidentFormMode;
  setMode: (next: IncidentFormMode) => void;
  publicId: string | null;
  setPublicId: (next: string | null) => void;
  /** Returns the form to a blank "editing" state and clears `publicId`. */
  reset: () => void;
}

/**
 * Default values used to seed every fresh form instance.
 *
 * These intentionally match the runtime types of `IncidentReportInput`;
 * fields the schema requires but the user has not yet touched are seeded
 * with empty strings so RHF's `register` doesn't blow up on `undefined`.
 */
function makeDefaults(): IncidentReportInput {
  return {
    report_type: "COMPLETE",

    reporter_anonymous: true,
    // identity fields intentionally empty / undefined while anonymous

    org_name: "",
    org_has_dpo: false,

    incident_occurred_date: "",
    incident_detected_date: "",
    incident_location_system: "",
    incident_summary: "",
    incident_description: "",
    incident_detection_source: "INTERNAL_AUDIT" as IncidentReportInput["incident_detection_source"],

    breach_type: [],
    breach_cause: "HUMAN_ERROR" as IncidentReportInput["breach_cause"],
    malicious_intent: false,

    affected_person_categories: [],
    affected_data_categories: [],
    special_categories_art9: false,
    affected_persons_count_estimate: "",
    affected_records_count_estimate: "",
    children_involved: false,
    data_encrypted: false,
    data_pseudonymised: false,

    risk_justification: "",
    potential_consequences: [],
    consequences_description: "",
    subjects_notified: true,

    containment_measures: "",
    supervisory_authority_notified: false,

    consent_data_processing: false,
    declaration_truthfulness: false,
  };
}

export function useIncidentForm(): UseIncidentFormResult {
  const methods = useForm<IncidentReportInput>({
    resolver: zodResolver(IncidentReportSchema),
    mode: "onBlur",
    defaultValues: makeDefaults(),
  });
  const [mode, setMode] = useState<IncidentFormMode>("editing");
  const [publicId, setPublicId] = useState<string | null>(null);

  function reset(): void {
    methods.reset(makeDefaults());
    setPublicId(null);
    setMode("editing");
  }

  return { methods, mode, setMode, publicId, setPublicId, reset };
}
