/**
 * Mid-page DPO callout routing to the admin login —
 * port-lovable-frontend-ui.
 *
 * Surfaces a visible affordance for IOD / administrator visitors that the
 * header link alone does not provide. Lovable's pattern: tinted surface
 * (`bg-primary-50`) panel with the heading + body + primary CTA. Cites
 * Art. 33 ust. 5 RODO in the body so the IOD knows this is the surface
 * where they fulfil the internal-register obligation.
 */
import { Link } from "react-router-dom";

import {
  DPO_CALLOUT_BODY,
  DPO_CALLOUT_CTA,
  DPO_CALLOUT_HEADING,
} from "@/pages/landing-copy";

function ArrowRightIcon(): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M5 12h14" />
      <path d="m12 5 7 7-7 7" />
    </svg>
  );
}

export function DpoCallout(): JSX.Element {
  return (
    <section
      aria-labelledby="dpo-callout-heading"
      data-section="dpo-callout"
      data-testid="dpo-callout-section"
      className="bg-background"
    >
      <div className="mx-auto max-w-6xl px-5 py-20">
        <div className="rounded-xl border border-primary-200 bg-primary-50 p-8 shadow-civic-md md:p-10">
          <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
            <div className="max-w-2xl">
              <h2
                id="dpo-callout-heading"
                className="text-foreground"
              >
                {DPO_CALLOUT_HEADING}
              </h2>
              <p className="mt-3 text-base leading-relaxed text-muted-foreground">
                {DPO_CALLOUT_BODY}
              </p>
            </div>
            <Link
              to="/admin/login"
              className="inline-flex items-center gap-2 self-start rounded-md bg-primary-600 px-5 py-3 text-base font-semibold text-text-on-brand shadow-civic-md transition hover:bg-primary-700 hover:shadow-civic-lg forced-colors:border forced-colors:border-[ButtonText] md:self-auto"
            >
              {DPO_CALLOUT_CTA}
              <ArrowRightIcon />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
