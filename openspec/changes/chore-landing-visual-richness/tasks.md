# Tasks: chore-landing-visual-richness

Grouped so individual visual moves can be reverted independently.

## A. New tokens (color + shadow + display-2xl)

- [x] 1. Edit `frontend/src/shared/design-tokens.css`:
  - Add `--color-accent-500: oklch(75% 0.16 50)` (lighter coral, ≈ `#eda988`)
  - Add `--color-accent-600: oklch(60% 0.18 50)` (canonical coral, ≈ `#c87a55`)
  - Add `--color-accent-700: oklch(50% 0.16 50)` (deeper coral, ≈ `#a35e3d`)
  - Add `--shadow-card: 0 1px 3px oklch(40% 0.08 233 / 0.08), 0 1px 2px oklch(40% 0.08 233 / 0.04);`
  - Add `--shadow-elevated: 0 8px 24px oklch(40% 0.08 233 / 0.12), 0 2px 8px oklch(40% 0.08 233 / 0.06);`
  - Top-of-section comment block documenting: "Accent is non-text decorative; use as background, hover stroke, or low-opacity decoration only. Shadow tokens are primary-tinted intentionally."
- [x] 2. Edit `frontend/tailwind.config.js` `theme.extend`:
  - `colors.accent.{500,600,700}: var(--color-accent-{500,600,700})`
  - `boxShadow.card: var(--shadow-card)`, `boxShadow.elevated: var(--shadow-elevated)`
  - `fontSize['display-2xl']: ['clamp(2.8125rem, 2.4rem + 1.6vw, 4rem)', { lineHeight: '1.1', letterSpacing: '-0.04em', fontWeight: '900' }]`

## B. Global CSS additions (orb breath + hover lift)

- [x] 3. Append to `frontend/src/index.css`:
  - `@keyframes lp-orb-breath { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.05); } }`
  - `.lp-orb { animation: lp-orb-breath 8s ease-in-out infinite; }`
  - `.lp-hover-lift { transition: transform 200ms cubic-bezier(0, 0, 0.2, 1), box-shadow 200ms cubic-bezier(0, 0, 0.2, 1); }`
  - `.lp-hover-lift:hover { transform: translateY(-4px); box-shadow: var(--shadow-elevated); }`
  - Reduced-motion block at the bottom: `@media (prefers-reduced-motion: reduce) { .lp-orb { animation: none; } .lp-hover-lift { transition: none; } .lp-hover-lift:hover { transform: none; } }`

## C. Inline SVG icon components (`frontend/src/shared/ui/icons/`)

- [x] 4. Create `frontend/src/shared/ui/icons/ShieldLockIcon.tsx` — simple shield + central lock keyhole geometry, 32 × 32 viewBox, `stroke="currentColor" stroke-width="2" fill="none"`, accepts `className?: string`, defaults `aria-hidden="true"`.
- [x] 5. Create `frontend/src/shared/ui/icons/GlobeStarsIcon.tsx` — circle with one horizontal + one vertical great-circle line + 5 small star dots evenly spaced around the upper hemisphere (representing the EU 12-star ring schematically). Same conventions.
- [x] 6. Create `frontend/src/shared/ui/icons/Stopwatch72Icon.tsx` — circle clock face + crown stem + a single hand pointing to "72" position (approximately 4 o'clock if scaled around 60). Same conventions.
- [x] 7. Create `frontend/src/shared/ui/icons/UserXIcon.tsx` — circle head + body silhouette + small X overlay (cross of two strokes) bottom-right. Same conventions.
- [x] 8. Create `frontend/src/shared/ui/icons/__tests__/icons.test.tsx` — render each of the 4 icons, assert (a) renders an `<svg>` element with `viewBox="0 0 32 32"`, (b) has `aria-hidden="true"`, (c) accepts and forwards a `className` prop.

## D. HeroPreviewCard + orb

- [x] 9. Edit `frontend/src/pages/components/HeroPreviewCard.tsx`:
  - Wrap the existing `<figure>` in a positioning container `<div className="relative">`.
  - Inside the container BEFORE the figure, render a sibling `<div aria-hidden="true" className="lp-orb absolute -inset-12 -z-10 rounded-full" style={{ background: 'radial-gradient(circle at 30% 30%, oklch(75% 0.15 233 / 0.30), oklch(75% 0.15 233 / 0) 70%)' }} />`.
  - On the `<figure>` itself, add `shadow-elevated` class (Tailwind) AND `relative` so it stacks above the orb.
- [x] 10. Update `frontend/src/pages/components/__tests__/HeroPreviewCard.test.tsx` — add an assertion that the orb sibling exists with `aria-hidden="true"` AND its parent `<figure>` has the `shadow-elevated` class.

## E. PainCards — decorative numerals + lift

- [x] 11. Edit `frontend/src/pages/components/PainCards.tsx`:
  - Add `relative overflow-hidden lp-hover-lift shadow-card` to each card's root `<article>`.
  - Inside each card, render a sibling decorative `<span aria-hidden="true" className="absolute top-4 right-6 text-[80px] font-black leading-none text-accent-600 opacity-15 select-none">{ ['01','02','03'][index] }</span>`.
  - Ensure the existing card content has `relative` z-index so the numeral does not visually overlap the heading text.
- [x] 12. Update the pain-cards section background: in `HomePage.tsx`, ensure the section wrapping the cards has `bg-primary-50` (per the section alternation in tasks G).
- [x] 13. Update `frontend/src/pages/components/__tests__/PainCards.test.tsx`: assert each card contains an `aria-hidden="true"` element with text `01`/`02`/`03` and that each card root has the `lp-hover-lift` and `shadow-card` classes.

## F. TrustCards — icons + lift + card shadow

- [x] 14. Edit `frontend/src/pages/HomePage.tsx` (or whichever file currently renders the trust cards inline — the existing landing renders trust cards inside `HomePage`):
  - Import the 4 icon components from `@/shared/ui/icons/`.
  - For each trust card, insert the corresponding icon at the top of the card body with `className="h-8 w-8 text-primary-600 transition-colors duration-200"`.
  - Add `lp-hover-lift shadow-card` to each card root.
  - Add `group` to each card root; change the icon class to `group-hover:text-accent-600`.
- [x] 15. Add `frontend/src/pages/__tests__/HomePage.trustcards.test.tsx` (or extend existing) asserting: each of the four trust cards contains exactly one `<svg>` element, each card root has `lp-hover-lift` and `shadow-card` classes.

## G. Section background alternation in HomePage

- [x] 16. Edit `frontend/src/pages/HomePage.tsx` — apply explicit background classes to each section's root element:
  - Hero `<section>`: `bg-gradient-to-b from-primary-50 to-bg-page` (Tailwind utility uses tokens). If Tailwind 3.4 cannot resolve `from-primary-50` via theme.extend, fall back to a raw `style={{ background: 'linear-gradient(180deg, var(--color-primary-50), var(--color-bg-page))' }}`.
  - Stat section: `bg-page`.
  - Pain-cards section: `bg-primary-50`.
  - Self-assessment section: `bg-page`.
  - Trust-cards section: `bg-page`.
  - Post-submit section: `bg-sunken`.
  - How-it-works section: `bg-primary-50`.
  - DPO callout section: `bg-primary-800 text-on-brand` (handled in section H).
  - Secondary CTA section: `bg-page`.
  - FAQ section: `bg-page`.
- [x] 17. Update `frontend/src/pages/__tests__/HomePage.enhanced.test.tsx` to add a single assertion that the DPO callout section's resolved background matches `--color-primary-800`.

## H. DpoCallout re-skin (dark band)

- [x] 18. Edit `frontend/src/pages/components/DpoCallout.tsx`:
  - Wrap content in a section / div with `bg-primary-800` and `text-on-brand` (white).
  - Heading: `text-display-xl md:text-display-2xl font-extrabold` — large enough to match the new visual rhythm.
  - Body paragraph: `text-on-brand opacity-90` (or use `text-primary-100` if it tests cleanly against primary-800).
  - The "Otwórz panel IOD →" link: `text-primary-200 underline decoration-2 underline-offset-4 hover:text-on-brand`.
  - Padding: `py-spacious` (48 px) at minimum.
- [x] 19. Update `frontend/src/pages/components/__tests__/DpoCallout.test.tsx`: assert the section's resolved background-color matches `--color-primary-800`, the heading's resolved color is white, and the link's resolved color contrast against the section background is ≥ 4.5:1 (use the existing contrast helper from `chore-frontend-design-system`).

## I. PostSubmitNarrative — re-uses elevated shadow

- [x] 20. Edit `frontend/src/pages/components/PostSubmitNarrative.tsx` to ensure the receipt-mock inside the section uses `<HeroPreviewCard />` (already the case per `chore-landing-enhanced`). Confirm the post-submit section has `bg-sunken` per task 16.
- [x] 21. Update `frontend/src/pages/components/__tests__/PostSubmitNarrative.test.tsx`: assert the section's resolved background matches `--color-bg-sunken`.

## J. AppHeader Nowość badge — accent fill with verified contrast

- [x] 22. Edit `frontend/src/shared/ui/AppHeader.tsx`:
  - Replace the badge's current `bg-primary-100` (or whatever cool tint it has) with `bg-accent-600`.
  - Compute the text color: if `wcagContrast(text-on-brand, accent-600) >= 4.5` use `text-on-brand`; else use `text-primary-950`. The decision happens at runtime via the existing `contrast.ts` helper imported from `@/shared/design-tokens/contrast`. This keeps the badge automatically conformant if the accent token is ever re-tuned.
- [x] 23. Update `frontend/src/shared/ui/__tests__/AppHeader.test.tsx`: add a test using the contrast helper that asserts the resolved badge text color achieves ≥ 4.5:1 against `--color-accent-600`.

## K. Hero H1 typography bump

- [x] 24. Edit `frontend/src/pages/HomePage.tsx`:
  - Change the hero H1's existing class from `text-display-xl ... font-extrabold ...` to `text-display-xl md:text-display-2xl font-black tracking-tight md:tracking-tighter`.
  - Make sure the headline still wraps cleanly on tablet (768 px) and desktop (1280 px) — the `clamp()` curve resolves to ~52 px at 1024 px which the headline accommodates.
- [x] 25. Update `frontend/src/pages/__tests__/HomePage.test.tsx` and `HomePage.enhanced.test.tsx`: assert the hero `<h1>` has `text-display-2xl` (or the resolved 56+ px font-size) at desktop test viewports.

## L. Verification

- [x] 26. `cd frontend && npm run typecheck` — clean.
- [x] 27. `cd frontend && npm run lint` — clean.
- [x] 28. `cd frontend && npm run test -- --run` — baseline 342 + new visual tests pass (expect ~360+).
- [x] 29. `cd frontend && npm run build` — clean. Regression check: `grep -rE "googleapis\.com|gstatic\.com" dist/` returns zero matches.
- [x] 30. Append to `docs/checklists/landing-page-a11y.md` a "Visual richness — additional checks" section with:
  - Accent on bg-page ≥ 3:1 (non-text decoration only).
  - Text-on-brand on primary-800 ≥ 7:1 (DPO band).
  - Primary-200 underlined link on primary-800 ≥ 4.5:1.
  - Decorative orb is `aria-hidden` and disappears cleanly in forced-colors mode.
  - Pain-card decorative numerals are `aria-hidden` and do not appear in NVDA reading order.
  - `lp-hover-lift` collapses under reduced-motion.
  - Orb breathing animation killed under reduced-motion.
