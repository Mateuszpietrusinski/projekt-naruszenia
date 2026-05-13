# Proposal: chore-frontend-design-system

## Why

The current frontend ships with bone-stock Tailwind 3.4 defaults: `tailwind.config.js` has `extend: {}`, `index.css` declares a system-font stack, and `HomePage.tsx` literally renders "Aplikacja w fazie scaffoldingu. Funkcje (publiczny formularz, panel administratora, audit log, eksport) będą dodawane przez kolejne zmiany OpenSpec." That copy is obsolete — every listed feature ships — and the page provides no value proposition, no trust signals, no reason for a stressed reporter to engage. There is also no shared design language across the public form and the admin panel; both render with raw Tailwind utility classes and an ad-hoc blue, with no semantic tokens, no Polish-friendly typography, and no codified accessibility floor beyond PRD-024 (WCAG 2.1 AA on the form).

The diploma demo is 2026-06-24. A research bundle landed today (`docs/research/2026-ui-trends.md`, `2026-ui-competitive.md`, `2026-ui-accessibility.md`) capturing 2026-current constraints across color systems (OKLCH), Polish typography, WCAG 2.2, EU Accessibility Act enforcement (in force since 2025-06-28), competitive benchmarks (GOV.UK, CNIL, USDS, Cal.com, Linear, Stripe), and accessibility specifics for the two personas (stressed reporter + older DPO). This change converts that research into a concrete visual contract — OKLCH tokens, fluid typography scale, semantic spacing/radii/motion — and ships the first concrete consumer of those tokens: a rewritten landing page that fits the CNIL/USDS civic-trust register, exposes the value prop in one line, and pulls the reporter toward the existing `/report` form with a primary CTA at AAA contrast.

## What Changes

- **Design tokens.** A new `shared/design-tokens.css` ships OKLCH custom properties under `:root` for: a 12-step brand tonal ramp (primary hue h=233 teal-indigo), a 12-step neutral ramp tuned for Polish reading (h=250), four semantic single-value tokens (success/warning/danger/info), surface tokens (bg-page/bg-elevated/bg-sunken/border/border-strong), text tokens (text-primary AAA / text-secondary AAA / text-muted AA-large-only / text-on-brand). Tailwind 3.4 `tailwind.config.js` is rewritten with `theme.extend.colors`, `theme.extend.fontSize` (`clamp()`-based Perfect-Fourth scale, 8 sizes), `theme.extend.spacing` (4-px base, 8-px rhythm, semantic `tight`/`fluent`/`spacious`/`section` aliases), `theme.extend.borderRadius` (`sharp`/`control`/`card`/`modal`), and `theme.extend.transitionDuration` + `theme.extend.transitionTimingFunction` for the motion vocabulary.
- **Self-hosted Inter variable font.** Inter v4.0+ shipped as a single static `.woff2` under `frontend/public/fonts/`, loaded via `@font-face` in `index.css`. NO requests to `fonts.googleapis.com` / `fonts.gstatic.com` (GDPR LG München I ruling). Fallback stack `Inter, "Noto Sans", system-ui, -apple-system, sans-serif`. Polish diacritics ą ć ę ł ń ó ś ź ż verified at every size in the type scale.
- **`prefers-reduced-motion` global override.** A `@media (prefers-reduced-motion: reduce)` block in `index.css` collapses every transition + animation duration to `1ms` so the motion tokens above degrade automatically for users who request reduced motion.
- **`:focus-visible` global rule.** A global `:focus-visible` rule paints a 2-px solid outline in `primary-600` with `outline-offset: 3px`. Implements SC 2.4.13 AAA geometry by default; component-level overrides only where the offset clashes with a custom layout.
- **`HomePage.tsx` rewrite (landing page).** Replaces the "scaffolding" placeholder with the value-prop hero, primary CTA "Zgłoś naruszenie" → `/report`, a secondary "sprawdź, czy to faktycznie naruszenie?" link, three (mobile) / four (desktop) trust cards (Pełna anonimowość · Dane w UE · Termin 72 godzin · Bez zakładania konta), a "Jak działa zgłoszenie?" 3-step explainer, a secondary CTA band, and a footer with project credit + accessibility statement link + GDPR data-processing link + "wersja akademicka" disclaimer. Mobile-first, two-column at ≥1024px. Polish copy in final form per the ui-designer spec.
- **Header + footer components.** Two new shared components, `shared/ui/AppHeader.tsx` and `shared/ui/AppFooter.tsx`, used by `HomePage`. The existing public-form and admin-panel pages do NOT consume them in this change — they keep their current shells. (Future re-skin proposals can adopt them.)
- **Accessibility audit checklist.** A 14-item per-SC checklist is encoded as both: a `tasks.md` block of verification tasks, and (after merge) a `docs/checklists/landing-page-a11y.md` reference doc the next implementer can re-run when the landing is touched again.

NOT in scope:
- Re-skinning the public form (`/report`) — the heavy A-J form redesign is deferred to a sibling proposal (`chore-frontend-form-redesign`).
- Re-skinning the admin panel — admin-incident-detail / admin-dashboard / admin-auth keep their current visual language. They will adopt the new tokens incrementally in future changes.
- Compact-density toggle on the admin panel.
- Dark-mode toggle UI. Dark-mode infrastructure ships via `prefers-color-scheme` CSS, but a manual toggle is out of scope.
- `slice-email-notifications` UI.

## Capabilities

### New Capabilities

- `frontend-design-system`: Cross-cutting design vocabulary (color/typography/spacing/radii/motion tokens) AND the `/` landing page that is the first concrete consumer of those tokens. Establishes the WCAG 2.2 AA floor with AAA contrast on the landing-page primary CTA + error text, AAA focus-indicator geometry, and `prefers-reduced-motion` compliance for every future component.

### Modified Capabilities

None. The existing `frontend-public-form` and `frontend-admin-panel` specs are NOT modified by this change — they continue to render with their current visual language until separate proposals migrate them to the new tokens.

## Impact

### Code

- **New**: `frontend/src/shared/design-tokens.css` — `:root` block with all OKLCH custom properties.
- **New**: `frontend/src/shared/ui/AppHeader.tsx` — banner with wordmark + admin link.
- **New**: `frontend/src/shared/ui/AppFooter.tsx` — project credit + accessibility/GDPR links + academic disclaimer.
- **New**: `frontend/public/fonts/Inter-Variable.woff2` (and `Inter-Variable-Italic.woff2` if needed) — self-hosted Inter variable.
- **Modified**: `frontend/tailwind.config.js` — `theme.extend` with the token namespace.
- **Modified**: `frontend/src/index.css` — `@font-face` declaration, `:root` import, global `:focus-visible` rule, `prefers-reduced-motion` block.
- **Modified**: `frontend/src/pages/HomePage.tsx` — full rewrite per the visual contract from `docs/research/2026-ui-*.md`.
- **New**: `frontend/src/shared/ui/__tests__/AppHeader.test.tsx`, `AppFooter.test.tsx` — render + landmark assertions.
- **New**: `frontend/src/pages/__tests__/HomePage.test.tsx` — render + landmark + CTA + reduced-motion assertions, plus a snapshot of the rendered Polish copy.

### Tests

- Component tests (3 new files, ~15 tests).
- Existing `frontend-public-form` and `frontend-admin-panel` test suites must continue to pass — the design tokens are additive, not breaking; existing components keep their current Tailwind utility classes which now resolve through `:root` custom properties without source-level changes.

### Dependencies

None. No new npm packages. Inter variable font ships as a static asset, not via `npm install`.

### Backwards compatibility

The token-rewrite is additive at the Tailwind layer: existing utility classes (`bg-blue-700`, `text-slate-600`) continue to resolve because they are not removed from Tailwind's default theme — `theme.extend` adds new tokens without overriding the defaults. The landing-page rewrite is the only user-visible behaviour change in this proposal; the `/report` form and the `/admin*` routes render identically before and after.

### Risk

- **Polish text rendering at text-xs.** The smallest size in the scale (12 px / 13 px clamped) must render Polish ogoneks cleanly. The accessibility audit explicitly checks this; if Inter renders incorrectly on a Windows-Firefox baseline, the fallback is to raise the floor to 13 px / 14 px or to drop text-xs entirely.
- **DEC-1 primary hue (h=233 vs h=221).** The designer chose teal-indigo over the EU-flag blue used by `gov.pl`. The academic panel may prefer closer alignment with Polish public-sector style. If shifted to h=221, every contrast ratio must be re-verified — OKLCH guarantees no lightness drift but chroma may need a 0.005 downward adjustment.
- **DEC-2 no decorative imagery.** The landing page has zero illustrations. The academic panel may read this as "unfinished." Defence: civic-trust register (GOV.UK / CNIL / USDS).
- **`forced-colors` mode visibility on the primary CTA.** Background-only buttons disappear in Windows High Contrast; the CTA must carry an explicit `border: 1px solid ButtonText` per the audit checklist or the same `:focus-visible` outline as a static border.
- **`@font-face` cold-start FOIT.** A self-hosted variable font with no `font-display` declaration can hide text for ~100ms on first paint. `font-display: swap` is the chosen default per the audit checklist; the fallback `Noto Sans` covers the Polish diacritic set so no missing glyph appears during the swap.
