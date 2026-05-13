/**
 * Landing-page hero — port-lovable-frontend-ui.
 *
 * Mirrors lovable's hero composition:
 *   - decorative breathing-orb behind the content (aria-hidden, gated by
 *     `prefers-reduced-motion`);
 *   - "Zgodne z RODO Art. 33 i 34" compliance badge;
 *   - h1 with the canonical headline (non-breaking space between
 *     "ochrony" and "danych" per the spec);
 *   - lead paragraph that bolds "72 godzin";
 *   - primary CTA "Rozpocznij zgłoszenie" → `/report` (filled primary
 *     button with `shadow-civic-md`);
 *   - secondary anchor link "Sprawdź, czy to naruszenie" → `#samoocena`;
 *   - 3-stat description list with final values rendered on first paint.
 */
import { Link } from "react-router-dom";

import {
  HERO_BADGE,
  HERO_HEADLINE,
  HERO_LEAD_PREFIX,
  HERO_LEAD_SUFFIX,
  HERO_PRIMARY_CTA,
  HERO_SECONDARY_LINK,
  HERO_STATS,
} from "@/pages/landing-copy";

function ArrowRightIcon({
  size = 20,
  className,
}: {
  readonly size?: number;
  readonly className?: string;
}): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M5 12h14" />
      <path d="m12 5 7 7-7 7" />
    </svg>
  );
}

export function Hero(): JSX.Element {
  return (
    <section
      aria-labelledby="hero-heading"
      data-section="hero"
      className="relative overflow-hidden"
    >
      {/* Decorative breathing orb behind the hero content. */}
      <div
        aria-hidden="true"
        className="orb-breathe pointer-events-none absolute -top-32 left-1/2 -z-0 h-[640px] w-[640px] -translate-x-1/2 rounded-full"
        style={{
          background:
            "radial-gradient(closest-side, oklch(0.88 0.058 233 / 0.55), transparent 70%)",
        }}
      />
      <div className="relative mx-auto grid max-w-6xl items-start gap-12 px-5 pb-20 pt-16 lg:grid-cols-[1.15fr_1fr] lg:pt-24">
        <div>
          <div className="inline-flex items-center gap-2 rounded-md border border-primary-200 bg-primary-50 px-3 py-1.5 text-xs font-medium text-primary-700">
            <span
              aria-hidden="true"
              className="h-1.5 w-1.5 rounded-full bg-primary-600"
            />
            {HERO_BADGE}
          </div>
          <h1
            id="hero-heading"
            className="mt-6 text-foreground"
          >
            {HERO_HEADLINE}
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-muted-foreground">
            {HERO_LEAD_PREFIX}
            <strong className="text-foreground">72 godzin</strong>
            {HERO_LEAD_SUFFIX}
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              to="/report"
              className="group inline-flex items-center gap-2 rounded-md bg-primary-600 px-5 py-3 text-base font-semibold text-text-on-brand shadow-civic-md transition hover:bg-primary-700 hover:shadow-civic-lg forced-colors:border forced-colors:border-[ButtonText]"
            >
              {HERO_PRIMARY_CTA}
              <ArrowRightIcon
                size={20}
                className="transition-transform group-hover:translate-x-0.5"
              />
            </Link>
            <a
              href="#samoocena"
              className="inline-flex items-center gap-2 rounded-md border border-border-strong bg-surface px-5 py-3 text-base font-medium text-foreground hover:bg-surface-tinted"
            >
              {HERO_SECONDARY_LINK}
            </a>
          </div>
          <dl className="mt-10 grid max-w-lg grid-cols-3 gap-6 border-t border-border pt-6 text-sm">
            {HERO_STATS.map((stat) => (
              <div key={stat.label}>
                <dt className="text-muted-foreground">{stat.label}</dt>
                <dd className="mt-1 text-2xl font-bold tracking-tight text-foreground tabular-nums">
                  {stat.value}
                </dd>
                <p className="mt-1 text-xs text-muted-foreground">{stat.note}</p>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}
