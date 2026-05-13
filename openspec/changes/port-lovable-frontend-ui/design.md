# Design: port-lovable-frontend-ui

## Context

### Current state

Three frontend changes have already shipped:

1. **`chore-frontend-design-system`** — OKLCH tokens in `frontend/src/shared/design-tokens.css`, registered in `tailwind.config.js`, plus skeleton `AppHeader`/`AppFooter`/`SkipToMain`/`Button`/`Field` primitives. Stack: React 18.3, Vite 5, react-router-dom 6, Tailwind v3.4, TypeScript 5.6, vitest.
2. **`chore-landing-enhanced`** — landing rewrite with 7 sections (hero · stat · pain cards · self-assessment · trust cards · post-submit · how-it-works · DPO callout · FAQ), `HeroPreviewCard`, `StatCounter` (IntersectionObserver), `PainCards`, `SelfAssessment` (3-question decision tree), `PostSubmitNarrative`, `LandingFaq`, plus `withViewTransition.ts` and `useCountUp.ts` helpers in `shared/ui/`.
3. **`chore-landing-visual-richness`** — visual upgrades (orb, motion, typography). Some elements ship; some are in the queue.

Working feature surfaces (functional, wired to backend, BDD-tested):
- `frontend/src/features/incident-form/` — full A–J form with Zod schemas, `useIncidentForm`, `useSubmitIncident`, `ConfirmationView`, 50+ fields.
- `frontend/src/features/admin-auth/` — `LoginPage`, `AuthProvider`, `SilentRefreshProbe`, `AdminProtectedLayout`. Real JWT issue + refresh.
- `frontend/src/features/admin-dashboard/` — list with filters, `useIncidents` hook, table.
- `frontend/src/features/admin-incident-detail/` — detail page with status change, classification, attachments.
- `frontend/src/shared/api/` — typed `apiFetch`, `authBridge`, error parsing.

The lovable bundle at `lovable-frontend/` (685 lines of source across 7 user-authored files plus the 50 unused shadcn `components/ui/*` files) provides:

- A 206-line `styles.css` with Tailwind v4 `@theme inline {}` syntax, OKLCH hue 233 teal-indigo palette, hue 50 coral accent, civic shadow tokens, `@keyframes breathe` orb animation, `@supports (animation-timeline: view())` viewport fade, `@view-transition` cross-fade, and a custom GOV.UK-style focus ring (3px yellow outline on near-black box-shadow).
- A 68-line `site-chrome.tsx` with `SiteHeader` (sticky, backdrop-saturate, shield SVG glyph, "UODOprep" wordmark, 5-item nav) and `SiteFooter` (3-column footer with brand · Podstawa prawna · Bezpieczeństwo, bottom-bar copyright).
- A 370-line `routes/index.tsx` landing page with: `Hero` (breathing orb + 3-stat `<dl>`), `TrustStrip`, `SelfAssessment`, `AfterSubmit`, `HowItWorks`, `DpoCallout`, `Faq`.
- A 38-line `routes/report.tsx` shell (intro paragraph + 72h callout) with NO form body.
- A 56-line `routes/admin/login.tsx` (centered card, shield glyph, "Panel IOD" headline, email + password inputs, no submit logic).

The lovable stack (React 19 + TanStack Start + TanStack Router + Tailwind v4 + shadcn/ui) is INCOMPATIBLE with the current `frontend/` stack. Porting wholesale means rewriting auth, form, dashboard, detail, and BDD test suite. That is the rejected option from the AskUserQuestion step.

### Constraints

- **Stack stability.** React 18, Vite 5, react-router-dom 6, Tailwind v3.4, vitest stay. No major-version bumps in this change.
- **No new dependencies.** Lovable's shadcn/ui Radix imports (`@radix-ui/react-*`) are NOT added. The breathing orb is CSS-only.
- **GDPR / no-CDN font.** Inter Variable is self-hosted at `frontend/public/fonts/Inter-Variable.woff2`. The lovable `@fontsource-variable/inter` import is NOT adopted (it pulls fonts from npm-installed paths, which is fine, but the current self-hosted setup already satisfies the LG München I 2022 ruling — no change needed).
- **WCAG 2.2 AA floor.** Every visual change passes the `docs/checklists/landing-page-a11y.md` checklist on the affected surface. Heading-weight bumps must not break Polish diacritics readability.
- **All working code keeps working.** Auth flow, form submit, dashboard list, detail page, BDD scenarios all pass after the change.
- **OpenSpec workflow.** Per `CLAUDE.md`, this change references the research bundle (`docs/research/2026-ui-trends.md`, `2026-ui-competitive.md`, `2026-ui-accessibility.md`) and ships with executable BDD specs.

### Stakeholders

- **Mateusz Pietrusiński** (167028) — primary implementer, driving the visual port.
- **Arleta Jędrzejczak** (166998) — co-author, content review.
- **Academic panel (AHE Łódź)** — diploma defence audience, judges the visual register and the GDPR / civic-trust feel. Deadline 2026-06-24.

## Goals / Non-Goals

**Goals:**

- Landing page at `/` looks visually indistinguishable from `lovable-frontend/src/routes/index.tsx` when both are rendered in a Chromium-based browser at 1440×900 with default font sizing — same hero with breathing orb + RODO badge + 3-stat `<dl>`, same trust strip, same self-assessment decision tree, same after-submit narrative, same how-it-works steps, same DPO callout, same FAQ accordion.
- Application chrome (`AppHeader`, `AppFooter`) renders the "UODOprep" identity with shield glyph + 5-item nav on EVERY route, replacing the current "Naruszeń RODO" wordmark.
- `/report` page intro (the part above the form) mirrors lovable's report-page chrome: page header, "← Powrót" link, intro paragraph, primary-tinted 72h callout card.
- `/admin/login` card surface mirrors lovable's admin-login: centered, shield glyph + headline, lovable input styling, lovable submit-button styling. Login flow continues to work end-to-end.
- Design tokens in `frontend/src/shared/design-tokens.css` and `frontend/tailwind.config.js` adopt lovable's OKLCH palette. New token names (`surface-tinted`, `surface-sunken`, `border-strong`, `shadow-civic-*`, `primary-50…900`) become available as Tailwind utilities.
- `lovable-frontend/` directory is deleted at the end of the change.

**Non-Goals:**

- Migrating to React 19, TanStack Start, TanStack Router, or Tailwind v4.
- Adopting shadcn/ui or Radix UI primitives.
- Adding any npm dependency.
- Redesigning the incident form A–J body, the admin dashboard table, or the admin incident detail page.
- Adopting Server-Side Rendering. The app stays a SPA.
- A `/changelog` route or a Nowość badge.
- A manual dark-mode toggle.
- Adopting Cloudflare Workers / Wrangler deployment (lovable ships `wrangler.jsonc`; the current `frontend/` deploys as static Vite output, unchanged).

## Decisions

### D1 — Visual port, not stack migration

**Decision:** Keep React 18 + react-router-dom + Tailwind v3 + the existing `shared/ui/*` component kit. Reproduce lovable's visual register inside the current stack by re-anchoring the design tokens, rewriting `AppHeader` / `AppFooter`, and rewriting the landing-page section components.

**Alternatives considered:**

- *Replace `frontend/` entirely with `lovable-frontend/` and wire backend.* Requires: rebuilding incident form A–J in TanStack form patterns, rebuilding auth + JWT refresh, rebuilding dashboards, rebuilding BDD suite. Estimated 3–4 weeks of work with high risk of breaking existing functionality. Rejected by the user in the AskUserQuestion step.
- *Hybrid — adopt shadcn/ui + Tailwind v4, keep R18/router.* Adds 30+ Radix dependencies, requires Tailwind v3→v4 migration (config syntax change), and forces re-skinning every primitive (`Button`, `Field`, `Fieldset`, `Spinner`, `Toaster`, `StatusBadge`, `RiskLevelPill`). Bigger blast radius than D1 with marginal visual-fidelity gain. Rejected.

**Rationale:** Lovable's visual strength is in its tokens, typography, copy, breathing orb, hero structure, and section rhythm — NOT in shadcn primitives (most of which lovable does not even use on the landing page). The current `shared/ui/*` kit already covers the primitives the project needs. Re-anchoring tokens + rewriting page-level components is the smallest delta that delivers the visual outcome.

### D2 — Re-anchor token VALUES, keep token NAMES

**Decision:** `frontend/src/shared/design-tokens.css` keeps its current variable names (`--color-primary-600`, `--color-text-primary`, `--color-bg-page`, `--color-border-default`, etc.) but its VALUES are replaced with lovable's OKLCH palette mapped via the following table:

| Current token (kept)        | New OKLCH value (from lovable)             | Lovable token (source)        |
|------------------------------|---------------------------------------------|-------------------------------|
| `--color-bg-page`           | `oklch(1 0 0)`                              | `--background`                |
| `--color-bg-surface`        | `oklch(1 0 0)`                              | `--surface`                   |
| `--color-text-primary`      | `oklch(0.12 0.022 233)`                     | `--foreground`                |
| `--color-text-muted`        | `oklch(0.34 0.030 233)`                     | `--muted-foreground`          |
| `--color-primary-600`       | `oklch(0.345 0.140 233)`                    | `--primary` / `--primary-700` |
| `--color-primary-700`       | `oklch(0.230 0.090 233)`                    | `--primary-800`               |
| `--color-border-default`    | `oklch(0.860 0.018 233)`                    | `--border`                    |
| `--color-success-600`       | `oklch(0.45 0.14 155)`                      | `--success`                   |
| `--color-warning-600`       | `oklch(0.62 0.16 75)`                       | `--warning`                   |
| `--color-error-600`         | `oklch(0.46 0.21 27)`                       | `--destructive`               |
| `--color-on-brand`          | `oklch(0.99 0.003 233)`                     | `--primary-foreground`        |

NEW tokens added (with their own names, not aliases):

| New token name              | OKLCH value                                 | Tailwind utility               |
|------------------------------|---------------------------------------------|--------------------------------|
| `--color-surface-tinted`    | `oklch(0.962 0.018 233)`                    | `bg-surface-tinted`            |
| `--color-surface-sunken`    | `oklch(0.945 0.014 233)`                    | `bg-surface-sunken`            |
| `--color-border-strong`     | `oklch(0.700 0.030 233)`                    | `border-border-strong`         |
| `--color-primary-50`        | `oklch(0.962 0.022 233)`                    | `bg-primary-50` / `text-primary-50` |
| `--color-primary-100`       | `oklch(0.920 0.044 233)`                    | `…-primary-100`                |
| `--color-primary-200`       | `oklch(0.850 0.072 233)`                    | `…-primary-200`                |
| `--color-primary-500`       | `oklch(0.470 0.160 233)`                    | `…-primary-500`                |
| `--color-primary-800`       | `oklch(0.230 0.090 233)`                    | `…-primary-800`                |
| `--color-primary-900`       | `oklch(0.155 0.065 233)`                    | `…-primary-900`                |
| `--color-accent-coral`      | `oklch(0.605 0.180 50)`                     | `bg-accent-coral`              |
| `--shadow-civic-sm`         | `0 1px 2px 0 oklch(0.30 0.08 233 / 0.06)`   | `shadow-civic-sm`              |
| `--shadow-civic-md`         | (see lovable styles.css)                    | `shadow-civic-md`              |
| `--shadow-civic-lg`         | (see lovable styles.css)                    | `shadow-civic-lg`              |

**Rationale:** Keeping current names means every existing screen continues to compile. Only VALUES drift visually. Adding new names (without renaming existing ones) lets the new lovable-derived components use richer surfaces (`bg-surface-tinted`, `bg-primary-50`) without forcing every other surface to refactor. Tailwind v3's `theme.extend.colors` happily holds both naming systems.

**Trade-off:** Two slightly different naming systems (`--color-primary-600` vs `--color-primary-700`/`--color-primary-800`) live in the same file. A future cleanup change can rename to a single system. For now, both work and both produce the right Tailwind utilities.

### D3 — Rewrite chrome + landing page in place

**Decision:** `AppHeader`, `AppFooter`, `HomePage`, and the page-level shells for `/report` and `/admin/login` are REWRITTEN. The component file paths stay the same so all imports (`@/shared/ui/AppHeader`, `@/shared/ui/AppFooter`, `@/pages/HomePage`, `@/features/incident-form/IncidentFormPage`, `@/features/admin-auth/<LoginPage path>`) keep working.

**Alternatives considered:**

- *Add `AppHeaderV2` / `AppFooterV2` alongside the current ones.* Pollutes the namespace; every consumer needs to swap imports; testing churn doubles. Rejected.
- *Branch on a feature flag (env var) and ship both.* Useless complexity for a diploma project with one deployment target.

**Rationale:** This is a visual port. The OLD chrome and OLD landing are being replaced — there is no reason to preserve them.

### D4 — Section-level granularity in the landing page

**Decision:** `HomePage.tsx` is a 30-line shell that mounts seven section components (`Hero`, `TrustStrip`, `SelfAssessment`, `AfterSubmit`, `HowItWorks`, `DpoCallout`, `Faq`) plus `SkipToMain` + `AppHeader` + `AppFooter`. Each section lives in `frontend/src/pages/components/<Name>.tsx` and has its own test file in `frontend/src/pages/components/__tests__/<Name>.test.tsx`.

**Rationale:** Mirrors lovable's `routes/index.tsx` structure (which is itself a shell calling section functions). Makes per-section visual diffing against lovable trivial. Each section component has a single responsibility and ≤120 lines, which keeps the file navigable.

### D5 — `SelfAssessment` decision logic survives; visuals replaced

**Decision:** `SelfAssessment.tsx` keeps its existing `useState`-based 3-question decision tree (already proven correct in the previous change with the disclaimer "to nie zastąpi opinii Inspektora Ochrony Danych"). Only the markup + Tailwind classes are rewritten to match lovable's visual register.

**Rationale:** Logic is fine. Visuals are the problem. Don't rewrite working state machines.

### D6 — Existing `IncidentFormPage` form body stays untouched

**Decision:** Inside `IncidentFormPage.tsx`, only the OUTER markup (page header, intro paragraph, 72h callout, "← Powrót" link) is rewritten. The `<form>` element, every fieldset, every input, every submit handler, the `useIncidentForm` hook, `useSubmitIncident`, schemas, and `ConfirmationView` are PRESERVED.

**Rationale:** The form has 50+ fields, conditional validation, Zod schemas, and a full BDD test suite. The lovable bundle does not even attempt a form — its `report.tsx` is a 38-line stub. Re-skinning the form fields one by one is a separate, larger change.

**Trade-off:** The form fields will visually clash slightly with the new chrome until a follow-up change re-skins them. This is acceptable — the user explicitly accepted "keep working features, port visuals" in the AskUserQuestion step.

### D7 — Existing `LoginPage` form stays untouched

**Decision:** Same as D6 but for `/admin/login`. The card shell is rewritten; the form, auth wiring, error handling, and submit logic are preserved.

### D8 — Token swap precedes chrome rewrite precedes section rewrites

**Decision:** Implementation order is fixed (see tasks.md):

1. Tokens — `design-tokens.css` + `tailwind.config.js` swap. This shifts every screen visually but breaks nothing functionally. Visual regression smoke test on `/`, `/report`, `/admin/login`, `/admin`, `/admin/incidents/:id`.
2. Chrome — `AppHeader` + `AppFooter` rewrite. Every route now shows the new identity.
3. CSS extras — `index.css` adds breathing-orb keyframes, view-fade keyframes, heading-weight bumps, `<details>.faq` styling, the GOV.UK focus ring.
4. Landing sections — one by one: `Hero`, `TrustStrip`, `SelfAssessment` (restyle), `AfterSubmit`, `HowItWorks`, `DpoCallout`, `Faq`. Old components deleted as their replacements ship.
5. Page shells — `/report` shell + `/admin/login` shell.
6. Test additions + BDD specs.
7. Delete `lovable-frontend/`.

**Rationale:** The token swap is the foundation; nothing above it makes sense without it. Chrome second so every page picks up the new identity quickly. Sections last because they are the most visible and most likely to need iteration. Lovable directory deletion ABSOLUTE LAST so the visual source-of-truth survives every section's implementation.

### D9 — Heading-weight bump matches lovable's `clamp()` scale

**Decision:** `frontend/src/index.css` heading rules update to:

```css
h1 { font-size: clamp(2.625rem, 4.4vw + 1rem, 4rem); line-height: 1.04; letter-spacing: -0.04em; font-weight: 900; }
h2 { font-size: clamp(1.875rem, 2.4vw + 1rem, 2.625rem); line-height: 1.1; letter-spacing: -0.025em; font-weight: 800; }
h3 { font-size: clamp(1.25rem, 0.8vw + 1rem, 1.5rem); line-height: 1.25; letter-spacing: -0.015em; font-weight: 700; }
```

These are taken verbatim from lovable's `styles.css`. Existing landing-page H1/H2/H3 already use Tailwind classes that may override; the global rule applies wherever no explicit Tailwind utility wins.

**Rationale:** Type ramp is part of the visual identity; mis-matching it breaks the lovable register.

### D10 — Breathing orb is CSS-only, reduced-motion-gated

**Decision:** The decorative orb behind the hero is a `<div aria-hidden>` with `background: radial-gradient(closest-side, oklch(0.880 0.058 233 / 0.55), transparent 70%)` and a CSS `animation` driven by `@keyframes breathe`. Both the keyframes and the class live in `frontend/src/index.css`. The class is hard-gated:

```css
@media (prefers-reduced-motion: reduce) {
  .orb-breathe { animation: none !important; }
}
```

**Rationale:** Lovable's exact pattern. Zero JS. Zero new deps. WCAG 2.2 AA compliant.

### D11 — Drop `withViewTransition.ts` and `useCountUp.ts`

**Decision:** The View Transitions API helper from `chore-landing-enhanced` and the count-up hook are removed. Their only consumers (the deleted landing components) go with them. Lovable's landing does NOT animate the stat numbers; the 3-stat `<dl>` in the hero ships with final values rendered on first paint.

**Alternatives considered:**

- *Keep `withViewTransition` and apply it to the new `Hero` primary CTA.* Lovable's hero uses a plain `<Link>`; replicating its visual fidelity does not require the cross-fade. Drop for simplicity.

**Rationale:** Less code, fewer behaviours, faster cold-start. The cross-fade was a nice-to-have, not a stakeholder requirement.

### D12 — Polish copy moves wholesale into `landing-copy.ts`

**Decision:** Every Polish string visible on the landing page is exported from `frontend/src/pages/landing-copy.ts`. Strings are organised by section: `HERO_*`, `TRUST_*`, `SELF_ASSESSMENT_*`, `AFTER_SUBMIT_*`, `HOW_IT_WORKS_*`, `DPO_*`, `FAQ_*`. Same convention as the current file, extended.

**Rationale:** Single source of truth for copy review. Easy diff against lovable's `routes/index.tsx`. Easy to swap if the academic panel asks for word-level edits.

### D13 — Tests cover structure, not pixel-perfect rendering

**Decision:** New tests assert:

- Section order in the rendered DOM (`Hero` precedes `TrustStrip` precedes `SelfAssessment` …).
- Anchor links resolve (`#samoocena` exists somewhere on the page; clicking the secondary CTA scrolls there).
- ARIA: the breathing-orb element has `aria-hidden="true"`; "← Powrót" link has a discernible accessible name; the admin-login form preserves its `autocomplete` attributes.
- Functional regressions: the incident form submits and reaches the confirmation view; the admin-login form posts to the auth endpoint and redirects.

Tests do NOT assert pixel positions, exact Tailwind class strings, or color values. Visual regression is handled by the manual a11y/visual checklist in `docs/checklists/`.

**Rationale:** Vitest + jsdom can't render OKLCH or compute layout. Pixel-level assertions in jsdom are brittle and slow. Manual checks on the dev server catch what tests can't.

## Risks / Trade-offs

- **[Risk] Admin dashboard contrast regresses on the new teal-indigo palette.** → **Mitigation:** Visual smoke test on `/admin` and `/admin/incidents/:id` is a TASK in tasks.md (not optional). If contrast drops below WCAG 2.2 AA, the implementer rolls back the specific token VALUE causing the problem and documents it in design.md "Open Questions" before merging.

- **[Risk] `StatusBadge` / `RiskLevelPill` use tokens that lovable does not define.** → **Mitigation:** Task 6 audits these components and adds any missing token VALUES (keeping the names). If a token is genuinely orphaned, the badge falls back to its current value and a follow-up change picks up the alignment.

- **[Risk] `font-weight: 900` looks heavy on Polish diacritics.** → **Mitigation:** Visual check on Retina + 100% zoom is a task. Acceptable fallback: drop to 800/700/600. The bump is still meaningful.

- **[Risk] Deleting `lovable-frontend/` loses a working visual reference.** → **Mitigation:** Deletion is the FINAL task. By the time it runs, every visual element has shipped + been visually verified. If the academic panel asks for "what did the lovable bundle look like?" after deletion, `git log` + `git show <commit>:lovable-frontend/src/routes/index.tsx` works.

- **[Trade-off] Old vs new token names coexist in `design-tokens.css`.** Slightly confusing for future readers but lets the change ship without renaming every screen's classes. Acceptable; a follow-up change can rename.

- **[Trade-off] Form body inside `/report` keeps current styling.** Field inputs, labels, error messages render in the old design until a follow-up re-skins them. The intro callout + page header are new; the form is old. Mixed register on one route, but the form's visual is acceptable and not visibly broken.

- **[Trade-off] No Server-Side Rendering.** Lovable ships TanStack Start with SSR. Current stack stays SPA. For a Polish-only B2B-style civic tool, SSR delivers minimal SEO benefit and adds Cloudflare runtime as a deployment dependency. Not worth it for this project size.

- **[Risk] Forced-colors mode (Windows High Contrast) interacts with the GOV.UK focus ring.** Lovable's focus uses `outline` + `box-shadow`. The `box-shadow` part is overridden in forced-colors mode (per spec) but `outline` survives. → **Mitigation:** Add a `@media (forced-colors: active)` rule that drops `box-shadow` and keeps `outline` at a high-contrast value, matching the current behaviour.

## Migration Plan

This is a frontend-only visual change. No data migration. No backend API change. No environment variable change. Deployment is a single Vite build.

### Pre-merge

1. Run `npm run typecheck` — clean.
2. Run `npm run lint` — clean.
3. Run `npm run test` — all existing tests pass + new tests pass.
4. Run `npm run build` — clean, bundle size within ±5% of baseline.
5. Manual visual smoke test on `npm run dev`:
   - `/` — every section matches the lovable reference; breathing orb animates (in motion-allowed); breathing orb static (in `prefers-reduced-motion`); dark mode renders the dark token set.
   - `/report` — chrome matches lovable; form still submits + confirms.
   - `/admin/login` — chrome matches lovable; login still works; submit reaches `/admin`.
   - `/admin` — chrome consistent; table contrast acceptable; existing filters work.
   - `/admin/incidents/:public_id` — chrome consistent; status change still works.
6. Run the a11y checklist at `docs/checklists/landing-page-a11y.md` end-to-end on `/`.

### Rollback

Revert the merge commit. The entire change ships in one PR; `git revert` restores the previous visual register completely. No database, no infrastructure, no cache to worry about.

## Open Questions

- **OQ-1: Use lovable's GOV.UK focus ring or keep the current `outline: 2px solid var(--color-primary-600)`?** Lovable's ring is more visible (yellow on near-black box-shadow). Current ring is subtler (primary-tinted outline). The lovable ring is more accessible. **Recommendation:** adopt lovable's ring; implementer's call at task 8.

- **OQ-2: Add `@view-transition { navigation: auto; }` from lovable's styles.css for native cross-fade across route changes?** It's one CSS line, zero JS. Improves perceived smoothness on Chromium. Falls back gracefully on Firefox. **Recommendation:** include; remove if it conflicts with anything visible during testing.

- **OQ-3: Adopt lovable's `font-feature-settings: "ss01", "cv11"` Inter feature flags?** Stylistic alternates for `a` and disambiguated `l/I/1`. Improves Polish diacritics legibility marginally. **Recommendation:** include; cost is one line.

- **OQ-4: Lovable's "Strona główna" / "Jak to działa" / "FAQ" header nav items — wire the anchor scrolling.** "Strona główna" goes to `/`; "Jak to działa" and "FAQ" are anchor links to `#jak-to-dziala` and `#faq` on `/`. On routes other than `/`, the anchor links must route to `/#jak-to-dziala` and `/#faq` so anchor scrolling works after navigation. **Resolution:** use `<Link to="/#jak-to-dziala">` etc., NOT raw `<a href="#…">`.

- **OQ-5: Should the existing `chore-landing-visual-richness` change be archived as superseded by this one?** Its visual decisions are entirely replaced. **Recommendation:** archive after this change merges, with a note linking here.
