# Proposal: port-lovable-frontend-ui

## Why

The user generated a Lovable-built UI at `lovable-frontend/` (TanStack Start + Tailwind v4 + shadcn/ui, OKLCH tokens hue 233 teal-indigo, polished Polish copy, hero with breathing orb, full SiteHeader/SiteFooter, civic-trust register). Visually it is significantly stronger than the current `frontend/` landing — heavier hero typography, animated orb, sharper section rhythm, denser product narrative ("UODOprep" brand wordmark + shield logo + RODO badge), and more confident copy ("Bezpłatne narzędzie dla małych organizacji — fundacji, przychodni, szkół i firm").

However, the lovable bundle is visual-only: `/report` is a 38-line stub, `/admin/login` is static markup, there is no auth, no API client, no form state, no tests. The current `frontend/` has the opposite shape — working incident-form A–J, real JWT auth + silent refresh, working admin dashboard/detail, BDD test suite — but a flatter visual register.

The objective is to bring lovable's visual language, brand wordmark, copy, and section structure INTO the existing `frontend/` without losing any working code or test coverage. The current React 18 + react-router-dom + Tailwind v3 stack stays. The form, auth, and admin features keep their wiring; their shells get re-skinned.

## What Changes

- **Brand wordmark adopts "UODOprep" + shield logo.** The current "Naruszeń RODO" wordmark is replaced. `AppHeader` and `AppFooter` are rewritten to match lovable's `site-chrome.tsx`: shield-with-checkmark SVG glyph on `primary` background, "UODOprep" text + "— zgłoszenia naruszeń" subtitle on `sm:` breakpoint, nav items `Strona główna` · `Jak to działa` (anchor) · `FAQ` (anchor) · `Panel IOD` (link to `/admin/login`) · `Zgłoś naruszenie` (filled primary button → `/report`). The sticky-header `backdrop-saturate` and `border-b` styling are ported verbatim.
- **Design tokens are re-anchored to lovable's OKLCH palette.** `frontend/src/shared/design-tokens.css` keeps its current variable NAMES (so all working components keep their utility classes) but its VALUES are replaced with lovable's hue-233 teal-indigo + hue-50 coral. Where lovable defines extra named tokens that the current tokens lack (`--surface-tinted`, `--surface-sunken`, `--border-strong`, `--shadow-civic-sm/md/lg`, `--primary-50/100/200/500/700/800/900`), those are added to `design-tokens.css` and registered in `tailwind.config.js` `theme.extend.colors` / `theme.extend.boxShadow` so they are usable as Tailwind utilities (`bg-surface-tinted`, `shadow-civic-md`, `text-primary-700`, `border-border-strong`).
- **Landing page (`/`) is rewritten section-by-section to mirror lovable's `routes/index.tsx`.** The current 7-section landing (hero · stat · pain cards · self-assessment · post-submit · DPO callout · FAQ) is replaced with lovable's 7-section landing (hero with breathing orb + 3-stat dl · trust strip · self-assessment · after-submit · how-it-works · DPO callout · FAQ). Copy is taken verbatim from `lovable-frontend/src/routes/index.tsx` and consolidated into `frontend/src/pages/landing-copy.ts`. The decorative breathing orb (radial gradient + `@keyframes breathe` + `.orb-breathe` class, gated by `prefers-reduced-motion`) is added to `frontend/src/index.css`. The `--shadow-civic-md` / `--shadow-civic-lg` shadow tokens replace the current ad-hoc landing shadows on hero CTA and trust cards.
- **`/report` shell is re-skinned to lovable's report-page chrome.** The existing `<IncidentFormPage>` form body, sections A–J, schemas, hooks, and `confirmationView` STAY. The OUTER shell — page header, "← Powrót" link, intro paragraph, 72-hour `<ClockIcon>` callout card with `border-l-4 border-primary bg-primary-50` — gets replaced with lovable's `routes/report.tsx` structure. The form mounts BELOW the intro callout, not above. Submit button uses `bg-primary` + `shadow-civic-md` per the new token system.
- **`/admin/login` shell is re-skinned to lovable's admin-login card.** The existing `<LoginPage>` form (real auth, real validation, real submit handler, error state, JWT flow) STAYS. Its OUTER shell — the centered card with shield + "Panel IOD" headline + "Wyłącznie dla Inspektorów Ochrony Danych" subtitle — is rebuilt to match lovable. Input fields adopt the lovable styling (`border-border bg-surface px-3 py-2.5`). Form submit button styling switches to `bg-primary` + `shadow-civic-md`.
- **`/admin` (dashboard) and `/admin/incidents/:public_id` get the new chrome.** `AppHeader` and `AppFooter` (already shared) automatically pick up the new wordmark and styling. Inside the admin pages, no functional changes; only the surfaces that already reference the renamed tokens benefit. **NO** restructuring of the table, the filters, the detail-page layout, or the `<StatusBadge>` / `<RiskLevelPill>` design — those keep their current shape and will be re-skinned in a separate follow-up change if needed.
- **Page-level navigation chrome is unified.** `SkipToMain` (already in place) keeps its current behavior. The current `AppHeader` / `AppFooter` components are renamed internally to expose the new "UODOprep" identity; their public component names stay the same so no imports change across `features/*`. Routes `/`, `/report`, `/admin/login`, `/admin`, `/admin/incidents/:id` all mount these same shells (currently only `/` does).
- **Polish-copy source-of-truth is consolidated.** Existing copy in `frontend/src/pages/landing-copy.ts` is replaced with the lovable copy. New copy strings for the report page intro callout, the admin-login card headers, and the SiteHeader/SiteFooter labels move into the same module so they are easy to audit.
- **Typography scale is bumped.** Current `h1` rule in `frontend/src/index.css` already uses `clamp()`. Values are tightened to match lovable: `h1` `font-weight: 900`, `letter-spacing: -0.04em`; `h2` `font-weight: 800`, `letter-spacing: -0.025em`; `h3` `font-weight: 700`, `letter-spacing: -0.015em`. Polish diacritics (ą, ę, ł, ś, ź, ż, ó, ć, ń) MUST render correctly at every weight — Inter Variable already ships CE-Latin coverage.
- **`lovable-frontend/` directory is kept during the port and removed in the final task.** During implementation, lovable is the visual source-of-truth (open both folders side-by-side; copy values, copy markup patterns, copy Polish strings). The final task in the change deletes `lovable-frontend/` and its lockfile (`bun.lock`) so the repo ships with one frontend.

NOT in scope:
- Migrating the existing frontend to React 19, Tailwind v4, TanStack Router, or TanStack Start. The stack stays React 18 + Vite + react-router-dom + Tailwind v3.
- Adopting shadcn/ui or Radix UI primitives. The current `shared/ui/` kit (Button, Field, FieldError, Fieldset, Spinner, Toaster, StatusBadge, RiskLevelPill) continues to be the source of truth. Lovable's `components/ui/*.tsx` are not ported; their visual ideas are absorbed into the existing components on a case-by-case basis where the current component clearly looks worse than lovable's.
- Adding any new npm dependency. The breathing-orb animation is 12 lines of CSS keyframes; the View Transitions API is native; `<details>` accordion is native.
- Redesigning the incident form A–J layout or the admin dashboard table. Those are functional surfaces; this change is a visual port of the shell + landing.
- Manual dark-mode toggle UI. Lovable ships `@media (prefers-color-scheme: dark)` tokens already — those are ported to `design-tokens.css` and used automatically by the browser. No toggle button is added.
- Internationalisation. The app remains Polish-only.
- A new `/changelog` route. The lovable header has no Nowość badge so the badge added in `chore-landing-enhanced` is removed in this change.

## Capabilities

### New Capabilities

None. This change re-skins existing surfaces; it does not introduce new user-facing capabilities.

### Modified Capabilities

- `frontend-design-system` — the design-token palette switches from the current OKLCH values to lovable's hue-233 teal-indigo + hue-50 coral; new tokens (`surface-tinted`, `surface-sunken`, `border-strong`, `shadow-civic-sm/md/lg`, `primary-50…900`) are added; the `AppHeader` / `AppFooter` wordmark + structure change from "Naruszeń RODO" to "UODOprep" + shield glyph + multi-link nav; the landing-page section list and copy change wholesale; the breathing-orb decorative animation is added (reduced-motion-gated); the `Nowość` badge is removed; the heading-weight scale (h1=900, h2=800, h3=700) replaces the current weights.
- `frontend-public-form` — the `/report` page shell (page header, intro paragraph, 72h callout) is re-skinned to lovable's chrome. The form body, validation, schemas, `useIncidentForm` hook, API client, and confirmation view are NOT changed.
- `frontend-admin-panel` — the `/admin/login` page shell (card surface, headline, subtitle, input styling, submit-button styling) is re-skinned to lovable's chrome. Auth flow, JWT handling, silent refresh, `AdminProtectedLayout`, dashboard table, and detail page are NOT changed.

## Impact

### Code

- **Modified**: `frontend/src/shared/design-tokens.css` — token VALUES replaced (hue 233 / hue 50). New tokens added: `--surface-tinted`, `--surface-sunken`, `--border-strong`, `--shadow-civic-sm`, `--shadow-civic-md`, `--shadow-civic-lg`, `--color-primary-50` through `--color-primary-900`. Dark-mode block ported from lovable.
- **Modified**: `frontend/tailwind.config.js` — `theme.extend.colors` adds the new surface/border/primary-scale tokens; `theme.extend.boxShadow` adds `civic-sm`, `civic-md`, `civic-lg`.
- **Modified**: `frontend/src/index.css` — heading-weight scale tightened; `@keyframes breathe` + `.orb-breathe` class added; reduced-motion guard updated to also collapse the orb animation.
- **Modified**: `frontend/src/shared/ui/AppHeader.tsx` — rewritten to match lovable's `SiteHeader`. Shield-with-checkmark inline SVG glyph; "UODOprep" wordmark; nav items (Strona główna / Jak to działa / FAQ / Panel IOD / Zgłoś naruszenie); sticky + backdrop-saturate styling. Removes the `nowoscBadge` slot prop (and the contrast helper that backed it).
- **Modified**: `frontend/src/shared/ui/AppFooter.tsx` — rewritten to match lovable's `SiteFooter`. Three-column layout (brand blurb · Podstawa prawna · Bezpieczeństwo); bottom bar with copyright + "WCAG 2.2 AA · Polska wersja językowa".
- **Modified**: `frontend/src/pages/HomePage.tsx` — full rewrite. New section order: Hero (with breathing orb + 3-stat `<dl>`) → TrustStrip → SelfAssessment → AfterSubmit → HowItWorks → DpoCallout → Faq. Drops the existing `HeroPreviewCard`, `StatCounter`, `PainCards`, `PostSubmitNarrative`, `LandingFaq` components in favor of new sections that match lovable.
- **Modified**: `frontend/src/pages/landing-copy.ts` — replaced wholesale with lovable's Polish copy.
- **Modified**: `frontend/src/features/incident-form/IncidentFormPage.tsx` — outer shell (page header, intro paragraph, 72h callout) rewritten; the form body stays untouched.
- **Modified**: `frontend/src/features/admin-auth/components/LoginPage.tsx` (or equivalent) — outer card shell rewritten; auth wiring untouched.
- **New**: `frontend/src/pages/components/Hero.tsx` — hero with breathing orb, 3-stat `<dl>`, primary + secondary CTAs.
- **New**: `frontend/src/pages/components/TrustStrip.tsx` — short row of trust indicators (replaces the current trust cards).
- **New**: `frontend/src/pages/components/AfterSubmit.tsx` — "Co się stanie po wysłaniu?" section (replaces the current `PostSubmitNarrative`; same purpose, lovable styling).
- **New**: `frontend/src/pages/components/HowItWorks.tsx` — "Jak to działa" section with anchor target `#jak-to-dziala`.
- **New**: `frontend/src/pages/components/DpoCallout.tsx` — re-styled DPO routing section.
- **New**: `frontend/src/pages/components/Faq.tsx` — accessible `<details>`-based FAQ with anchor target `#faq`.
- **Modified**: `frontend/src/pages/components/SelfAssessment.tsx` — visual restyle; decision logic kept.
- **Deleted**: `frontend/src/pages/components/HeroPreviewCard.tsx`, `StatCounter.tsx`, `PainCards.tsx`, `PostSubmitNarrative.tsx`, `LandingFaq.tsx`, and their tests. (Functionality covered by the new sections.)
- **Deleted**: `frontend/src/shared/ui/withViewTransition.ts`, `frontend/src/shared/ui/useCountUp.ts` — only consumed by deleted components.
- **Deleted**: `lovable-frontend/` directory and `bun.lock` (final cleanup task).

### Tests

- All existing feature-level tests (incident-form, admin-auth, admin-dashboard, admin-incident-detail, shared/api) MUST continue to pass — no functional changes touch them.
- All existing landing-page component tests for deleted components are removed alongside the components.
- New tests:
  - `frontend/src/pages/__tests__/HomePage.lovable.test.tsx` — asserts the new section order, the presence of the breathing-orb element with `aria-hidden="true"`, and all five anchor links resolve to in-page section ids (`#samoocena`, `#jak-to-dziala`, `#faq`).
  - `frontend/src/shared/ui/__tests__/AppHeader.lovable.test.tsx` — asserts the "UODOprep" wordmark, the shield SVG glyph, the nav items, and the "Zgłoś naruszenie" CTA route to `/report`.
  - `frontend/src/shared/ui/__tests__/AppFooter.lovable.test.tsx` — asserts the three-column structure, the bottom-bar copyright, and the "WCAG 2.2 AA · Polska wersja językowa" tagline.
  - `frontend/src/pages/components/__tests__/Hero.test.tsx`, `TrustStrip.test.tsx`, `AfterSubmit.test.tsx`, `HowItWorks.test.tsx`, `DpoCallout.test.tsx`, `Faq.test.tsx` — one test file per new component.
  - `frontend/src/features/incident-form/__tests__/IncidentFormPage.shell.test.tsx` — asserts the new shell (intro + 72h callout) renders ABOVE the form, and that the form still submits and reaches the confirmation view.
  - `frontend/src/features/admin-auth/__tests__/LoginPage.shell.test.tsx` — asserts the new shell renders and that the form still submits, receives a JWT, and redirects to `/admin`.

### Dependencies

None added. None removed. The existing `package.json` is unchanged.

### Backwards compatibility

- **Routes unchanged.** `/`, `/report`, `/admin/login`, `/admin`, `/admin/incidents/:id` are the same URLs with the same behavior. Right-click "Open in new tab" works on every CTA.
- **API contract unchanged.** No backend change. The frontend continues to call the existing FastAPI endpoints with the same payloads.
- **Storage / session unchanged.** Existing access tokens, JWT refresh flow, and form draft autosave (if any) behave identically.
- **Reduced-motion users.** The breathing orb is gated behind `@media (not (prefers-reduced-motion: reduce))`. Users with reduced motion see a static orb (or no orb if implemented as pure animation).
- **Dark-mode users.** Lovable's dark-mode tokens are ported; users with `prefers-color-scheme: dark` get the dark register automatically. No manual toggle is added.

### Risk

- **Token-value drift.** Renaming token VALUES while keeping NAMES means every existing screen that depends on `--color-primary-600` etc. will change visually. The biggest unknown is the admin dashboard table contrast at the new teal-indigo primary; this is mitigated by running `npm run dev` and visually checking `/admin` and `/admin/incidents/:id` end-to-end after the token swap. If any contrast drops below WCAG 2.2 AA, the implementer rolls back that specific token value (per docs/research/2026-ui-accessibility.md, this is a tight constraint for the stressed-reporter persona).
- **`StatusBadge` / `RiskLevelPill` color regression.** These components currently use semantic tokens (success/warning/destructive/info). The lovable palette provides values for `success`, `warning`, `destructive` but the existing components may use additional tokens (e.g., `--color-status-pending`) that are not in lovable. The implementer audits both components against the new token set in task 6 and adds any missing token VALUES (keeping the names) so the badges keep their visual semantics.
- **Heading-weight bump on Polish diacritics.** `font-weight: 900` Inter Variable on stems like `ł` and `ż` can look heavy. The implementer runs a visual check on the rendered landing on a Retina screen at 100% zoom and confirms diacritics remain legible. If not, the values drop to 800/700/600 — still a meaningful bump from the current weights.
- **`Nowość` badge removal is a copy regression.** The previous change `chore-landing-enhanced` added the badge as a deliberate move. Lovable does not have it. Removal is INTENTIONAL — the new visual register relies on the wordmark + RODO badge in the hero ("Zgodne z RODO Art. 33 i 34") to convey freshness instead. If the academic panel asks for the Nowość badge back, it is a one-line revert in `AppHeader`.
- **`lovable-frontend/` deletion is irreversible.** The folder is removed in the final task. Anything not ported by then is lost. Mitigation: the design.md page-by-page checklist + the implementation order in tasks.md make every visual element explicit. The deletion task is the LAST task in tasks.md and only runs after every page-by-page visual check passes.
- **Image/asset gap.** Lovable defines no external image assets (the hero uses CSS gradient and inline SVG only). No assets need to be migrated. If lovable later adds raster assets, they are NOT pulled in by this change.
- **Bundle size.** Removing `useCountUp.ts` + `withViewTransition.ts` + several components shrinks the bundle marginally. Adding the new sections is roughly equivalent in line count. Net bundle change expected to be ±2 KB gzipped. Not a constraint at this project size.

### Project context

- Research bundle: this change directly implements the visual direction outlined in `docs/research/2026-ui-trends.md` (OKLCH, Inter, Tailwind tokens), `docs/research/2026-ui-competitive.md` (GOV.UK / civic-trust register), and `docs/research/2026-ui-accessibility.md` (WCAG 2.2 AA, focus indicators, Polish diacritics). The lovable bundle is treated as a concrete visualisation of those research findings.
- Predecessor changes: `chore-frontend-design-system` (tokens + AppHeader/Footer skeleton), `chore-landing-enhanced` (Mercury-style landing redesign), `chore-landing-visual-richness` (visual upgrades). This change supersedes the visual decisions of all three on the landing page; the predecessors' tokens and component skeletons remain the structural foundation that lovable values plug into.
- Deadline: 2026-06-24. This change is a single sprint of visual work; it does not block any backend slice and can ship in parallel with attachments / export feature work.
