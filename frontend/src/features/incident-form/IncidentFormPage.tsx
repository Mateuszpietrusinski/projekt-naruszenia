/* global Event, CustomEvent */
/**
 * Public route component for `/report` — port-lovable-frontend-ui shell.
 *
 * Outer shell mirrors lovable's report-page chrome:
 *   <SkipToMain> → <AppHeader> → <main> → back-link + h1 + intro +
 *   72h callout → <form> body → <AppFooter>
 *
 * The existing form body (sections A–J, schemas, hooks, submit logic) is
 * preserved unchanged. Only the page-level shell is rewritten.
 */
import { useEffect, useState } from "react";
import { FormProvider } from "react-hook-form";
import { Link } from "react-router-dom";

import { AppFooter } from "@/shared/ui/AppFooter";
import { AppHeader } from "@/shared/ui/AppHeader";
import { SkipToMain } from "@/shared/ui/SkipToMain";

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

function ClockIcon(): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="mt-0.5 shrink-0 text-primary-700"
    >
      <circle cx="12" cy="12" r="10" />
      <polyline points="12 6 12 12 16 14" />
    </svg>
  );
}

export function IncidentFormPage(): JSX.Element {
  const { methods, mode, setMode, publicId, setPublicId, reset } =
    useIncidentForm();
  const { onSubmit, isSubmitting, generalError, cooldownSeconds } =
    useSubmitIncident({ methods, setMode, setPublicId });

  const [liveMessage, setLiveMessage] = useState("");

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

  useEffect(() => {
    if (generalError) {
      setLiveMessage(generalError);
    }
  }, [generalError]);

  return (
    <div className="min-h-screen bg-background text-foreground">
      <SkipToMain />
      <AppHeader />
      <main id="tresc" className="mx-auto max-w-3xl px-5 py-16">
        <Link
          to="/"
          className="text-sm text-muted-foreground hover:text-foreground"
        >
          ← Powrót na stronę główną
        </Link>
        <h1 id="incident-form-heading" className="mt-4 text-foreground">
          Formularz zgłoszenia
        </h1>
        <p className="mt-4 text-lg leading-relaxed text-muted-foreground">
          Formularz składa się z dziesięciu sekcji (A–J). Możesz pozostać
          anonimowy/a — w trybie anonimowym nie zbieramy adresu e-mail ani
          danych identyfikujących zgłaszającego.
        </p>
        <div className="mt-8 flex items-start gap-4 rounded-xl border border-border border-l-4 border-l-primary-600 bg-surface-tinted p-5 text-sm text-foreground">
          <ClockIcon />
          <div>
            <strong>Termin 72 godzin (RODO Art. 33(1)).</strong>{" "}
            Naruszenie ochrony danych musi być zgłoszone do Prezesa UODO
            w terminie 72 godzin od stwierdzenia. Termin jest
            nieprzekraczalny — jeśli go przekraczasz, formularz prowadzi
            przez wymagane uzasadnienie opóźnienia.
          </div>
        </div>

        {mode === "confirmed" && publicId ? (
          <>
            <output role="status" aria-live="polite" className="sr-only block">
              {liveMessage}
            </output>
            <ConfirmationView publicId={publicId} onReset={reset} />
          </>
        ) : (
          <>
            <output
              role="status"
              aria-live="polite"
              className="mt-6 block min-h-[1.5rem] text-sm text-muted-foreground"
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
          </>
        )}
      </main>
      <AppFooter />
    </div>
  );
}
