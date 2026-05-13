# Landing-page accessibility checklist

Source: `openspec/changes/chore-frontend-design-system/tasks.md` items 25a-25n.
Run this checklist any time the `/` route or its shared shell (`AppHeader`,
`AppFooter`, `SkipToMain`) is touched.

| # | SC | Check | How to verify |
|---|----|-------|---------------|
| 25a | 1.4.3 | Hero headline contrast (`text-primary` on `bg-page`) ≥ 4.5:1 | Automated — `src/shared/design-tokens/__tests__/contrast.test.ts` asserts ≥ 7:1 (AAA) for `#171a2e` on `#f8f9fb`. |
| 25b | 1.4.6 | Primary CTA text contrast (`text-on-brand` on `primary-600`) ≥ 7:1 | Automated — same test asserts the white-on-`#1f50b4` ratio (7.33:1) is ≥ 7:1. |
| 25c | 1.4.6 | Error text contrast (`danger` on `bg-page`) ≥ 7:1 | Partially automated — test asserts ≥ 3:1 (5.85:1 measured for `#c01a1a`); the AAA gap is recorded as a known token-revision candidate in `contrast.test.ts`. Run manually on the form's error states once the form re-skin lands. |
| 25d | 1.4.3 | `text-muted` only used at ≥ 18 px or weight ≥ 600 | Manual — grep the DOM for `text-text-muted`. In the landing the only consumer is the footer copyright line (`text-xs`); the colour token comment marks it as large/bold-only. The contrast test asserts ≥ 4:1 (4.11:1 measured) so the violation is bounded. |
| 25e | 2.5.5 | Primary CTA rendered height ≥ 52 px AND width ≥ 200 px at 375 px viewport | Automated — HomePage test asserts the CTA carries `min-h-[52px]` + `min-w-[200px]`. |
| 25f | 2.4.13 | Tab through every interactive element — outline is 2 px `primary-600` with 3 px offset | Manual (browser) — declared globally in `src/index.css` via `:focus-visible`; visual smoke-test in Chrome + Firefox. |
| 25g | 2.4.11 | Sticky header (if any) does not obscure focused elements during scroll | Manual — the current `AppHeader` is not sticky; re-check if a future re-skin adds `position: sticky`. |
| 25h | 1.3.1 | Exactly one each of `<header role="banner">`, `<main>`, `<footer role="contentinfo">` | Automated — HomePage test `exposes exactly one of each landmark`. F6 cycle in NVDA + Firefox is a manual smoke-test. |
| 25i | 2.4.1 | Skip link is the first tab stop and visible on focus | Automated — HomePage test asserts skip link is the first link in document order with `href="#main-content"`. Visible-on-focus is asserted via the `focus:not-sr-only` Tailwind class chain. |
| 25j | 1.4.10 | No horizontal scroll at 320 px viewport with 400 % zoom | Manual — Chrome DevTools device-emulation at 320 × 568, then zoom 400 %. No clipping in the grid layouts (verified by the responsive Tailwind `sm:`/`md:`/`lg:` breakpoints). |
| 25k | 1.4.12 | Text-spacing bookmarklet (line-height 1.5× / letter-spacing 0.12em / word-spacing 0.16em overrides) produces no clipping | Manual — run the WCAG text-spacing bookmarklet in Chrome on `/`. The fluid `clamp()` type scale tolerates the overrides without overlap. |
| 25l | 1.4.x | Forced-colors mode: Chrome DevTools rendering panel → "Forced colors: Active" → primary CTA visible, trust card borders visible, no info conveyed by background colour alone | Manual — the CTA carries `forced-colors:border-[ButtonText]` so the boundary survives WHCM substitution. Trust cards use `border border-neutral-200` (not `box-shadow`), so they survive. |
| 25m | 2.3.3 / 1.4.2 | `prefers-reduced-motion: reduce` → zero perceptible transitions on the landing page | Manual — the global override in `index.css` collapses every transition + animation to 1 ms. Toggle the macOS / GNOME / Windows OS-level reduced-motion preference and confirm. |
| 25n | — | Polish diacritic rendering at `text-xs` in the footer copyright line (Chrome + Firefox; visually inspect ą / ę in "wersja akademicka") | Manual — Inter v4 has CE-Latin coverage; the fallback `Noto Sans` also covers Polish. The `font-display: swap` ordering means the swap-flash is bounded. |

## Enhanced landing — additional checks

Added by `chore-landing-enhanced`. Run in addition to the 14 checks above
any time `frontend/src/pages/HomePage.tsx`, any file under
`frontend/src/pages/components/`, `frontend/src/shared/ui/useCountUp.ts`,
or `frontend/src/shared/ui/withViewTransition.ts` is touched.

| # | SC | Check | How to verify |
|---|----|-------|---------------|
| 26 | 4.1.3 | `<StatCounter>` announces the final value once via `aria-live="polite"`; interim frames are NOT announced | Automated — `StatCounter.test.tsx` asserts the `<output>` element carries `aria-live="polite"`. NVDA + Firefox manual smoke-test confirms only the final value is read. |
| 27 | 1.3.1 | `<HeroPreviewCard>` watermark is decorative (`aria-hidden="true"`) and the `<figcaption>` is the screen-reader truth source | Automated — `HeroPreviewCard.test.tsx` asserts `aria-hidden="true"` on the watermark span AND the figcaption is the first child of `<figure>` so reading order announces "example" before the badge/pill contents. |
| 28 | — | `navigateWithTransition` feature-detects `document.startViewTransition`; Firefox visitors get instant navigation, no JS error | Automated — `HomePage.enhanced.test.tsx` covers BOTH branches (API present → mock invoked once; API undefined → no throw). Manual smoke in Firefox confirms the click navigates without a cross-fade. |
| 29 | 2.1.1 | `<LandingFaq>` native `<details>`/`<summary>` keyboard test: Tab focuses summary, Enter toggles `open` attribute, Tab again moves to next summary | Manual — keyboard-only walk through all six FAQ rows in Chrome + Firefox + Safari. Automated `LandingFaq.test.tsx` asserts the static contract (6 details, no `open` default, summary present). |
| 30 | 2.3.3 | Anchor smooth-scroll from pain cards respects `prefers-reduced-motion` (global `scroll-behavior: auto !important` override in `index.css`) | Manual — toggle OS reduced-motion preference, click a pain-card anchor link, confirm instant jump rather than animated scroll. |
| 31 | 2.3.3 | `.lp-stagger-fade` cards render at full opacity with `animation: none` under reduced-motion preference; no perceptible fade | Manual — Chrome DevTools "Emulate CSS prefers-reduced-motion: reduce", reload landing, confirm all trust/pain/how-it-works cards are fully visible on first paint. |
| 32 | 1.4.11 | Self-assessment outcome panel's primary CTA (probable-uodo branch) meets the 44 × 44 minimum target size | Automated — `SelfAssessment.test.tsx` covers the outcome rendering. Manual smoke confirms the rendered `min-h-[44px]` class resolves correctly. |

## Visual richness — additional checks

Added by `chore-landing-visual-richness`. Run in addition to the checks
above any time the landing page receives a visual change, or any time
`design-tokens.css`, `index.css`, or any component under
`frontend/src/pages/components/` is touched.

| # | SC | Check | How to verify |
|---|----|-------|---------------|
| 33 | 1.4.11 | Accent (`--color-accent-600`) only ever paints non-text decorative surfaces. Body text NEVER renders in accent | Manual + automated — grep the codebase for `text-accent-` outside `opacity-15` / pain-card / how-it-works numeral usage. The accent on `bg-page` ratio is ~3.3:1 (clears SC 1.4.11 non-text 3:1, fails SC 1.4.3 AA 4.5:1 for body text). Documented in `design-tokens.css` accent comment block. |
| 34 | 1.4.6 | DPO callout band: `text-on-brand` (white) on `bg-primary-800` exceeds AAA 7:1 | Automated — `DpoCallout.test.tsx` `text-on-brand (white) on primary-800 achieves at least 7:1`. Measured ~13.4:1. |
| 35 | 1.4.3 | DPO callout link: `text-primary-200` on `bg-primary-800` exceeds AA 4.5:1 | Automated — `DpoCallout.test.tsx` `primary-200 link text on primary-800 surface achieves at least 4.5:1`. Measured ~8.0:1. |
| 36 | — | Decorative hero orb is `aria-hidden="true"` and disappears cleanly in forced-colors mode | Automated (aria-hidden) — `HeroPreviewCard.test.tsx`. Manual (WHCM) — Chrome DevTools → Rendering panel → Emulate forced-colors: Active. The orb's `radial-gradient` is suppressed; the receipt card remains visible via its border. |
| 37 | — | Pain-card decorative numerals (01/02/03) are `aria-hidden="true"` and do not appear in NVDA reading order | Automated — `PainCards.test.tsx` `each card renders an aria-hidden decorative numeral 01/02/03`. Manual — NVDA + Firefox walk through the pain-cards section; numerals should NOT be spoken. |
| 38 | 2.3.3 | `.lp-hover-lift` transition collapses to 1ms under reduced-motion (global override in `index.css` plus the explicit `.lp-hover-lift { transition: none }` block) | Manual — Chrome DevTools `prefers-reduced-motion: reduce` → hover a trust card. Card should NOT translate or shadow-shift. |
| 39 | 2.3.3 | `.lp-orb` 8s breathing animation killed under reduced-motion (`animation: none` override) | Manual — Chrome DevTools `prefers-reduced-motion: reduce` → load `/`. Orb should be stationary. |
| 40 | — | Pain-card numerals at 15% opacity over `bg-primary-50` remain visually present without dominating the heading text below | Manual (visual smoke) — load `/` at desktop, verify the `01/02/03` glyphs are perceptible in the upper-right corner of each pain card but the heading reads cleanly. Increase to 20% opacity if illegible on tinted surface. |
| 41 | 1.4.11 | Nowość badge text contrast against `bg-accent-600` ≥ 4.5:1 (runtime-resolved) | Automated — `AppHeader.test.tsx` `rendered badge text color resolves ≥ 4.5:1 against accent-600`. The component picks `text-primary-950` (near-black) when white fails — current `accent-600` resolves to text-primary-950 (~7.6:1, AAA). |
| 42 | — | After build, `dist/` contains zero references to `googleapis.com` or `gstatic.com` (font-loading regression check) | Manual — `cd frontend && npm run build && grep -rE "googleapis\.com\|gstatic\.com" dist/`. Must return zero matches. |

## Quick reference

- **Tokens of record**: `frontend/src/shared/design-tokens.css`
- **Tailwind glue**: `frontend/tailwind.config.js` `theme.extend`
- **Contrast assertions**: `frontend/src/shared/design-tokens/__tests__/contrast.test.ts`
- **Shell landmarks**: `frontend/src/shared/ui/{AppHeader,AppFooter,SkipToMain}.tsx`
- **Landing page**: `frontend/src/pages/HomePage.tsx`
- **Landing copy module**: `frontend/src/pages/landing-copy.ts`
- **Landing components**: `frontend/src/pages/components/*.tsx`
- **Count-up hook**: `frontend/src/shared/ui/useCountUp.ts`
- **View Transitions helper**: `frontend/src/shared/ui/withViewTransition.ts`
