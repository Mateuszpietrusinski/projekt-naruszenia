/**
 * Landing-page FAQ — port-lovable-frontend-ui.
 *
 * Six native `<details class="faq">` accordion items at `#faq`. No
 * JavaScript state; works without React rehydration. The chevron rotates
 * via CSS rules declared in `index.css`.
 */
import { FAQ_HEADING, FAQ_ITEMS } from "@/pages/landing-copy";

function ChevronRightIcon(): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      className="chev"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <polyline points="9 6 15 12 9 18" />
    </svg>
  );
}

export function Faq(): JSX.Element {
  return (
    <section
      id="faq"
      aria-labelledby="faq-heading"
      data-section="faq"
      className="bg-surface-tinted"
    >
      <div className="mx-auto max-w-3xl px-5 py-20">
        <h2 id="faq-heading" className="text-foreground">
          {FAQ_HEADING}
        </h2>
        <div className="mt-10 space-y-3">
          {FAQ_ITEMS.map((item) => (
            <details
              key={item.question}
              className="faq group rounded-xl border border-border bg-surface p-5"
            >
              <summary className="flex items-center justify-between gap-4 text-base font-semibold text-foreground">
                <span>{item.question}</span>
                <span
                  aria-hidden="true"
                  className="grid h-6 w-6 shrink-0 place-items-center text-primary-700"
                >
                  <ChevronRightIcon />
                </span>
              </summary>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                {item.answer}
              </p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
