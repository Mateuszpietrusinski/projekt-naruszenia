/**
 * Landing-page "Jak to działa" section — port-lovable-frontend-ui.
 *
 * Anchor target `#jak-to-dziala`. Renders an h2 + three numbered step
 * blocks: form sections A–J, conditional validation, public reference
 * number + copy-to-clipboard confirmation.
 */
import { HOW_IT_WORKS_HEADING, HOW_IT_WORKS_STEPS } from "@/pages/landing-copy";

export function HowItWorks(): JSX.Element {
  return (
    <section
      id="jak-to-dziala"
      aria-labelledby="how-heading"
      data-section="how-it-works"
      className="bg-surface-sunken"
    >
      <div className="mx-auto max-w-6xl px-5 py-20">
        <h2 id="how-heading" className="text-foreground">
          {HOW_IT_WORKS_HEADING}
        </h2>
        <ol className="mt-10 grid gap-6 md:grid-cols-3">
          {HOW_IT_WORKS_STEPS.map((step, index) => (
            <li
              key={step.title}
              className="relative rounded-xl border border-border bg-surface p-6 shadow-civic-sm"
            >
              <span
                aria-hidden="true"
                className="pointer-events-none absolute right-4 top-2 select-none text-[56px] font-black leading-none text-primary-100"
              >
                {String(index + 1).padStart(2, "0")}
              </span>
              <div className="relative">
                <p
                  aria-hidden="true"
                  className="text-2xl font-bold text-primary-700"
                >
                  {index + 1}
                </p>
                <h3 className="mt-3 text-foreground">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                  {step.body}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
