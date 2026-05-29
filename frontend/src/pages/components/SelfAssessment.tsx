/* global React, HTMLAnchorElement */
/**
 * Self-assessment decision tree rendered between the pain cards and the
 * trust signals on the landing page.
 *
 * Responsibilities:
 *   - Walk a stressed reporter through three sequential questions that
 *     approximate the GDPR Art. 33 notification trigger.
 *   - Compute the outcome via a PURE, top-level `assessOutcome` function
 *     so the logic is unit-testable without rendering the component.
 *   - Render exactly one of two outcome panels (probable-UODO /
 *     internal-only) once every step has at least one selection. Both
 *     panels route to `/report` via the View Transitions helper.
 *   - State is local-only via `useState`. NO `localStorage`, NO
 *     `sessionStorage`, NO `URL` writes — a page reload starts fresh.
 *
 * The disclaimer "Wynik nie zastępuje opinii Inspektora Ochrony Danych —
 * formularz jest jedynie wstępną wskazówką." renders on every outcome
 * branch so the user never reads the result as authoritative.
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  SELF_ASSESSMENT_DISCLAIMER,
  SELF_ASSESSMENT_HEADING,
  SELF_ASSESSMENT_OUTCOME_INTERNAL_BODY,
  SELF_ASSESSMENT_OUTCOME_INTERNAL_CTA,
  SELF_ASSESSMENT_OUTCOME_INTERNAL_HEADING,
  SELF_ASSESSMENT_OUTCOME_PROBABLE_BODY,
  SELF_ASSESSMENT_OUTCOME_PROBABLE_CTA,
  SELF_ASSESSMENT_OUTCOME_PROBABLE_HEADING,
  SELF_ASSESSMENT_STEP1_LEGEND,
  SELF_ASSESSMENT_STEP1_OPTIONS,
  SELF_ASSESSMENT_STEP2_LEGEND,
  SELF_ASSESSMENT_STEP2_OPTIONS,
  SELF_ASSESSMENT_STEP3_LEGEND,
  SELF_ASSESSMENT_STEP3_OPTIONS,
} from "@/pages/landing-copy";

/** Breach event types — derived from Krok 1 options. */
type BreachEventType = (typeof SELF_ASSESSMENT_STEP1_OPTIONS)[number]["value"];

/** Data category families — derived from Krok 2 options. */
type DataCategory = (typeof SELF_ASSESSMENT_STEP2_OPTIONS)[number]["value"];

/** Encryption state — derived from Krok 3 options. */
type EncryptionState = (typeof SELF_ASSESSMENT_STEP3_OPTIONS)[number]["value"];

/** Local component state shape. */
interface AssessmentState {
  readonly step1: ReadonlySet<BreachEventType>;
  readonly step2: ReadonlySet<DataCategory>;
  readonly step3: EncryptionState | null;
}

/** Outcome branch — both branches link to `/report`, framing differs. */
export type AssessmentOutcome = "probable_uodo" | "internal_only";

/**
 * Pure outcome resolver used by both the component and the test suite.
 *
 * Logic: `probable_uodo` whenever the user reports a breach event AND a
 * data category AND the data was NOT encrypted-safe. The "encrypted_safe"
 * branch and any incomplete selection collapse to `internal_only`. The
 * caller is expected to gate rendering on `isComplete(state)` because
 * neither branch is meaningful when steps are blank.
 */
export function assessOutcome(state: AssessmentState): AssessmentOutcome {
  if (
    state.step1.size > 0 &&
    state.step2.size > 0 &&
    state.step3 !== null &&
    state.step3 !== "encrypted_safe"
  ) {
    return "probable_uodo";
  }
  return "internal_only";
}

/**
 * Returns `true` when every step has at least one selection — the
 * precondition for rendering the outcome panel.
 */
function isComplete(state: AssessmentState): boolean {
  return state.step1.size > 0 && state.step2.size > 0 && state.step3 !== null;
}

/** Toggle a value in/out of an immutable ReadonlySet. */
function toggleSet<T>(set: ReadonlySet<T>, value: T): ReadonlySet<T> {
  const next = new Set(set);
  if (next.has(value)) {
    next.delete(value);
  } else {
    next.add(value);
  }
  return next;
}

/**
 * Self-assessment section component.
 */
export function SelfAssessment(): JSX.Element {
  const navigate = useNavigate();
  const [state, setState] = useState<AssessmentState>({
    step1: new Set<BreachEventType>(),
    step2: new Set<DataCategory>(),
    step3: null,
  });

  const handleStep1Change = (value: BreachEventType): void => {
    setState((prev) => ({ ...prev, step1: toggleSet(prev.step1, value) }));
  };
  const handleStep2Change = (value: DataCategory): void => {
    setState((prev) => ({ ...prev, step2: toggleSet(prev.step2, value) }));
  };
  const handleStep3Change = (value: EncryptionState): void => {
    setState((prev) => ({ ...prev, step3: value }));
  };

  const complete = isComplete(state);
  const outcome: AssessmentOutcome | null = complete ? assessOutcome(state) : null;

  const handleCtaClick = (event: React.MouseEvent<HTMLAnchorElement>): void => {
    // Modified-click paths (open-in-new-tab, etc.) keep their native semantics;
    // the no-modifier left-click is routed through react-router so the View
    // Transitions API can produce the native cross-fade.
    if (
      event.defaultPrevented ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey ||
      event.button !== 0
    ) {
      return;
    }
    event.preventDefault();
    navigate("/report");
  };

  return (
    <section
      id="samoocena"
      aria-labelledby="self-assessment-heading"
      data-section="self-assessment"
      className="bg-background"
    >
      <div className="mx-auto max-w-6xl px-5 py-20">
      <div className="rounded-xl border border-border bg-surface p-8 shadow-civic-sm md:p-10">
      <h2
        id="self-assessment-heading"
        className="text-2xl font-bold tracking-tight text-text-primary lg:text-3xl"
      >
        {SELF_ASSESSMENT_HEADING}
      </h2>

      <div className="mt-fluent grid gap-fluent md:grid-cols-3">
        <fieldset className="space-y-2">
          <legend className="text-base font-semibold text-text-primary">
            {SELF_ASSESSMENT_STEP1_LEGEND}
          </legend>
          {SELF_ASSESSMENT_STEP1_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-text-secondary"
            >
              <input
                type="checkbox"
                name="self-assessment-step1"
                value={option.value}
                checked={state.step1.has(option.value)}
                onChange={() => {
                  handleStep1Change(option.value);
                }}
                className="h-6 w-6 shrink-0 rounded-sharp border-neutral-400 text-primary-600 focus:ring-primary-600"
              />
              <span>{option.label}</span>
            </label>
          ))}
        </fieldset>

        <fieldset className="space-y-2">
          <legend className="text-base font-semibold text-text-primary">
            {SELF_ASSESSMENT_STEP2_LEGEND}
          </legend>
          {SELF_ASSESSMENT_STEP2_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-text-secondary"
            >
              <input
                type="checkbox"
                name="self-assessment-step2"
                value={option.value}
                checked={state.step2.has(option.value)}
                onChange={() => {
                  handleStep2Change(option.value);
                }}
                className="h-6 w-6 shrink-0 rounded-sharp border-neutral-400 text-primary-600 focus:ring-primary-600"
              />
              <span>{option.label}</span>
            </label>
          ))}
        </fieldset>

        <fieldset className="space-y-2">
          <legend className="text-base font-semibold text-text-primary">
            {SELF_ASSESSMENT_STEP3_LEGEND}
          </legend>
          {SELF_ASSESSMENT_STEP3_OPTIONS.map((option) => (
            <label
              key={option.value}
              className="flex items-start gap-2 text-sm text-text-secondary"
            >
              <input
                type="radio"
                name="self-assessment-step3"
                value={option.value}
                checked={state.step3 === option.value}
                onChange={() => {
                  handleStep3Change(option.value);
                }}
                className="mt-1 h-4 w-4 border-neutral-400 text-primary-600 focus:ring-primary-600"
              />
              <span>{option.label}</span>
            </label>
          ))}
        </fieldset>
      </div>

      <div
        aria-live="polite"
        data-testid="self-assessment-outcome"
        className="mt-fluent transition-opacity duration-base"
      >
        {outcome === "probable_uodo" && (
          <div className="rounded-card border border-primary-200 bg-primary-50 p-fluent">
            <h3 className="text-xl font-semibold text-text-primary">
              {SELF_ASSESSMENT_OUTCOME_PROBABLE_HEADING}
            </h3>
            <p className="mt-tight text-base text-text-secondary">
              {SELF_ASSESSMENT_OUTCOME_PROBABLE_BODY}
            </p>
            <p className="mt-2 text-sm text-text-secondary">
              {SELF_ASSESSMENT_DISCLAIMER}
            </p>
            <a
              href="/report"
              onClick={handleCtaClick}
              className="mt-fluent inline-flex min-h-[44px] items-center justify-center rounded-control border border-transparent bg-primary-600 px-5 py-2.5 text-base font-semibold text-text-on-brand hover:bg-primary-700 forced-colors:border-[ButtonText]"
            >
              {SELF_ASSESSMENT_OUTCOME_PROBABLE_CTA}
              <span aria-hidden="true">&nbsp;→</span>
            </a>
          </div>
        )}
        {outcome === "internal_only" && (
          <div className="rounded-card border border-neutral-200 bg-bg-sunken p-fluent">
            <h3 className="text-xl font-semibold text-text-primary">
              {SELF_ASSESSMENT_OUTCOME_INTERNAL_HEADING}
            </h3>
            <p className="mt-tight text-base text-text-secondary">
              {SELF_ASSESSMENT_OUTCOME_INTERNAL_BODY}
            </p>
            <p className="mt-2 text-sm text-text-secondary">
              {SELF_ASSESSMENT_DISCLAIMER}
            </p>
            <a
              href="/report"
              onClick={handleCtaClick}
              className="mt-fluent inline-flex min-h-[44px] items-center justify-center rounded-control border border-neutral-400 bg-bg-elevated px-5 py-2.5 text-base font-semibold text-text-primary hover:bg-bg-sunken forced-colors:border-[ButtonText]"
            >
              {SELF_ASSESSMENT_OUTCOME_INTERNAL_CTA}
              <span aria-hidden="true">&nbsp;→</span>
            </a>
          </div>
        )}
      </div>
      </div>
      </div>
    </section>
  );
}
