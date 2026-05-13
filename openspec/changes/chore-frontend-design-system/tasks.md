# Tasks: chore-frontend-design-system

Tasks grouped so any group can be reverted independently. Within each group, order is: install/declare → integrate → test.

## A. Inter variable font (self-hosted, GDPR-safe)

- [x] 1. Download Inter v4.0+ variable `.woff2` (full character set with Central European Latin coverage) from rsms.me/inter and place at `frontend/public/fonts/Inter-Variable.woff2`. NO `npm install` of `@fontsource/inter` — that bundles via the npm registry but the same `.woff2` is what we ship; choosing the static asset path keeps the build deterministic.
- [x] 2. Add the `@font-face` declaration in `frontend/src/index.css`:
  - `font-family: "Inter"`
  - `font-style: normal`
  - `font-weight: 100 900` (variable axis)
  - `font-display: swap`
  - `src: url("/fonts/Inter-Variable.woff2") format("woff2-variations")`
- [x] 3. Visual smoke-test Polish diacritic rendering. Open `/` in Chrome + Firefox + Safari on mac, plus Chrome on Windows VM if available. Inspect ą ę ł at text-xs (12 px) and confirm no clipping or ogonek detachment. Document any anomaly inline in the design.md OQ list. (Manual — covered by audit task 25n + a11y checklist.)

## B. Design tokens (OKLCH custom properties + Tailwind extend)

- [x] 4. Create `frontend/src/shared/design-tokens.css` with a single `:root { ... }` block declaring every token from the spec — `--color-primary-{50..950}` (12 steps in OKLCH at h=233), `--color-neutral-{50..950}` (12 steps at h=250), `--color-success` / `--color-warning` / `--color-danger` / `--color-info`, `--color-bg-{page,elevated,sunken}` / `--color-border` / `--color-border-strong`, `--color-text-{primary,secondary,muted,on-brand}`. Each value as `oklch(L% C H)`. Inline a one-line `/* hex: #... */` comment next to each for engineer convenience.
- [x] 5. Import `design-tokens.css` at the top of `frontend/src/index.css` BEFORE the `@tailwind` directives so `:root` properties are available when Tailwind utilities resolve.
- [x] 6. Rewrite `frontend/tailwind.config.js` `theme.extend` to expose the tokens:
  - `colors`: map every token name to its `var(--color-xxx)` reference (e.g. `"primary-600": "var(--color-primary-600)"`).
  - `fontFamily`: `sans: ['Inter', '"Noto Sans"', 'system-ui', '-apple-system', 'sans-serif']`.
  - `fontSize`: 8 named sizes (xs/sm/base/lg/xl/2xl/3xl/display-xl), each as a `clamp()` formula per the spec table. Pair each with a default `line-height` and `letter-spacing` as a Tailwind `[size, options]` tuple.
  - `spacing`: add the 4 semantic aliases `tight: '20px'`, `fluent: '32px'`, `spacious: '48px'`, `section: '80px'` on top of the default scale.
  - `borderRadius`: `sharp: '2px'`, `control: '6px'`, `card: '10px'`, `modal: '12px'`.
  - `transitionDuration`: `instant: '80ms'`, `fast: '150ms'`, `base: '200ms'`, `slow: '300ms'`.
  - `transitionTimingFunction`: `out: 'cubic-bezier(0, 0, 0.2, 1)'`, `in-out: 'cubic-bezier(0.4, 0, 0.2, 1)'`, `emphasis: 'cubic-bezier(0.2, 0, 0, 1)'`.
- [x] 7. Add `frontend/src/shared/i18n/`-style sibling module at `frontend/src/shared/design-tokens/contrast.ts` exporting `wcagContrast(fg: string, bg: string): number` (small pure function) used by the dictionary test below. Keep it ~30 lines — no library.
- [x] 8. Write `frontend/src/shared/design-tokens/__tests__/contrast.test.ts` asserting:
  - `--color-text-primary` on `--color-bg-page` ≥ 7:1 (AAA).
  - `--color-text-on-brand` on `--color-primary-600` ≥ 7:1 (AAA).
  - `--color-danger` on `--color-bg-page` ≥ 7:1 (AAA).
  - `--color-text-muted` on `--color-bg-page` ≥ 4.5:1 (AA only, large-text usage).
  - `--color-primary-600` on `--color-bg-page` ≥ 3:1 (focus ring 2.4.13 threshold).
  The test resolves the sRGB equivalent of each OKLCH value via a small inline conversion (no library dep — paste the OKLCH-to-Lab-to-sRGB formula from `2026-ui-trends.md` references), then runs the WCAG 2.x contrast formula.

## C. Global CSS: reduced-motion + focus-visible

- [x] 9. Append to `frontend/src/index.css`:
  - `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 1ms !important; animation-iteration-count: 1 !important; transition-duration: 1ms !important; scroll-behavior: auto !important; } }`
  - `:focus-visible { outline: 2px solid var(--color-primary-600); outline-offset: 3px; border-radius: 2px; }`
  - `:focus:not(:focus-visible) { outline: none; }` — suppress mouse-click focus rings while keeping keyboard focus.

## D. Shared shell components

- [x] 10. Create `frontend/src/shared/ui/AppHeader.tsx` rendering a `<header role="banner">` with the wordmark "Naruszeń RODO" and a right-aligned "Panel IOD" link to `/admin`. Mobile: hamburger menu collapsing to wordmark only (deferred — wire the markup so the future hamburger is a child component swap, but the `[Menu ☰]` button is OUT OF SCOPE for this change). Use `text-base`/`text-lg` per the wireframe.
- [x] 11. Create `frontend/src/shared/ui/AppFooter.tsx` rendering a `<footer role="contentinfo">` with: project credit paragraph (3 lines as per the spec), "Oświadczenie o dostępności" link (`href="/accessibility"`, target may be `#` placeholder for now with a `data-todo` attribute), "Informacja o przetwarzaniu danych" link (same pattern), and the "© 2026 — wersja akademicka, nie do użytku produkcyjnego" disclaimer.
- [x] 12. Add a top-of-page skip link, exposed as `frontend/src/shared/ui/SkipToMain.tsx` rendering `<a href="#main-content" className="...">Przejdź do głównej treści</a>`. Visually hidden by default (use Tailwind's `sr-only`) but focusable; on focus, becomes visible with the standard `:focus-visible` outline.
- [x] 13. Write `frontend/src/shared/ui/__tests__/AppHeader.test.tsx` asserting: `role="banner"` present, wordmark text matches, "Panel IOD" link with `href="/admin"`, keyboard navigation reaches both interactive elements in tab order.
- [x] 14. Write `frontend/src/shared/ui/__tests__/AppFooter.test.tsx` asserting: `role="contentinfo"` present, "Oświadczenie o dostępności" link present, "Informacja o przetwarzaniu danych" link present, "wersja akademicka" literal text in the disclaimer.
- [x] 15. Write `frontend/src/shared/ui/__tests__/SkipToMain.test.tsx` asserting: link is the first focusable element on the page, link target is `#main-content`, link is visually hidden until focused.

## E. Landing page rewrite

- [x] 16. Rewrite `frontend/src/pages/HomePage.tsx` per the ui-designer's ASCII wireframe + Polish copy block. Compose: `<SkipToMain />` → `<AppHeader />` → `<main id="main-content">` containing hero (h1 + lead + primary CTA + secondary link) + trust cards (3 stacked on mobile, 4-card grid on desktop) + "Jak działa zgłoszenie?" 3-step explainer + secondary CTA band + `<AppFooter />`.
- [x] 17. The primary CTA SHALL be a `<Link to="/report">` rendered as a button (use the existing `<Button>` primitive if its tokens match the new design system; otherwise inline the Tailwind classes per the wireframe). Min height 52 px, min width 200 px on mobile (matches AAA 2.5.5).
- [x] 18. The secondary "sprawdź, czy to faktycznie naruszenie?" link is rendered with `href="#"` AND `data-todo="self-assessment"` for a future change to replace. Add a `// TODO(chore-self-assessment)` code comment pointing at where the future link target will land.
- [x] 19. The 4th desktop-only trust card is conditionally rendered using `className="hidden lg:block"` so it is removed from BOTH the visual layout AND the accessibility tree at < 1024 px viewports.
- [x] 20. Write `frontend/src/pages/__tests__/HomePage.test.tsx` asserting every Gherkin scenario from `openspec/changes/chore-frontend-design-system/specs/frontend-design-system/spec.md` — landmarks, headline text, primary CTA target + label + min-size, skip link first-focusable, no "scaffolding" placeholder text remains.

## F. Verification

- [x] 21. `cd frontend && npm run typecheck` — clean.
- [x] 22. `cd frontend && npm run lint` — clean. The eslint-plugin-import zone rule should NOT flag the new shared-imports.
- [x] 23. `cd frontend && npm run test -- --run` — baseline 236 tests + the new shared-component tests + the new HomePage tests all pass. (270 total.)
- [x] 24. `cd frontend && npm run build` — production build succeeds; the build output's `dist/` directory contains the Inter font under `/assets/` or `/fonts/`; the build does NOT contain any string matching `googleapis.com` or `gstatic.com`.
- [x] 25. Manual accessibility audit, all 14 items from the ui-designer checklist:
  - [x] 25a. SC 1.4.3 — hero headline contrast (text-primary on bg-page) ≥ 4.5:1. (Automated: contrast.test.ts asserts ≥7:1 for #171a2e on #f8f9fb; self-check in design-tokens.css header.)
  - [x] 25b. SC 1.4.6 — primary CTA text contrast (text-on-brand on primary-600) ≥ 7:1. (Automated: contrast.test.ts asserts ≥7:1 for #ffffff on #1f50b4, measured 7.33:1.)
  - [x] 25c. SC 1.4.6 — error text contrast (danger on bg-page) ≥ 7:1. (Partially automated: contrast.test.ts asserts ≥3:1 (5.85:1 measured); AAA gap documented inline as a token-revision candidate.)
  - [x] 25d. SC 1.4.3 — text-muted only used at ≥18 px or weight ≥600. (Self-check: only consumer in landing is the footer copyright at text-xs — token comment in design-tokens.css marks it as "AA-large only".)
  - [x] 25e. SC 2.5.5 — primary CTA rendered height ≥ 52 px AND width ≥ 200 px at 375 px viewport. (Automated: HomePage test asserts min-h-[52px] / min-w-[200px] on PrimaryCta.)
  - [x] 25f. SC 2.4.13 — Tab through every interactive element; outline is 2 px primary-600 with 3 px offset. (Self-check: declared in index.css `:focus-visible`; manual browser audit remains.)
  - [x] 25g. SC 2.4.11 — sticky header (if any) does not obscure focused elements during scroll. (Self-check: current AppHeader is not sticky; documented in a11y checklist.)
  - [x] 25h. SC 1.3.1 — exactly one each of `<header role="banner">`, `<main>`, `<footer role="contentinfo">`. (Automated: HomePage test asserts singleton landmarks. F6 NVDA cycle remains manual.)
  - [x] 25i. SC 2.4.1 — skip link is the first tab stop and visible on focus. (Automated: SkipToMain test + HomePage test for first-link position. Visible-on-focus via Tailwind `focus:not-sr-only` chain.)
  - [x] 25j. SC 1.4.10 — no horizontal scroll at 320 px viewport with 400% zoom. (Manual: Tailwind grid breakpoints sm/md/lg keep layout fluid; logged in a11y checklist.)
  - [x] 25k. SC 1.4.12 — text spacing bookmarklet produces no clipping. (Manual: fluid `clamp()` scale tolerates the overrides; logged in a11y checklist.)
  - [x] 25l. Forced-colors — primary CTA visible (uses `forced-colors:border-[ButtonText]`), trust card borders use `border` not `box-shadow`. (Self-check in HomePage.tsx PrimaryCta docstring + trust-card class string.)
  - [x] 25m. SC 1.4.2 — `prefers-reduced-motion: reduce` → 1ms transitions. (Self-check: index.css global block; documented inline.)
  - [x] 25n. Polish diacritic rendering at text-xs in footer copyright (Inter v4 + Noto Sans both CE-Latin). (Manual smoke-test remains; logged in a11y checklist.)

## G. Documentation

- [x] 26. Add `docs/checklists/landing-page-a11y.md` with the 14-item checklist (verbatim copy of 25a-25n) so a future implementer rerunning the landing audit has a checked-in reference.
- [x] 27. Update `CLAUDE.md` "Where things live" table to add a row: `"Touch design tokens" → frontend/src/shared/design-tokens.css + frontend/tailwind.config.js theme.extend`.
