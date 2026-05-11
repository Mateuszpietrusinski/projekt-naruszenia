/**
 * TanStack Query mutation hook wrapping `submitIncident`.
 *
 * Responsibilities:
 *  - Disable auto-retry (`retry: false`) per design.md §D4 — 422/429/500
 *    must not be re-fired silently.
 *  - On success: propagate the `public_id` to `useIncidentForm` and flip
 *    `mode` to `"confirmed"`.
 *  - On failure with status 422: fan out `fieldErrors` into RHF via
 *    `setError(field, { type: "server", message })` and call `setFocus` on
 *    the first server-error field (PRD-GAP-FE-01).
 *  - On failure with status 429: expose `retryAfterSeconds` and a Polish
 *    countdown message via the page-level live region.
 *  - On network / 500 failure: expose a generic Polish `generalError`.
 *
 * The hook never throws — every branch resolves through `useMutation`'s
 * `onSuccess` callback because `submitIncident` returns a discriminated
 * union (success vs failure) on the resolve path.
 */
import { useCallback, useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import type { UseFormReturn } from "react-hook-form";

import { submitIncident } from "../api/submitIncident";
import type { SubmitIncidentResult } from "../api/types";
import type { IncidentFormMode } from "./useIncidentForm";
import type { IncidentReportInput } from "../schemas/IncidentReportSchema";

export interface UseSubmitIncidentArgs {
  methods: UseFormReturn<IncidentReportInput>;
  setMode: (next: IncidentFormMode) => void;
  setPublicId: (next: string | null) => void;
}

export interface UseSubmitIncidentResult {
  /** Submit handler bound to RHF — pass to `handleSubmit(onSubmit)`. */
  onSubmit: (payload: IncidentReportInput) => Promise<void>;
  /** True while the mutation is in flight. */
  isSubmitting: boolean;
  /** Page-level general error (network, 500, 429 countdown text). */
  generalError: string | null;
  /** Remaining cooldown for HTTP 429; 0 means no cooldown. */
  cooldownSeconds: number;
  /** Imperatively clear the page-level error (e.g. on retry button click). */
  clearGeneralError: () => void;
}

export function useSubmitIncident({
  methods,
  setMode,
  setPublicId,
}: UseSubmitIncidentArgs): UseSubmitIncidentResult {
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [cooldownSeconds, setCooldownSeconds] = useState(0);

  // Decrement the cooldown every second so the disabled button label stays
  // accurate. When the counter reaches zero, the submit button re-enables.
  useEffect(() => {
    if (cooldownSeconds <= 0) {
      return;
    }
    const handle = window.setTimeout(() => {
      setCooldownSeconds((current) => Math.max(0, current - 1));
    }, 1000);
    return () => {
      window.clearTimeout(handle);
    };
  }, [cooldownSeconds]);

  const mutation = useMutation<SubmitIncidentResult, Error, IncidentReportInput>({
    mutationFn: submitIncident,
    retry: false,
  });

  const handleResult = useCallback(
    (result: SubmitIncidentResult): void => {
      if (result.ok) {
        setPublicId(result.public_id);
        setGeneralError(null);
        setMode("confirmed");
        return;
      }

      // Distribute backend HTTP 422 field errors into RHF.
      if (result.status === 422 && Object.keys(result.fieldErrors).length > 0) {
        const firstField = Object.keys(result.fieldErrors)[0];
        for (const [field, message] of Object.entries(result.fieldErrors)) {
          methods.setError(field as keyof IncidentReportInput, {
            type: "server",
            message,
          });
        }
        if (firstField) {
          methods.setFocus(firstField as keyof IncidentReportInput);
        }
        if (result.generalError) {
          setGeneralError(result.generalError);
        } else {
          setGeneralError(null);
        }
        setMode("editing");
        return;
      }

      if (result.status === 429) {
        setCooldownSeconds(result.retryAfterSeconds ?? 0);
        setGeneralError(result.generalError ?? null);
        setMode("editing");
        return;
      }

      setGeneralError(result.generalError ?? "Wystąpił błąd. Spróbuj ponownie.");
      setMode("editing");
    },
    [methods, setMode, setPublicId],
  );

  const onSubmit = useCallback(
    async (payload: IncidentReportInput): Promise<void> => {
      setGeneralError(null);
      setMode("submitting");
      const result = await mutation.mutateAsync(payload);
      handleResult(result);
    },
    [handleResult, mutation, setMode],
  );

  const clearGeneralError = useCallback((): void => {
    setGeneralError(null);
  }, []);

  return {
    onSubmit,
    isSubmitting: mutation.isPending,
    generalError,
    cooldownSeconds,
    clearGeneralError,
  };
}
