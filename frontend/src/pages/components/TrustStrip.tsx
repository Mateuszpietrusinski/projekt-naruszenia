/**
 * Landing-page trust strip — port-lovable-frontend-ui.
 *
 * Four icon+label trust signals rendered as a horizontal strip at md: and
 * above, 2×2 grid below. Each icon is `aria-hidden="true"`; the label is
 * the screen-reader truth.
 */
import { TRUST_ITEMS } from "@/pages/landing-copy";

function ShieldIcon(): JSX.Element {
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
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    </svg>
  );
}

function LockIcon(): JSX.Element {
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
      <rect x="3" y="11" width="18" height="11" rx="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </svg>
  );
}

function ClockIcon(): JSX.Element {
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
      <circle cx="12" cy="12" r="10" />
      <polyline points="12 6 12 12 16 14" />
    </svg>
  );
}

function EuIcon(): JSX.Element {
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
      <circle cx="12" cy="12" r="10" />
      <circle cx="12" cy="12" r="4" />
    </svg>
  );
}

const ICON_MAP: Record<string, () => JSX.Element> = {
  shield: ShieldIcon,
  lock: LockIcon,
  clock: ClockIcon,
  eu: EuIcon,
};

export function TrustStrip(): JSX.Element {
  return (
    <section
      aria-label="Sygnały zaufania"
      data-section="trust"
      className="border-y border-border bg-surface-tinted"
    >
      <div className="mx-auto grid max-w-6xl grid-cols-2 gap-4 px-5 py-6 md:grid-cols-4">
        {TRUST_ITEMS.map((item) => {
          const Icon = ICON_MAP[item.icon] ?? ShieldIcon;
          return (
            <div
              key={item.label}
              className="flex items-center gap-3 text-sm font-medium text-foreground"
            >
              <span className="grid h-9 w-9 place-items-center rounded-md bg-primary-50 text-primary-700">
                <Icon />
              </span>
              <span>{item.label}</span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
