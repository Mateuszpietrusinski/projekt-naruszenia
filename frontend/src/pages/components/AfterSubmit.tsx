/**
 * Landing-page "Co się stanie po wysłaniu?" section —
 * port-lovable-frontend-ui.
 *
 * Replaces the previous `PostSubmitNarrative`. Renders an h2 + an ordered
 * list of 4 steps with numbered indicators.
 */
import {
  AFTER_SUBMIT_HEADING,
  AFTER_SUBMIT_INTRO,
  AFTER_SUBMIT_STEPS,
} from "@/pages/landing-copy";

export function AfterSubmit(): JSX.Element {
  return (
    <section
      id="po-wyslaniu"
      aria-labelledby="after-submit-heading"
      data-section="after-submit"
      className="bg-background"
    >
      <div className="mx-auto max-w-6xl px-5 py-20">
        <h2
          id="after-submit-heading"
          className="text-foreground"
        >
          {AFTER_SUBMIT_HEADING}
        </h2>
        <p className="mt-4 max-w-2xl text-lg leading-relaxed text-muted-foreground">
          {AFTER_SUBMIT_INTRO}
        </p>
        <ol className="mt-10 grid gap-6 md:grid-cols-2">
          {AFTER_SUBMIT_STEPS.map((step, index) => (
            <li
              key={step.title}
              className="rounded-xl border border-border bg-surface p-6 shadow-civic-sm"
            >
              <div className="flex items-start gap-4">
                <span
                  aria-hidden="true"
                  className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-primary-50 text-base font-bold tabular-nums text-primary-700"
                >
                  {index + 1}
                </span>
                <div>
                  <h3 className="text-foreground">{step.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                    {step.body}
                  </p>
                </div>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
