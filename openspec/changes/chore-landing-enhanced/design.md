# Design: chore-landing-enhanced

## Context

`docs/research/2026-ui-landing-blueprint.md` is the binding research bundle for this change. It captures three parallel agent investigations (PM + trend + competitive) that independently converged on seven moves. The existing design tokens (`chore-frontend-design-system`) stay unchanged; this change consumes them.

The visual register is unchanged: civic-trust, Inter variable, OKLCH palette, semantic colors, AAA contrast on the primary CTA. What changes is the BODY of the landing page — more sections, real proof points, a product preview where there was a regulation quote, and a self-assessment surface where there was a placeholder.

## Goals / Non-Goals

**Goals**
- Convert the landing from "wireframe with classes applied" into a tool-product landing that signals "this is a real reporting instrument."
- Add the seven research-convergent moves without breaking the WCAG 2.2 AA floor.
- Stay within the existing design tokens — no new colors, no new font, no new spacing scale.
- Keep page rendering deterministic under `prefers-reduced-motion`.

**Non-Goals**
- Form redesign (`/report`).
- Admin re-skin.
- Real `/changelog` route behind the "Nowość" badge.
- Custom animation library (Framer Motion / react-spring).
- A11y statement page or GDPR data-processing page content — those remain placeholder `href="#"` links.
- Backend changes — the self-assessment is pure client-side.

## Decisions

### D1 — `HeroPreviewCard` reuses real design-system components

The right column shows `<StatusBadge status="SUBMITTED" />` + `<RiskLevelPill level="HIGH" />` + a `<code>AHE-2026-042</code>` element, NOT a custom-styled card. This guarantees:
- The hero preview is visually identical to the real admin detail view a DPO sees.
- A token change (e.g., the `chore-quality-pass` retention/event-type work) updates the hero preview for free.
- No duplicated styling — single source of truth for status visualization.

The card is wrapped in a `<figure aria-labelledby="hero-preview-label">` with a visually-included `<figcaption id="hero-preview-label">` reading `Przykład numeru sprawy — nie jest to prawdziwe zgłoszenie`. The "PRZYKŁAD" watermark is a `<span aria-hidden="true">` over the card; the figcaption is the screen-reader truth source.

### D2 — `StatCounter` is a 30-line IntersectionObserver hook + render

Pure React, no animation library. The hook:

```text
useCountUp(target: number, durationMs = 1500) returns:
  - displayValue: number
  - ref: callback ref that attaches an IntersectionObserver
  - the observer triggers ONCE on first entry (threshold 0.5)
  - if prefers-reduced-motion: reduce, set displayValue = target immediately
```

The component renders a `<span aria-live="polite">` with the value formatted as `14 842` (Polish thousands separator is a thin non-breaking space ` `). The aria-live polite ensures the screen reader announces the final value when it lands, NOT every interim number — that would be 60 announcements per second.

**Alternatives considered**
- `react-countup` library — rejected: 4 KB gz dependency for 30 lines of code we can own.
- CSS `@property` with `transition` on a custom counter — works in Chrome only, no Firefox. Rejected.
- Web Animations API — overkill.

### D3 — Self-assessment is local state, no routing

The decision tree lives entirely in the `<SelfAssessment>` component. State shape:

```text
{
  step1: Set<BreachEventType>,
  step2: Set<DataCategory>,
  step3: "encrypted_safe" | "exposed" | "unknown" | null
}
```

Outcome computed via pure function `assessOutcome(state): "probable_uodo" | "internal_only"`. Two outcome panels (positive and negative) are conditionally rendered with a 200 ms fade (gated behind reduced-motion). Both outcomes link to `/report` — there is no "you don't need to do anything" branch. The framing differs (UODO-notify vs internal-only documentation), not the destination.

**Alternatives considered**
- A separate `/self-assessment` route — rejected: a stressed user clicking through a new route adds friction we don't need.
- A modal — rejected: modals trap focus and obscure the rest of the landing.
- A URL-state-driven wizard (`?step=1`) — rejected: clutters browser history with intermediate decision states.

### D4 — Stagger-in via CSS `animation-timeline: view()`, not JavaScript

The trust cards + pain cards + explainer steps animate via a single CSS class `.lp-stagger-fade`:

```css
.lp-stagger-fade {
  opacity: 0;
  animation: lp-fade-in 600ms ease-out forwards;
  animation-timeline: view();
  animation-range: entry 0% entry 25%;
}
.lp-stagger-fade:nth-child(2) { animation-delay: 80ms; }
.lp-stagger-fade:nth-child(3) { animation-delay: 160ms; }
.lp-stagger-fade:nth-child(4) { animation-delay: 240ms; }
@media (prefers-reduced-motion: reduce) {
  .lp-stagger-fade { opacity: 1; animation: none; }
}
@keyframes lp-fade-in { to { opacity: 1; } }
```

`animation-timeline: view()` is supported in Chrome/Edge/Safari (Chrome 115+, Safari 26+, Firefox progressive). Firefox without support degrades gracefully: the `animation` runs on render rather than on viewport entry, which means cards render visible on page load. Acceptable degradation — the WORST case is "no stagger animation at all," not "broken layout."

**Alternatives considered**
- IntersectionObserver + class toggle — works in all browsers but requires JS state. Rejected because the CSS-only path is simpler and the Firefox fallback is acceptable.
- `@starting-style` (Chrome 117+) — adds another fallback layer. Rejected.

### D5 — View Transitions on `/` → `/report` only

Only the primary CTA click triggers `document.startViewTransition()`. The secondary "lub sprawdź..." link is an in-page anchor, not a route change. The Self-Assessment outcome CTAs also use `startViewTransition()` for the same `/report` navigation.

Browser support: Chrome 111+, Edge 111+, Safari 18+. Firefox: no native support yet. Fallback: feature-detect via `if ('startViewTransition' in document)` — if absent, navigate synchronously.

Implementation lives in a small helper `frontend/src/shared/ui/withViewTransition.ts`:

```text
export function navigateWithTransition(navigate: NavigateFn, to: string): void {
  if (typeof document.startViewTransition === 'function') {
    document.startViewTransition(() => { flushSync(() => navigate(to)); });
  } else {
    navigate(to);
  }
}
```

Used in `HomePage.tsx`'s primary CTA click handler.

### D6 — `<AppHeader>` gets a `nowoscBadge` prop with a default value

Rather than hardcoding "Nowość — Eksport UODO PDF dostępny" inside `<AppHeader>`, the component accepts an optional `nowoscBadge?: { text: string; href: string }` prop. The landing page passes the current value:

```text
<AppHeader nowoscBadge={{ text: "Nowość — Eksport UODO PDF dostępny", href: "#" }} />
```

The `/admin/login` and other surfaces that consume `<AppHeader>` pass NO badge prop, defaulting to no badge rendered. This keeps the badge a property of the home page surface, not a global header concern.

The badge link has `data-todo="changelog"` and a code comment pointing at the future `/changelog` route. Removable in one line if the academic panel asks.

### D7 — FAQ as native `<details>`, not a JS accordion

Six question/answer pairs rendered as `<details><summary>question</summary>answer</details>`. Pros: zero JS, native keyboard support (Enter to toggle), screen-reader announces `expanded`/`collapsed` state for free, works in `forced-colors` mode without any extra rule. The visual styling (border, padding, hover state) uses the existing design tokens — no custom component library.

### D8 — Section ordering is canonical and locked

Final section order in the page body, top to bottom:

1. `<header>` with wordmark + Nowość badge + Panel IOD link
2. Hero (h1 + lead + primary CTA + secondary self-assessment link) + `<HeroPreviewCard>` right column
3. `<StatCounter>` row with UODO 14 842 stat
4. `<PainCards>` (3 cards)
5. `<SelfAssessment>` (3-question tree, default collapsed-ish but visible)
6. `<TrustCards>` (existing 3+1 cards from `chore-frontend-design-system`)
7. `<PostSubmitNarrative>` (4-step + receipt mock)
8. `<HowItWorks>` (existing 3-step explainer, copy unchanged)
9. `<DpoCallout>` (mid-page DPO routing)
10. Secondary CTA band (existing, copy unchanged)
11. `<LandingFaq>` (6 Polish Q&A)
12. `<AppFooter>` (existing + new `Oparte na: GDPR Art. 33 · UODO ZSI` line)

The order is locked in the spec scenarios — a future change cannot reorder without amending the spec.

### D9 — All new copy lives in `pages/landing-copy.ts`, NOT inline in components

A single module `frontend/src/pages/landing-copy.ts` exports every Polish string from this change as named constants. The component files import what they need. This:
- Lets a language reviewer (or the academic panel) audit all copy in one file.
- Removes JSX clutter — each component focuses on layout.
- Makes the future i18n migration trivial (single keyset, no string-extraction step).

The trade-off: one extra import per component. Acceptable.

## Risks / Trade-offs

- **[D1 mock-data confusion]** The hero preview card looks real enough to be misread. → Mitigation: `aria-label` on the figure + visible "PRZYKŁAD" watermark + figcaption announcing the example status. Test asserts all three.
- **[D2 counter on first paint]** Counter triggers when the stat enters the viewport, but on a short mobile page everything is in viewport on load. → Mitigation: IntersectionObserver fires on initial mount as well as on scroll, which is correct behaviour. The 1.5 s duration is short enough to feel responsive, not gimmicky.
- **[D3 self-assessment is not GDPR-accurate]** Three questions cannot replicate the full Art. 33 decision logic. → Mitigation: both outcome panels include a disclaimer line `Wynik nie zastępuje opinii Inspektora Ochrony Danych — formularz jest jedynie wstępną wskazówką.` Test asserts the disclaimer renders.
- **[D4 Firefox stagger fallback]** Firefox without `animation-timeline: view()` shows cards visible from page load. → Mitigation: documented as acceptable degradation. No additional code path.
- **[D5 View Transitions browser support]** Firefox users get instant navigation. → Mitigation: feature-detect + fall back; no UI breakage.
- **[D6 changelog placeholder]** "Nowość" badge links to `#` and exposes a `data-todo`. The academic panel may ask for a real changelog. → Mitigation: trivial to swap the `href` once the changelog route exists; the proposal explicitly defers the route.
- **[D8 page length on mobile]** 10 content sections on a 375 px viewport require ~3000 px scroll. → Mitigation: smooth-scroll anchor links in pain cards mean the user can jump rather than scroll. The first-paint hero still fits in one viewport.
- **[Token revision pressure]** The `chore-quality-pass` follow-up flagged that `danger` actually measures 5.85:1 (not 7:1 AAA) on `bg-page`. This change doesn't touch the token, but the receipt mock's `RiskLevelPill = HIGH` renders in the suboptimal-contrast color. → Mitigation: out of scope for this change; tracked separately as a token-revision follow-up.

## Migration Plan

1. Land new copy module first (`pages/landing-copy.ts`). Pure data, zero risk.
2. Land new component files in order: `StatCounter`, `HeroPreviewCard`, `PainCards`, `SelfAssessment`, `PostSubmitNarrative`, `DpoCallout`, `LandingFaq`. Each ships with its test file.
3. Land the `<AppHeader nowoscBadge>` extension. Existing test must not break.
4. Land the `index.css` additions (`@keyframes lp-fade-in`, `.lp-stagger-fade` rule).
5. Rewrite `HomePage.tsx` to compose the new sections.
6. Update `HomePage.test.tsx` + add `HomePage.enhanced.test.tsx`.
7. Run full frontend gate. Run manual accessibility audit checklist at `docs/checklists/landing-page-a11y.md`.
8. Visual smoke-test in Chrome (View Transition cross-fade) + Firefox (graceful fallback) + Safari (View Transitions + stagger).

Rollback: single `git revert` of the apply commit restores the previous (post-`chore-frontend-design-system`) landing. No DB or backend touched.

## Open Questions

- **OQ-1** — EU flag SVG icon in the footer next to "Dane w UE"? Default decision: **yes**, 24 px monochrome SVG using the official 12-stars geometry, `aria-hidden="true"` (the text "Dane przechowywane w UE" is the screen-reader truth). Use `forced-color-adjust: auto` so it renders sensibly in WHCM.
- **OQ-2** — Should the receipt mock in the hero use `status="SUBMITTED"` or `status="IN_REVIEW"`? Default decision: **`SUBMITTED`**. It is the most representative initial status; a reporter seeing the example understands "this is what I get after submitting" without needing to know what `IN_REVIEW` means.
- **OQ-3** — Should the stat counter format the number with Polish thousands separator (`14 842`, non-breaking space) or no separator (`14842`)? Default decision: **with separator**, using `Intl.NumberFormat('pl-PL').format(14842)`. Native Polish reading convention.
- **OQ-4** — Should the self-assessment remember choices across browser refresh? Default decision: **no**. No `localStorage` (matches PRD-027 spirit even though this isn't an auth surface), no URL state. Each visit starts fresh.
- **OQ-5** — Should the "Nowość" badge be removed before the academic panel demo? Default decision: **keep it**. The badge signals active development, which is a positive signal for academic evaluation. The link is `href="#"` with a clear `data-todo` so a panel member who clicks it sees no broken page.
