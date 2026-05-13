# Proposal: chore-landing-enhanced

## Why

The previous change `chore-frontend-design-system` shipped the design tokens (OKLCH, Inter, semantic colors) plus a clean but minimal landing page. The user assessment: "not what I had in mind" — visually correct but emotionally inert. The page reads as a wireframe with classes applied: every section uses the same elevated-card surface, the hero right-column is a regulation blockquote, there is no proof, no narrative of what happens after submission, no self-assessment path, no real product preview. A stressed reporter arriving from an email link gets four bland blocks and a button.

Three parallel research agents (product-manager + trend-analyst + competitive-analyst, sessions 2026-05-12) independently converged on the same seven moves to fix this without breaking the civic-trust register or adding any new design tokens. Their consolidated findings are at `docs/research/2026-ui-landing-blueprint.md`. The closest single competitive reference identified across both visual and product axes is Mercury (mercury.com): same regulated-product shape, product-screenshot hero, named institutional partnerships, non-rounded specific numbers, zero gradients/characters/AI-era framing.

This change adopts the seven convergent moves + three additional discretionary moves. Existing tokens stay; no new dependency; no admin re-skin; no form redesign.

## What Changes

- **Hero right column becomes a product preview card.** The Art. 33 blockquote is retired. Replaced with a styled mock of the case-confirmation receipt: `AHE-2026-042 · Status: Zarejestrowane · Otrzymano: 12.05.2026, 14:32 UTC · Ryzyko: WYSOKIE · IOD: W trakcie oceny`, using the REAL `<StatusBadge>` and `<RiskLevelPill>` components from the design system. A faint "PRZYKŁAD" watermark in `text-muted` confirms it is illustrative.
- **Stat bar below the hero CTA.** Single-line: `14 842 zgłoszeń naruszeń przyjętych przez UODO w 2024 r.` with attribution link `źródło: Sprawozdanie roczne UODO 2024 ↗` (https://uodo.gov.pl/en/553/2063). Counter animates `0 → 14842` over 1.5 s on IntersectionObserver entry; immediately settles at final value when `prefers-reduced-motion: reduce`.
- **Three editorial pain cards** as a new section between the hero/stat and the trust signals: `Boisz się, że to nie naruszenie?` · `Nie wiesz, które pola są obowiązkowe?` · `Co się stanie po wysłaniu?`. Each card anchors-scrolls to the corresponding deeper section.
- **Self-assessment section** (NEW capability). 3-question yes/no decision tree implemented in client-side state (no backend call). Routes to the appropriate framing: "Prawdopodobnie zgłosić" → `/report` CTA OR "Wewnętrznie udokumentuj" → `/report` CTA with internal-only copy. Inline accessible; opens via the secondary hero link AND via the first pain card anchor.
- **"Co się stanie po wysłaniu?" section** (NEW). 4-step narrative + a static receipt card identical to the hero mock. Closes the `benchmarks.md` anti-pattern #1 (`po wysłaniu cisza`).
- **DPO callout** as a visible mid-page section. Replaces (does NOT remove) the tiny header link. `Jesteś IOD lub administratorem?` heading + 2-sentence rationale + `Otwórz panel IOD →` link to `/admin/login`.
- **FAQ section** (NEW). 6 Polish questions in an accessible `<details>` accordion (no JS, no animation library). Final Polish text is in `docs/research/2026-ui-landing-blueprint.md` §FAQ.
- **Footer extension.** Adds a single muted line `Oparte na: GDPR Art. 33 · UODO ZSI` between the project credit and the existing accessibility/GDPR links. Optionally a 24px monochrome EU-flag SVG adjacent to "Dane przechowywane w UE" if the implementer agrees with OQ-1.
- **Hero typography upgrade.** h1 weight bumps from `font-bold` (700) to `font-extrabold` (800) at `lg:` breakpoint with `lg:tracking-tighter` (-0.04em). One-line change, zero accessibility cost.
- **"Nowość" badge in `<AppHeader>`.** Small pill: `Nowość — Eksport UODO PDF dostępny` linking to a placeholder `/changelog` route (the route itself is OUT OF SCOPE; the badge ships with `href="#"` and a `data-todo="changelog"` attribute). Removable in one line if the academic panel asks.
- **Opacity-only stagger-in motion.** Trust cards, pain cards, and explainer steps fade in (opacity 0 → 1) on viewport entry with 80 ms stagger. Implemented in CSS via `animation-timeline: view()` with `animation-range: entry 0% entry 25%`. Gated behind `@media (not (prefers-reduced-motion: reduce))`. NO translate, NO scale, opacity only — WCAG 2.1 AA compliant.
- **View Transitions API cross-fade** on `/` → `/report` navigation. Single `document.startViewTransition(() => navigate(...))` call in the primary CTA click handler. Falls back to instant navigation in Firefox + older browsers.

NOT in scope:
- Admin panel re-skin or any change under `frontend/src/features/admin-*/`.
- Form (`/report`) layout changes.
- The placeholder `/changelog` route the "Nowość" badge links to.
- Email confirmation UI.
- New npm dependencies — counter animation is a 20-line IntersectionObserver hook, no `react-spring`, no `framer-motion`.
- Manual dark-mode toggle UI.
- Compact-density toggle for admin panel.

## Capabilities

### New Capabilities

- `frontend-self-assessment` — 3-question yes/no decision tree on the landing page that helps an unsure reporter decide whether their incident warrants a UODO notification, and routes them into the `/report` form with the appropriate framing. Pure client-side state; no backend call; no data persisted.

### Modified Capabilities

- `frontend-design-system` — the landing-page section of this capability gains seven new requirements (hero product preview, stat bar, pain cards, post-submit section, DPO callout, FAQ, view transition). The existing design-token requirements (OKLCH palette, Inter, fluid type scale, prefers-reduced-motion, focus indicator, AppHeader/AppFooter) are unchanged.

## Impact

### Code

- **Modified**: `frontend/src/pages/HomePage.tsx` — full rewrite of the `<main>` body (header, footer, primary CTA, trust cards stay). Adds 7 new sections.
- **Modified**: `frontend/src/shared/ui/AppHeader.tsx` — adds the "Nowość" badge with a feature-flag-style boolean prop so it can be hidden without re-deploying.
- **Modified**: `frontend/src/index.css` — adds the `@keyframes fade-in` declaration + the `animation-timeline: view()` rule scoped to `.lp-stagger-fade` class, gated behind reduced-motion.
- **New**: `frontend/src/pages/components/HeroPreviewCard.tsx` — the case-confirmation mockup. Reuses existing `<StatusBadge>` and `<RiskLevelPill>` from the design system.
- **New**: `frontend/src/pages/components/StatCounter.tsx` — IntersectionObserver-driven number counter. Pure React, no animation library, reduced-motion-aware.
- **New**: `frontend/src/pages/components/PainCards.tsx` — the three editorial pain-card row.
- **New**: `frontend/src/pages/components/SelfAssessment.tsx` — the 3-question decision-tree section. Owns the local form state via `useState`.
- **New**: `frontend/src/pages/components/PostSubmitNarrative.tsx` — the 4-step "what happens after" section + receipt card.
- **New**: `frontend/src/pages/components/DpoCallout.tsx` — the mid-page DPO-routing section.
- **New**: `frontend/src/pages/components/LandingFaq.tsx` — the 6-question `<details>`-based FAQ accordion.
- **New**: `frontend/src/pages/components/__tests__/*.test.tsx` — one test file per new component (~6 files, ~30 tests).
- **New**: `frontend/src/pages/__tests__/HomePage.enhanced.test.tsx` — integration test asserting all 7 new sections are present in the rendered DOM in the documented order, all anchor links resolve to in-page section ids, and the View Transitions API call is wired on the primary CTA click handler (mocked).

### Tests

- All existing tests (270 baseline) must continue to pass — the new landing sections are additive.
- New test count: ~50 tests across the new components + integration test.
- Manual accessibility audit checklist at `docs/checklists/landing-page-a11y.md` is RE-RUN end-to-end on the enhanced landing; any failed check blocks the merge.

### Dependencies

None. No npm install. IntersectionObserver is native browser API. View Transitions API is native. `<details>`/`<summary>` accordion is native HTML.

### Backwards compatibility

Pure additive change to the landing page. Existing `/` → `/report` flow works the same way; the primary CTA target and aria-label do not change. Users with `prefers-reduced-motion` see the page rendered with all final values (no counter animation, no stagger-fade, no view transition). Users on Firefox see the same content without the View Transitions cross-fade.

### Risk

- **UODO statistic provenance.** The 14 842 figure comes from the UODO 2024 Annual Report. If UODO publishes a 2025 report by demo time (2026-06-24), the implementation should swap to the newer figure. The Polish caption phrasing (`w 2024 r.`) makes the figure date-explicit so an out-of-date stat is at least labeled honestly.
- **Self-assessment correctness.** The 3-question decision tree is a SIMPLIFICATION of GDPR Art. 33's actual decision logic. The outcome copy must explicitly state "to nie zastąpi opinii Inspektora Ochrony Danych" so a user does not treat the result as authoritative. Test asserts this disclaimer renders.
- **`HeroPreviewCard` is a mock, not real data.** A user could read it as a real case status. The "PRZYKŁAD" watermark must be visible AND screen-reader-announced. Test asserts the watermark is present and has `aria-label="Przykład — to nie jest prawdziwe zgłoszenie"`.
- **View Transitions API browser compatibility.** Firefox does not yet support the API. Fallback path is a simple `navigate(...)` without the transition. No degraded experience beyond losing the cross-fade.
- **Counter animation autoplay perception.** Even at 1.5 s and opacity-gated, an animated number on first paint can read as flippant. The animation triggers on IntersectionObserver entry, NOT on page load — the stat is below the fold and only animates when the user scrolls to it. If reduced-motion is requested, the final value renders immediately.
- **Section count growth (4 → 10).** Page length on mobile increases significantly. Smooth in-page anchor scrolling (`scroll-behavior: smooth`, already gated behind reduced-motion via the existing global rule) makes navigation from pain cards usable. No sticky table-of-contents — the page is not long enough.
