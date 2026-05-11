/* global Event, CustomEvent */
/**
 * Public route component for `/report`.
 *
 * Wires `useIncidentForm` + `useSubmitIncident` together, renders the
 * sections A → B → C → D → E → F → G → H → J inside a single
 * `<FormProvider>`, and switches to `<ConfirmationView>` once the mutation
 * succeeds.
 *
 * Two cross-cutting affordances live here so individual sections stay
 * single-responsibility:
 *  1. Skip link "Pomiń do treści" — anchors to Section A for keyboard users.
 *  2. Page-level live region — single `<output role="status">` that
 *     surfaces non-form messages (network failure, rate-limit countdown,
 *     copy-to-clipboard announcement dispatched by `CopyPublicIdButton`).
 *
 * @see openspec/changes/frontend-public-form/design.md §D2, §D8, §D9
 */
import { useEffect, useState } from "react";
import { FormProvider } from "react-hook-form";

import { ConfirmationView } from "./ConfirmationView";
import { SectionA_Meta } from "./components/SectionA_Meta";
import { SectionB_Reporter } from "./components/SectionB_Reporter";
import { SectionC_Organisation } from "./components/SectionC_Organisation";
import { SectionD_Description } from "./components/SectionD_Description";
import { SectionE_Category } from "./components/SectionE_Category";
import { SectionF_Data } from "./components/SectionF_Data";
import { SectionG_Risk } from "./components/SectionG_Risk";
import { SectionH_Actions } from "./components/SectionH_Actions";
import { SectionJ_Consent } from "./components/SectionJ_Consent";
import {
  ANNOUNCE_EVENT,
  type AnnounceEventDetail,
} from "./components/CopyPublicIdButton";
import { useIncidentForm } from "./hooks/useIncidentForm";
import { useSubmitIncident } from "./hooks/useSubmitIncident";

export function IncidentFormPage(): JSX.Element {
  const { methods, mode, setMode, publicId, setPublicId, reset } =
    useIncidentForm();
  const { onSubmit, isSubmitting, generalError, cooldownSeconds } =
    useSubmitIncident({ methods, setMode, setPublicId });

  const [liveMessage, setLiveMessage] = useState("");

  // Listen for custom announcements emitted by CopyPublicIdButton.
  useEffect(() => {
    function handler(event: Event): void {
      const detail = (event as CustomEvent<AnnounceEventDetail>).detail;
      if (detail?.message) {
        setLiveMessage(detail.message);
      }
    }
    window.addEventListener(ANNOUNCE_EVENT, handler);
    return () => {
      window.removeEventListener(ANNOUNCE_EVENT, handler);
    };
  }, []);

  // Mirror the hook's generalError into the live region so screen readers
  // hear it. We intentionally overwrite earlier announcements — the latest
  // page-level status is what the user needs to act on.
  useEffect(() => {
    if (generalError) {
      setLiveMessage(generalError);
    }
  }, [generalError]);

  if (mode === "confirmed" && publicId) {
    return (
      <main
        aria-labelledby="incident-form-heading"
        className="mx-auto max-w-3xl px-6 py-12"
      >
        <h1
          id="incident-form-heading"
          className="text-3xl font-bold tracking-tight"
        >
          Zgłoszenie naruszenia
        </h1>
        <output
          role="status"
          aria-live="polite"
          className="sr-only block"
        >
          {liveMessage}
        </output>
        <ConfirmationView publicId={publicId} onReset={reset} />
      </main>
    );
  }

  return (
    <main
      aria-labelledby="incident-form-heading"
      className="mx-auto max-w-3xl px-6 py-12"
    >
      <a
        href="#section-a"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:rounded focus:bg-blue-700 focus:px-3 focus:py-2 focus:text-white"
      >
        Pomiń do treści
      </a>
      <h1
        id="incident-form-heading"
        className="text-3xl font-bold tracking-tight"
      >
        Zgłoszenie naruszenia
      </h1>
      <p className="mt-2 text-sm text-slate-600">
        Wypełnij sekcje A–J. Pola oznaczone gwiazdką (*) są wymagane. Po
        wysłaniu otrzymasz numer zgłoszenia (np. AHE-2026-042).
      </p>

      <output
        role="status"
        aria-live="polite"
        className="mt-4 block min-h-[1.5rem] text-sm text-slate-700"
      >
        {liveMessage}
      </output>

      <FormProvider {...methods}>
        <form
          noValidate
          onSubmit={methods.handleSubmit(onSubmit)}
          className="mt-6 space-y-6"
        >
          <SectionA_Meta />
          <SectionB_Reporter />
          <SectionC_Organisation />
          <SectionD_Description />
          <SectionE_Category />
          <SectionF_Data />
          <SectionG_Risk />
          <SectionH_Actions />
          <SectionJ_Consent
            isSubmitting={isSubmitting}
            cooldownSeconds={cooldownSeconds}
          />
        </form>
      </FormProvider>
    </main>
  );
}
