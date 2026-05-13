# Tasks: chore-landing-enhanced

Grouped so any group can be reverted independently. All work is under `frontend/`; no backend changes.

## A. Copy module + canonical Polish strings

- [x] 1. Create `frontend/src/pages/landing-copy.ts` exporting every Polish string used on the landing as named constants: `HERO_HEADLINE`, `HERO_LEAD`, `HERO_PRIMARY_CTA`, `HERO_SECONDARY_LINK`, `STAT_NUMBER` (= 14842), `STAT_CAPTION`, `STAT_SOURCE_URL`, `STAT_SOURCE_TEXT`, `PAIN_CARDS` (array of three records), `SELF_ASSESSMENT_*`, `POST_SUBMIT_*`, `DPO_CALLOUT_*`, `FAQ_ITEMS` (array of six Q&A records), `NOWOSC_BADGE_TEXT`, `FOOTER_REGULATORY_BASIS`. The canonical text values come from `docs/research/2026-ui-landing-blueprint.md`. Add a module JSDoc explaining this is the single source of truth for landing copy and pointing at the research doc.

## B. Stat counter + utility hook

- [x] 2. Create `frontend/src/shared/ui/useCountUp.ts` exporting a `useCountUp(target: number, durationMs?: number): { displayValue: number; ref: (node: Element | null) => void }` hook. Implementation: IntersectionObserver attached via the returned ref callback, threshold 0.5, fires once. RAF-driven step from 0 to `target` over `durationMs` (default 1500). When `window.matchMedia('(prefers-reduced-motion: reduce)').matches`, set `displayValue = target` immediately and skip the observer. JSDoc explains the contract.
- [x] 3. Create `frontend/src/pages/components/StatCounter.tsx`: consumes `useCountUp`, formats the number via `new Intl.NumberFormat('pl-PL').format(value)` (Polish non-breaking-space separator), renders inside an `<output aria-live="polite">` with the caption + source link adjacent. Source link has `rel="noopener noreferrer"` and `target="_blank"`.
- [x] 4. Write `frontend/src/shared/ui/__tests__/useCountUp.test.ts`: assert the hook starts at 0, advances to `target` when the element enters the viewport (mock IntersectionObserver), and skips the animation when reduced-motion is preferred.
- [x] 5. Write `frontend/src/pages/components/__tests__/StatCounter.test.tsx`: render assertions (number formatted with non-breaking space, caption matches, source link has the documented href + rel + target).

## C. Hero preview card

- [x] 6. Create `frontend/src/pages/components/HeroPreviewCard.tsx` that renders a `<figure aria-labelledby="hero-preview-caption">` containing:
  - A `<code>AHE-2026-042</code>` element.
  - The real `<StatusBadge status="SUBMITTED" />` component imported from `@/shared/ui/StatusBadge`.
  - The real `<RiskLevelPill level="HIGH" />` component imported from `@/shared/ui/RiskLevelPill`.
  - A sample timestamp `12.05.2026, 14:32` and a sample IOD note line.
  - A "PRZYKŁAD" watermark span with `aria-hidden="true"` positioned over the card via CSS.
  - A `<figcaption id="hero-preview-caption" className="sr-only">Przykład numeru sprawy — nie jest to prawdziwe zgłoszenie</figcaption>`.
- [x] 7. Write `frontend/src/pages/components/__tests__/HeroPreviewCard.test.tsx`: render assertions for the AHE-2026-042 code, the presence of StatusBadge + RiskLevelPill, the visually-hidden figcaption text, and the aria-hidden watermark.

## D. Pain cards

- [x] 8. Create `frontend/src/pages/components/PainCards.tsx`: renders three cards in the documented order, each card uses the `.lp-stagger-fade` class (defined in task 17). Card structure: `<article>` with an `<h3>` (question), `<p>` (body), and an anchor link with `href="#self-assessment" | "#how-it-works" | "#post-submit"`. Links have the literal text suffix " →" rendered via a `<span aria-hidden="true">` so screen readers don't announce the arrow.
- [x] 9. Write `frontend/src/pages/components/__tests__/PainCards.test.tsx`: assert three cards in DOM order with the documented headings and anchor hrefs.

## E. Self-assessment (new capability)

- [x] 10. Create `frontend/src/pages/components/SelfAssessment.tsx` exporting the React component. Local state via `useState`: `{ step1: Set<BreachEventType>, step2: Set<DataCategory>, step3: EncryptionState | null }` where each enum is defined inline (small enums, not worth a shared module). Three `<fieldset>` groups with `<legend>` matching the documented Krok 1/2/3 questions. Krok 1 and Krok 2 use checkbox inputs; Krok 3 uses radio inputs grouped by a `name` attribute. The outcome panel renders below Krok 3 only when ALL three steps have at least one selection.
- [x] 11. Implement the outcome function in the same file (pure, top-level, NOT inside the component): `function assessOutcome(state): 'probable_uodo' | 'internal_only'`. Logic: `probable_uodo` if `step1.size > 0 && step2.size > 0 && step3 !== 'encrypted_safe'`; else `internal_only`.
- [x] 12. Render outcome panel with the documented headings + body + CTA per branch. Both branches render the disclaimer "Wynik nie zastępuje opinii Inspektora Ochrony Danych — formularz jest jedynie wstępną wskazówką." Both CTAs link to `/report` via the View-Transitions navigation helper (task 19).
- [x] 13. Wrap the section in `<section id="self-assessment" aria-labelledby="self-assessment-heading">`. The h2 heading is the section's accessible name.
- [x] 14. Write `frontend/src/pages/components/__tests__/SelfAssessment.test.tsx` covering every Gherkin scenario from `openspec/changes/chore-landing-enhanced/specs/frontend-self-assessment/spec.md`: the 5/6/3 control counts, the probable-uodo outcome path, the internal-only outcome path, the disclaimer presence, the incomplete-selections suppression, and the no-persistence-on-reload (`localStorage.length === 0` and `sessionStorage.length === 0` after navigation away and back via React state reset).

## F. Post-submit narrative + DPO callout + FAQ

- [x] 15. Create `frontend/src/pages/components/PostSubmitNarrative.tsx`: `<section id="post-submit">` containing the documented heading, an ordered list (`<ol>`) with 4 `<li>` step items, AND a static receipt card with the same shape as `<HeroPreviewCard>` (re-use the same component with the same fixture data).
- [x] 16. Create `frontend/src/pages/components/DpoCallout.tsx`: `<section>` with the documented heading "Jesteś IOD lub administratorem?", a `<p>` containing the Art. 33 ust. 5 RODO body, and a `<Link to="/admin/login">` with the text "Otwórz panel IOD →" (arrow in `<span aria-hidden="true">`).
- [x] 17. Create `frontend/src/pages/components/LandingFaq.tsx`: 6 `<details>` elements wrapping a `<summary>question</summary>` + body. None of the `<details>` have the `open` attribute set initially. Source the 6 questions and answers from `landing-copy.ts` `FAQ_ITEMS` array.
- [x] 18. Write `__tests__/PostSubmitNarrative.test.tsx`, `__tests__/DpoCallout.test.tsx`, `__tests__/LandingFaq.test.tsx` covering the corresponding spec scenarios.

## G. View Transitions helper + AppHeader badge

- [x] 19. Create `frontend/src/shared/ui/withViewTransition.ts` exporting `navigateWithTransition(navigate: NavigateFunction, to: string): void`. Feature-detect via `'startViewTransition' in document`; if available, wrap the navigate call in `document.startViewTransition(() => { flushSync(() => navigate(to)); })`; otherwise call `navigate(to)` directly. JSDoc explains the Firefox-fallback path.
- [x] 20. Update `frontend/src/shared/ui/AppHeader.tsx`:
  - Add optional prop `nowoscBadge?: { text: string; href: string }`.
  - When provided, render a pill-styled `<a>` between the wordmark and the "Panel IOD" link. The anchor has `data-todo="changelog"` AND the prop's `href`.
  - When prop is undefined or absent, render nothing — no badge slot, no padding.
- [x] 21. Update the existing `__tests__/AppHeader.test.tsx`: add a test that asserts the badge renders when the prop is provided, and a test that asserts no element with `data-todo="changelog"` exists when the prop is absent.

## H. CSS additions

- [x] 22. Append to `frontend/src/index.css`:
  - `@keyframes lp-fade-in { from { opacity: 0; } to { opacity: 1; } }`
  - `.lp-stagger-fade { opacity: 0; animation: lp-fade-in 600ms ease-out forwards; animation-timeline: view(); animation-range: entry 0% entry 25%; }`
  - `.lp-stagger-fade:nth-child(2) { animation-delay: 80ms; } .lp-stagger-fade:nth-child(3) { animation-delay: 160ms; } .lp-stagger-fade:nth-child(4) { animation-delay: 240ms; }`
  - `@media (prefers-reduced-motion: reduce) { .lp-stagger-fade { opacity: 1; animation: none; } }`

## I. HomePage rewrite + integration

- [x] 23. Rewrite `frontend/src/pages/HomePage.tsx` to compose the new sections in this exact order: `<SkipToMain />` → `<AppHeader nowoscBadge={...} />` → `<main id="main-content">` containing { Hero (left column with H1+lead+CTA, right column with `<HeroPreviewCard>`) → `<StatCounter />` → `<PainCards />` → `<SelfAssessment />` → trust cards (existing 3+1) → `<PostSubmitNarrative />` → existing "Jak działa zgłoszenie?" 3-step explainer with `id="how-it-works"` → `<DpoCallout />` → secondary CTA band → `<LandingFaq />` } → `<AppFooter />`.
- [x] 24. Apply `lp-stagger-fade` className to each card-style element in the trust-cards section, pain-cards section, and the explainer steps. Order matters — first-child has no delay.
- [x] 25. Update the existing primary CTA click handler to call `navigateWithTransition(navigate, '/report')` instead of the default `<Link>` semantics. Use `<button>` with the navigation helper for the View Transitions path; keep the link semantics by setting the button role appropriately, OR keep `<Link>` and wire the helper via `onClick`+`preventDefault`. Implementer's choice — pick whichever keeps the keyboard accessibility cleanest. Document the choice in the component JSDoc.
- [x] 26. Update `frontend/src/shared/ui/AppFooter.tsx` to render the new `Oparte na: GDPR Art. 33 · UODO ZSI` line in `text-muted` `text-xs` between the project credit and the existing links. If you also implement OQ-1, add the 24px monochrome EU-flag SVG inline next to "Dane przechowywane w UE" with `aria-hidden="true"`.
- [x] 27. Update `frontend/src/pages/__tests__/HomePage.test.tsx`: existing 15 tests must continue to pass (landmarks, headline, primary CTA, skip link, no scaffolding text). Add a new test asserting the section order from spec scenario "Sections render in the documented order."
- [x] 28. Write `frontend/src/pages/__tests__/HomePage.enhanced.test.tsx`: integration test mounting `<HomePage>` and asserting every new section is present, in the right order, with the documented anchor ids. Mock View Transitions API: provide a recorded mock for `document.startViewTransition` and assert it is invoked exactly once when the primary CTA click is simulated.

## J. Verification

- [x] 29. `cd frontend && npm run typecheck` — clean.
- [x] 30. `cd frontend && npm run lint` — clean.
- [x] 31. `cd frontend && npm run test -- --run` — baseline 270 + new component + integration tests pass (expect ~320+).
- [x] 32. `cd frontend && npm run build` — clean. Confirm `dist/` does NOT contain any new Google CDN URL (the design-system change already verified this; rerun as a regression check).
- [x] 33. Re-run the 14-item accessibility audit checklist from `docs/checklists/landing-page-a11y.md` against the enhanced landing. Specifically re-verify:
  - 25b — primary CTA contrast still 7.33:1 (unchanged tokens).
  - 25e — primary CTA height + width still ≥ 44 × 200.
  - 25f — focus indicator still visible on every new interactive element (counter source link, FAQ summaries, self-assessment checkboxes/radios, anchor links in pain cards, DPO callout link, Nowość badge anchor).
  - 25j — no horizontal scroll at 320 px viewport with all new sections.
  - 25l — forced-colors mode: receipt mocks, badges, counter, FAQ summaries all remain operable.
  - 25m — `prefers-reduced-motion: reduce` collapses the stagger-fade and counter animation.

## K. Documentation

- [x] 34. Append a section to `docs/checklists/landing-page-a11y.md` titled "Enhanced landing — additional checks" with 5-7 new bullet items specific to the new components (counter aria-live, watermark aria-hidden + figcaption truth, View Transitions feature-detect, native `<details>` keyboard test, anchor smooth-scroll respects reduced-motion).
- [x] 35. Update `CLAUDE.md` "Where things live" table: add a row `"Edit landing page copy" → frontend/src/pages/landing-copy.ts`.
