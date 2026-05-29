/**
 * PATCH form for status / risk_level / internal note / supervisory date.
 *
 * RHF + Zod resolver (`patchSchema`). The submit is disabled whenever the
 * schema is invalid (PRD-033's conditional rule lives inside the schema
 * via `superRefine`). Backend 422 errors are mapped onto per-field
 * `<FieldError>` instances; other failures surface as a banner.
 *
 * Composition note: this component is feature-internal. Sibling features
 * never reach in — the page composes it via the feature barrel.
 */
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";

import type { ApiError } from "@/shared/api/errors";
import type { IncidentStatus, RiskLevel } from "@/shared/types/admin";
import { Button } from "@/shared/ui/Button";
import { FieldError } from "@/shared/ui/FieldError";

import type { PatchIncidentError } from "../hooks/usePatchIncident";
import { usePatchIncident } from "../hooks/usePatchIncident";
import {
  patchSchema,
  type PatchInput,
} from "../schemas/patchSchema";
import type { IncidentDetail } from "../types";
import { ConflictResolver } from "./ConflictResolver";

/**
 * Conflict-flow state. When non-null, the inline `<ConflictResolver>` is
 * mounted next to the form and the admin's unsaved edits stay intact in
 * the surrounding RHF fields (no `reset()` is called).
 */
interface ConflictState {
  currentVersion: number;
  currentState: Record<string, unknown>;
  submittedState: Record<string, unknown>;
}

const STATUS_OPTIONS: ReadonlyArray<{ value: IncidentStatus; label: string }> = [
  { value: "SUBMITTED", label: "Zgłoszone" },
  { value: "IN_REVIEW", label: "W analizie" },
  { value: "PENDING_INFO", label: "Oczekuje uzupełnienia" },
  { value: "ESCALATED_UODO", label: "Eskalowane do UODO" },
  { value: "CLOSED_NO_BREACH", label: "Zamknięte — brak naruszenia" },
  { value: "CLOSED_RESOLVED", label: "Zamknięte — rozwiązane" },
  { value: "ARCHIVED", label: "Zarchiwizowane" },
];

const RISK_OPTIONS: ReadonlyArray<{ value: RiskLevel; label: string }> = [
  { value: "LOW", label: "Niskie" },
  { value: "MEDIUM", label: "Średnie" },
  { value: "HIGH", label: "Wysokie" },
  { value: "VERY_HIGH", label: "Bardzo wysokie" },
];

export interface IncidentPatchFormProps {
  detail: IncidentDetail;
}

/** Field keys the form actually edits — used when mapping 422 errors. */
const KNOWN_FIELDS = new Set<keyof PatchInput>([
  "status",
  "risk_level",
  "internal_note",
  "supervisory_authority_notified",
  "supervisory_notification_date",
]);

export function IncidentPatchForm({
  detail,
}: IncidentPatchFormProps): JSX.Element {
  const mutation = usePatchIncident(detail.public_id);

  const defaultValues: PatchInput = {
    status: detail.status,
    risk_level: detail.risk_level,
    internal_note: "",
    supervisory_authority_notified: detail.supervisory_authority_notified ?? false,
    supervisory_notification_date: detail.supervisory_notification_date ?? "",
  };

  const {
    register,
    handleSubmit,
    setError,
    reset,
    watch,
    formState: { errors, isValid, isSubmitting },
  } = useForm<PatchInput>({
    resolver: zodResolver(patchSchema),
    mode: "onChange",
    defaultValues,
  });

  const [banner, setBanner] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [conflict, setConflict] = useState<ConflictState | null>(null);

  // When the detail changes (e.g. post-invalidate refetch), reset the form to
  // the new canonical state so the user does not accidentally re-submit stale
  // values.
  useEffect(() => {
    reset({
      status: detail.status,
      risk_level: detail.risk_level,
      internal_note: "",
      supervisory_authority_notified:
        detail.supervisory_authority_notified ?? false,
      supervisory_notification_date:
        detail.supervisory_notification_date ?? "",
    });
  }, [
    detail.status,
    detail.risk_level,
    detail.supervisory_authority_notified,
    detail.supervisory_notification_date,
    reset,
  ]);

  const notified = watch("supervisory_authority_notified") === true;
  const note = watch("internal_note") ?? "";
  const remainingNoteChars = 2000 - note.length;

  function applyApiError(error: ApiError): void {
    if (error.kind === "validation") {
      for (const [field, message] of Object.entries(error.fieldErrors)) {
        if (KNOWN_FIELDS.has(field as keyof PatchInput)) {
          setError(field as keyof PatchInput, {
            type: "server",
            message,
          });
        }
      }
      setBanner(
        error.generalErrors.length > 0
          ? error.generalErrors.join(" ")
          : "Backend odrzucił aktualizację. Popraw oznaczone pola.",
      );
      return;
    }
    if (error.kind === "version_conflict") {
      // P1.4 / design.md §D3: surface the per-field picker. The form
      // intentionally stays mounted so the admin's unsaved edits in OTHER
      // fields are NOT lost while they resolve the conflict.
      setConflict({
        currentVersion: error.currentVersion,
        currentState: error.currentState,
        submittedState: error.submittedState,
      });
      setBanner(
        "Inny administrator zmienił zgłoszenie. Wybierz, które wartości zachować.",
      );
      return;
    }
    if (error.kind === "rate_limited") {
      setBanner("Zbyt wiele zmian w krótkim czasie. Spróbuj ponownie później.");
      return;
    }
    if (error.kind === "network") {
      setBanner("Nie udało się połączyć z serwerem. Sprawdź połączenie.");
      return;
    }
    setBanner("Nie udało się zapisać zmian. Spróbuj ponownie.");
  }

  const onSubmit = handleSubmit(async (values) => {
    setBanner(null);
    setSuccess(null);
    setConflict(null);

    const body: Record<string, unknown> = {};
    if (values.status && values.status !== detail.status) {
      body["status"] = values.status;
    }
    if (values.risk_level && values.risk_level !== detail.risk_level) {
      body["risk_level"] = values.risk_level;
    }
    if (values.internal_note && values.internal_note.trim().length > 0) {
      body["internal_note"] = values.internal_note.trim();
    }
    if (
      values.supervisory_authority_notified !==
      (detail.supervisory_authority_notified ?? false)
    ) {
      body["supervisory_authority_notified"] =
        values.supervisory_authority_notified === true;
    }
    if (
      values.supervisory_authority_notified === true &&
      values.supervisory_notification_date &&
      values.supervisory_notification_date.length > 0 &&
      values.supervisory_notification_date !==
        detail.supervisory_notification_date
    ) {
      body["supervisory_notification_date"] = values.supervisory_notification_date;
    }

    if (Object.keys(body).length === 0) {
      setBanner("Brak zmian do zapisania.");
      return;
    }

    try {
      await mutation.mutateAsync({
        body: body as Parameters<typeof mutation.mutateAsync>[0]["body"],
        version: detail.version ?? null,
      });
      setSuccess("Zapisano zmiany.");
      reset({
        ...values,
        internal_note: "",
      });
    } catch (caught) {
      const err = caught as PatchIncidentError;
      if (err.apiError) {
        applyApiError(err.apiError);
      } else {
        setBanner("Nie udało się zapisać zmian. Spróbuj ponownie.");
      }
    }
  });

  /**
   * Re-submit handler invoked by `<ConflictResolver>` once the admin picked
   * a per-field winner. We send the composed body together with the
   * `current_version` the server reported back in the 409 envelope.
   */
  async function onConflictResolved(
    resolvedBody: Record<string, unknown>,
    currentVersion: number,
  ): Promise<void> {
    setBanner(null);
    setSuccess(null);
    try {
      await mutation.mutateAsync({
        body: resolvedBody as Parameters<typeof mutation.mutateAsync>[0]["body"],
        version: currentVersion,
      });
      setSuccess("Zapisano zmiany.");
      setConflict(null);
    } catch (caught) {
      const err = caught as PatchIncidentError;
      if (err.apiError) {
        applyApiError(err.apiError);
      } else {
        setBanner("Nie udało się zapisać zmian. Spróbuj ponownie.");
      }
    }
  }

  return (
    <form
      noValidate
      onSubmit={onSubmit}
      aria-labelledby="patch-form-heading"
      className="space-y-4 rounded-md border border-slate-200 bg-white p-4"
    >
      <h2
        id="patch-form-heading"
        className="text-sm font-semibold text-slate-800"
      >
        Aktualizacja zgłoszenia
      </h2>

      {banner !== null ? (
        <p
          role="alert"
          className="rounded-md border border-red-200 bg-red-50 p-2 text-sm text-red-900"
        >
          {banner}
        </p>
      ) : null}
      {success !== null ? (
        <p
          role="status"
          className="rounded-md border border-green-200 bg-green-50 p-2 text-sm text-green-900"
        >
          {success}
        </p>
      ) : null}

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-sm">
          <span className="text-slate-700">Status</span>
          <select
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
            {...register("status")}
          >
            {STATUS_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          {errors.status?.message ? (
            <FieldError id="patch-status-error">{errors.status.message}</FieldError>
          ) : null}
        </label>

        <label className="block text-sm">
          <span className="text-slate-700">Poziom ryzyka</span>
          <select
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
            {...register("risk_level")}
          >
            {RISK_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          {errors.risk_level?.message ? (
            <FieldError id="patch-risk-error">
              {errors.risk_level.message}
            </FieldError>
          ) : null}
        </label>
      </div>

      <div>
        <label className="block text-sm" htmlFor="patch-note">
          <span className="text-slate-700">Notatka wewnętrzna</span>
        </label>
        <textarea
          id="patch-note"
          rows={3}
          maxLength={2000}
          className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
          aria-describedby="patch-note-counter"
          {...register("internal_note")}
        />
        <p id="patch-note-counter" className="mt-1 text-xs text-slate-600">
          Pozostało {remainingNoteChars} znaków.
        </p>
        {errors.internal_note?.message ? (
          <FieldError id="patch-note-error">
            {errors.internal_note.message}
          </FieldError>
        ) : null}
      </div>

      <fieldset className="rounded-md border border-slate-200 p-3">
        <legend className="px-1 text-sm font-medium text-slate-700">
          Zgłoszenie do UODO
        </legend>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            className="h-6 w-6 shrink-0 cursor-pointer rounded border-slate-300 text-blue-700 focus:ring-blue-600"
            {...register("supervisory_authority_notified")}
          />
          <span>Zgłoszono do UODO</span>
        </label>
        {notified ? (
          <label className="mt-2 block text-sm" htmlFor="patch-date">
            <span className="text-slate-700">Data zgłoszenia</span>
            <input
              id="patch-date"
              type="date"
              className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
              aria-describedby={
                errors.supervisory_notification_date
                  ? "patch-date-error"
                  : undefined
              }
              aria-invalid={
                errors.supervisory_notification_date !== undefined
              }
              {...register("supervisory_notification_date")}
            />
            {errors.supervisory_notification_date?.message ? (
              <FieldError id="patch-date-error">
                {errors.supervisory_notification_date.message}
              </FieldError>
            ) : null}
          </label>
        ) : null}
      </fieldset>

      <Button
        type="submit"
        variant="primary"
        disabled={!isValid || isSubmitting}
        isLoading={isSubmitting}
      >
        Zapisz zmiany
      </Button>

      {conflict !== null ? (
        <ConflictResolver
          currentVersion={conflict.currentVersion}
          currentState={conflict.currentState}
          submittedState={conflict.submittedState}
          onResolve={(resolvedBody, currentVersion) => {
            void onConflictResolved(resolvedBody, currentVersion);
          }}
          onCancel={() => {
            setConflict(null);
            setBanner(null);
          }}
        />
      ) : null}
    </form>
  );
}
