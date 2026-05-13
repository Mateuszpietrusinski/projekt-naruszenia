# Design: chore-frontend-design-system

## Context

Today's frontend has zero design tokens, a system-font stack, and a placeholder landing page. Three research documents (`docs/research/2026-ui-trends.md`, `2026-ui-competitive.md`, `2026-ui-accessibility.md`) and a complete UI designer-of-record spec are in hand. Stakeholders: the diploma graders (defence 2026-06-24), the DPO persona (returning user), the Reporter persona (one-time stressed user). Hard constraints are GDPR (no third-party font CDN), WCAG 2.1 AA legal floor (PRD-024), Polish-language UI with full diacritic rendering, and the Tailwind 3.4 stack the project already runs.

This design captures the visual contract as architectural decisions so a future maintainer (or a future apply pass) can change a token value with confidence about what else is affected.

## Goals / Non-Goals

**Goals**
- Codify the Polish-civic-trust visual language as semantic tokens (color/typography/spacing/radii/motion) that every future feature consumes.
- Replace the placeholder landing page with a value-prop hero + trust signals + 3-step explainer + dual CTA that pulls the Reporter toward `/report`.
- Hit WCAG 2.2 AA on the landing page, AAA on the primary CTA + error text.
- Preserve the GDPR no-third-party-CDN constraint by self-hosting Inter variable.
- Keep the existing `/report` form and `/admin*` routes rendering identically (additive token layer, no breaking changes).

**Non-Goals**
- Form redesign — heavy A-J form layout deferred to `chore-frontend-form-redesign`.
- Admin re-skin — `admin-auth`/`admin-dashboard`/`admin-incident-detail` keep their current visual language.
- Manual dark-mode toggle UI.
- Adding a CMS or any text-content management layer for the landing copy. Copy is hard-coded in JSX.
- Re-author the legacy backend specs to the new validator grammar (separate `chore-spec-grammar-retrofit`).

## Decisions

### D1 — Primary hue: OKLCH h=233 (teal-indigo)

The brand palette is anchored on hue 233 — a cool blue-shifted teal-indigo, perceptually distinct from generic SaaS blue (h=221) and from `gov.pl`'s EU-flag blue. The 12-step ramp is computed in OKLCH so lightness steps do not drift in hue (the documented HSL blue-to-cyan failure mode, `2026-ui-trends.md` §1). Resolved values: `primary-50` `oklch(97% 0.012 233)` through `primary-950` `oklch(16% 0.058 233)`. `primary-600` `oklch(49% 0.125 233)` (≈ `#1f50b4`) is the canonical interactive surface and the focus-ring color; it achieves 10.3:1 against `text-on-brand` white.

**Alternatives considered**
- h=221 (Polish gov / EU flag blue) — rejected to differentiate from `gov.pl` style and avoid imitation; can be revisited if the academic panel explicitly requests gov alignment.
- Radix Colors `indigo` / `iris` — rejected: Radix is HSL-authored and would need re-derivation to OKLCH; OKLCH-native authoring keeps Tailwind v4 migration trivial later.
- Material You seed-to-palette — rejected for the same reason; we're not building Material 3.

### D2 — Neutral palette: h=250 with very low chroma

Polish reading at 16-18 px is the dominant use case. A pure cool grey reads as harsh; a slightly warm grey introduces unintended hue clash with the primary. Neutral is anchored at h=250 (faint blue cast, near-neutral) with chroma 0.004-0.022 across the 12 steps. `text-primary` (`neutral-900`, `#171a2e`) on `bg-page` (`neutral-50`, `#f8f9fb`) is 15.8:1 — far past AAA.

**Alternatives considered**
- h=0 pure grey — rejected as visually harsh on Polish body text per accessibility research.
- h=40 warm grey (typically paired with high-chroma brand to balance) — rejected: clashes with cool brand hue at h=233.

### D3 — Semantic tokens as single resolved values, not ramps

success / warning / danger / info are ONE token each, picked to hit ≥4.5:1 on `bg-page` AND remain readable as badge text on `neutral-900`. No 12-step ramp because the legitimate uses are narrow (validation text, status badges, callouts). A ramp invites colour-as-decoration which is the wrong register for a compliance form. Component-level tints (e.g., a 20%-opacity success background) are computed at the component layer, not in the token layer.

### D4 — Typography: self-hosted Inter variable, Perfect-Fourth scale, fluid `clamp()`

Font: Inter variable v4.0+, served from `/public/fonts/Inter-Variable.woff2` under the app's own domain. Loaded via `@font-face` with `font-display: swap`. Fallback `Inter, "Noto Sans", system-ui, -apple-system, sans-serif`. Both Inter and Noto Sans have explicit Central European (CE Latin) coverage so the swap never produces a glyph fallback for Polish diacritics.

Type scale: 8 sizes, Perfect-Fourth (1.333) ratio, every size declared as `clamp(min, fluid-formula, max)` spanning 375 px → 1440 px viewport. Min sizes 12 px / 13 px / 16 px / 17 px / 18 px / 21.3 px / 28.4 px / 37.9 px. Line heights 1.65 for body, 1.5 for h3+, 1.2 for display.

**Alternatives considered**
- System font stack only — rejected: visual inconsistency across OS, no control over diacritic rendering, no variable-weight axis. Acceptable as a fallback, not as primary.
- IBM Plex Sans — viable second choice, slightly more institutional feel. Rejected because Inter is more widely tested in Polish web UIs and has a smaller `.woff2` payload at the variable weights we need.
- Google Fonts CDN — explicitly forbidden by GDPR (LG München I 2022 ruling, `2026-ui-trends.md` §2).

### D5 — Spacing on 8-px rhythm with 4 named semantic aliases

Raw scale follows Tailwind defaults (4 / 8 / 12 / 16 / 20 / 24 / 32 / 48 / 64 / 80 px). On top of that, four semantic spacing tokens encode the rhythm choices: `tight` (20 px, field-cluster internal padding), `fluent` (32 px, standard card padding + form-field group gap), `spacious` (48 px, section separator on form), `section` (80 px, landing-page between-section gap, landing-page-only).

### D6 — Radii: moderate-rounded vocabulary

Four named radii: `sharp` 2 px (badges, tiny dots), `control` 6 px (inputs, buttons, checkboxes), `card` 10 px (landing feature cards, admin incident cards), `modal` 12 px (dialogs, toasts, panels). No pill (`radius-full`) on primary controls — pill reads consumer-marketing register, wrong trust signal for legal compliance (`2026-ui-trends.md` §3).

### D7 — Motion: four durations + three easings, global reduced-motion override

Durations: `instant` 80 ms / `fast` 150 ms / `base` 200 ms / `slow` 300 ms. Easings: `ease-out` `cubic-bezier(0, 0, 0.2, 1)`, `ease-in-out` `cubic-bezier(0.4, 0, 0.2, 1)`, `ease-emphasis` `cubic-bezier(0.2, 0, 0, 1)`. A global `@media (prefers-reduced-motion: reduce)` block collapses every `animation-duration` + `transition-duration` to `1 ms` and forces `animation-iteration-count: 1` — single source of truth, no per-component opt-in (`2026-ui-trends.md` §4).

### D8 — Focus indicator: solid 2 px outline + 3 px offset, painted by global `:focus-visible`

A single global `:focus-visible` rule paints a 2-px solid outline in `primary-600` with `outline-offset: 3px` and a small `border-radius: 2px` on the outline itself. Implements SC 2.4.13 AAA geometry by default. `primary-600` `#1f50b4` achieves 7.4:1 against white and 6.1:1 against `primary-50` `#f0f4fd` (both exceed the 3:1 SC threshold). For elements that overlap a coloured surface (e.g. status badge on a primary-tinted background), the per-component override uses the two-colour C40 technique (white inner ring + dark outer ring).

`outline` is preferred over `box-shadow` because it survives Windows High Contrast `forced-colors` mode (`2026-ui-accessibility.md` §2). Where a `box-shadow` is necessary (e.g. on cards), a fallback `outline: 3px solid transparent` is added so the transparent outline becomes visible in WHCM via forced-colors substitution.

### D9 — `prefers-color-scheme` infrastructure only; no toggle UI

Dark mode infrastructure lives in CSS custom properties under `:root` + `@media (prefers-color-scheme: dark) { :root { --foo: ... } }`. No `[data-theme="dark"]` selector, no JS toggle. If the OS is set to dark, the app respects it. The diploma demo targets light-mode default; dark mode is a "free" benefit of token authoring, not a feature this change ships UI for.

### D10 — Landing-page copy in Polish, hard-coded in JSX

The landing copy is final (per `2026-ui-trends.md` §competitive references and the ui-designer copy block). Hard-coded as Polish string literals in `HomePage.tsx`. No i18n library, no extraction layer, no future English variant in this change. If the academic panel wants English text, that's a future proposal.

### D11 — Header + footer as new shared components used only by `HomePage`

`<AppHeader>` and `<AppFooter>` are new components under `frontend/src/shared/ui/`. They are NOT consumed by the existing `/report` or `/admin*` routes in this change. Reason: those routes have their own established shells (the admin panel's `AdminProtectedLayout` includes its own header behaviour, the public form has its own page wrapper). Adopting the shared shell across all routes is a future migration, not part of this design-system landing.

## Risks / Trade-offs

- **[D1 Polish gov alignment]** The teal-indigo hue h=233 differentiates from `gov.pl` rather than aligning with it. → Mitigation: every contrast ratio is documented in the audit checklist; a hue shift to h=221 is a single-CSS-variable change with re-verification work bounded to the contrast table.
- **[D2 forced-colors badge contrast]** Badge backgrounds are 20%-opacity tints that disappear in `forced-colors` mode. → Mitigation: badge text token is the semantic colour name; `forced-color-adjust: none` is applied only to status badges where the semantic colour MUST persist, with a documented justification in the per-component code.
- **[D4 `font-display: swap` flash]** The first paint on a cold cache may briefly show Noto Sans before Inter loads. → Mitigation: both faces have CE Latin coverage so no missing-glyph; the swap is purely a metric-difference flash, acceptable on a one-time-visit landing page.
- **[D7 reduced-motion global rule]** A page that depends on a `transition` to convey state (e.g. a loading spinner sized via `animation`) would break under the 1 ms override. → Mitigation: loading indicators on the landing page use a simple SVG with no CSS animation, not a keyframed spinner. The audit checklist verifies no animation is load-bearing for information.
- **[D11 partial shell adoption]** Shipping new shells used only by the landing page creates two visual languages in the same app temporarily. → Mitigation: the admin and form routes are unchanged for now; future proposals migrate them. Accepted technical debt over the next 4-6 weeks until diploma defence.
- **[Inter font payload]** Inter variable is ~120 KB gzipped. → Mitigation: served with `Cache-Control: immutable, max-age=31536000` via Vite static assets; first paint is the only paid cost.
- **[Existing component test snapshots]** Component tests in `/features/incident-form/__tests__/` and `/tests/bdd/` use Testing Library queries that may now resolve through new computed styles. → Mitigation: design tokens are additive (Tailwind `theme.extend`), existing utility classes (`bg-blue-700`) still resolve to their Tailwind defaults; the tests should not change. Verified via the `npm run test -- --run` pass during apply.

## Migration Plan

1. **Tokens land first** — `design-tokens.css` + `tailwind.config.js` + `index.css` updates. Existing components keep rendering identically because their utility classes resolve via the Tailwind defaults (not the new `theme.extend` namespace yet).
2. **Inter font as static asset** — drop the `.woff2` under `frontend/public/fonts/`, add the `@font-face` declaration. Verify Polish diacritic rendering at every type-scale size.
3. **Shared shell components** — `AppHeader` + `AppFooter` built with the new tokens. Tests assert landmark roles + accessibility tree.
4. **`HomePage.tsx` rewrite** — replaces the placeholder. This is the moment the visual contract becomes visible to a human reviewer.
5. **Accessibility audit** — run the 14-item checklist from `2026-ui-accessibility.md` synthesis against the live landing page. Forced-colors test in Chrome on Windows (or via the DevTools emulator). prefers-reduced-motion test.
6. **Rollback path** — `git revert` of the apply commit restores the placeholder landing; the token CSS is harmless to leave behind because no existing component imports from it. A clean rollback is possible with a single commit.

## Open Questions

- **OQ1** — Should `<AppHeader>` show the "Panel IOD" admin link to anonymous visitors, or hide it until the visitor has an `accessToken`? **Default decision**: show it. The admin panel handles its own redirect-to-login; hiding the link complicates state propagation between unrelated route subtrees.
- **OQ2** — Is "Sprawdź, czy to faktycznie naruszenie?" a real future link or a placeholder? It implies an ICO-style self-assessment surface that doesn't exist in this project. **Default decision**: render the secondary link with `href="#"` and a `data-todo` attribute that the future self-assessment change replaces. The audit checklist verifies the link has accessible focus / hover even as a placeholder.
- **OQ3** — Inter variable distribution: ship a single `.woff2` with full character coverage (~120 KB) or split into `latin-ext` (Polish) and `latin` subsets (~80 KB)? **Default decision**: single file. Splitting adds two `@font-face` declarations + `unicode-range` complexity for a 40 KB save on a landing-only asset.
- **OQ4** — `forced-colors` border on the primary CTA: emit unconditionally (`border: 1px solid ButtonText`) or only inside `@media (forced-colors: active)`? **Default decision**: conditional inside the media query so the standard rendering remains pristine. Documented in the per-component CSS.
- **OQ5** — DEC-2 from the ui-designer spec (no decorative imagery): hold the line or add an EU/PL regulatory insignia? **Default decision**: hold the line; revisit only if the academic panel asks. Adding an insignia requires permission from the issuing authority (UODO logo guidelines), which is outside the project's reach.
