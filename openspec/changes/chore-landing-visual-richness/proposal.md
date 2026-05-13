# Proposal: chore-landing-visual-richness

## Why

The structural enhancement (`chore-landing-enhanced`) added 7 new sections and proper content, but the user's read of the result was direct: "this sucks and looks pretty bad" — too flat, too monochrome, no visual interest, nothing that feels alive. The civic-trust constraint from the research (no stock photography, no glassmorphism, no mascot characters) is still binding, but inside those constraints we have shipped nothing visually richer than a textbook wireframe. This change adds the visual depth the landing needs without crossing into salesy / playful territory the research correctly forbids.

Specifically: one new warm accent color, a decorative OKLCH gradient orb behind the hero card, monochrome line icons in the trust cards, oversized typographic glyphs as decoration on the pain cards, alternating section backgrounds (light → tinted → dark → light rhythm), card depth via shadow tokens, a high-contrast dark band for the DPO callout, larger hero typography (display-2xl), and subtle motion on hover. All gated by `prefers-reduced-motion`. All within the existing OKLCH design-token system — one new accent token plus two new shadow tokens.

## What Changes

- **New token `--color-accent`** in `design-tokens.css`: a warm coral `oklch(70% 0.18 50)` (≈ `#e89870`). Adds visual warmth to the existing cool-blue palette. Used sparingly: hero CTA hover state, "Nowość" badge background, trust-card icon hover, post-submit step-number accents.
- **New shadow tokens** `--shadow-card` and `--shadow-elevated`, primary-tinted (subtle blue cast), applied to trust cards, pain cards, receipt mocks, and self-assessment outcome panels. Replaces today's "everything is a flat border" look.
- **Hero background treatment**: a `linear-gradient(180deg, primary-50, bg-page)` page-top wash + a decorative `radial-gradient` orb in OKLCH (`oklch(75% 0.15 233 / 30%)` fading to transparent) positioned behind the receipt card. The orb is purely decorative (`aria-hidden`), purely CSS — no images, no SVG. Adds depth without committing to figurative artwork that could look amateurish.
- **Hero typography upgrade**: new `text-display-2xl` token (clamp 45 px → 64 px, weight 900, line-height 1.1, letter-spacing -0.04em). Hero H1 uses display-2xl at the `md:` breakpoint and above, display-xl on mobile. Bigger, bolder, more confident.
- **Trust-card monochrome line icons**: 4 inline SVG icons (shield-lock, globe-with-EU-stars, stopwatch-with-72-marker, user-with-x). 32×32 stroke icons drawn directly inline in JSX (no asset request, no library). Stroke color `primary-600` default, transitions to `accent` on card hover (200 ms).
- **Pain-card decorative numerals**: each pain card gets a large `01` / `02` / `03` glyph positioned absolute top-right at `oklch(... / 15%)` opacity, weight 900, ~80 px. Typographic decoration — visual interest from existing typography tokens, not from added imagery.
- **Section background alternation**: hero (gradient), stat (bg-page), pain cards (`bg-primary-50` tinted wash), self-assessment (bg-page), trust (bg-page), post-submit (`bg-sunken`), how-it-works (`bg-primary-50`), **DPO callout (`bg-primary-800` dark with `text-on-brand`)**, secondary CTA (`bg-page`), FAQ (`bg-page`), footer (`bg-sunken`). The dark DPO band is the visual rhythm anchor — every other section is light, the DPO callout is a high-contrast break.
- **Card-hover motion** (PRM-gated): trust cards, pain cards, and FAQ summaries gain a 200 ms transition on hover combining a 4-px Y translate + shadow-card→shadow-elevated. Self-assessment outcome panels keep their 200 ms opacity fade.
- **Hero orb breathing** (PRM-gated): the decorative gradient orb has an 8 s scale animation (1.0 ↔ 1.05) on infinite loop. Single CSS keyframe. Killed by `prefers-reduced-motion: reduce`.
- **"Nowość" badge gets the accent color**: today it's primary-tinted (cool). Switch to warm coral accent so it actually pops as the "see this!" element it's supposed to be.

NOT in scope:
- Any stock photography or hero illustration of human figures.
- Glassmorphism (`backdrop-filter: blur`) anywhere.
- 3D mascot characters or 3D renders.
- Scroll-driven parallax or any displacement animation.
- Cursor-following effects.
- Dark mode as a manual toggle (the DPO callout block uses primary-800 surface; it is NOT a page-level dark mode).
- Form (`/report`) re-skin or admin re-skin — out of scope for this change.

## Capabilities

### New Capabilities

None. This change layers visual richness on top of the existing `frontend-design-system` capability.

### Modified Capabilities

- `frontend-design-system` — adds the accent color token, shadow tokens, display-2xl type size, section-background alternation requirements, card-hover motion rules, and the DPO-callout dark-surface requirement.

## Impact

### Code

- **Modified**: `frontend/src/shared/design-tokens.css` — adds `--color-accent` (3 OKLCH stops: 500/600/700 for hover) and `--shadow-card` + `--shadow-elevated`.
- **Modified**: `frontend/tailwind.config.js` — exposes the new tokens under `theme.extend.colors.accent`, `theme.extend.boxShadow.card` + `.elevated`, and `theme.extend.fontSize` gets `text-display-2xl`.
- **Modified**: `frontend/src/index.css` — adds `@keyframes lp-orb-breath` (8 s scale), the `.lp-hover-lift` class for cards (4 px translateY + shadow transition), and `:focus-visible` accent variant for warm-accent-bordered surfaces. All gated behind reduced-motion.
- **Modified**: `frontend/src/pages/HomePage.tsx` — applies the new gradient hero, the decorative orb, the new H1 size, the section-background alternation, and passes the `accent` color theme through where needed.
- **Modified**: `frontend/src/pages/components/HeroPreviewCard.tsx` — gains the OKLCH gradient orb backdrop via a sibling absolute-positioned div + the `shadow-elevated` class on the card itself.
- **Modified**: `frontend/src/pages/components/PainCards.tsx` — adds the decorative numerals + `lp-hover-lift` class.
- **Modified**: `frontend/src/pages/components/DpoCallout.tsx` — re-skinned as the dark high-contrast block: `bg-primary-800` surface, `text-on-brand` heading + body, bright primary-200 underlined link.
- **Modified**: `frontend/src/shared/ui/AppHeader.tsx` — Nowość badge background switches from primary-tinted to `accent` color.
- **New**: `frontend/src/shared/ui/icons/` — directory containing 4 inline SVG components: `ShieldLockIcon.tsx`, `GlobeStarsIcon.tsx`, `Stopwatch72Icon.tsx`, `UserXIcon.tsx`. Each is a small functional component accepting `className` for size + color, no animation, no dependency.
- **Modified**: `frontend/src/pages/components/PostSubmitNarrative.tsx` (or wherever trust cards live) — uses the new icons + `lp-hover-lift` + `shadow-card` class.
- **Modified**: Tests — every modified component's test file gets one or two new assertions covering the visual upgrades (icon presence, shadow class, accent color used, decorative numeral rendered).

### Tests

- New tests: ~12 new assertions across the existing component test files (icon presence in trust cards, decorative numerals in pain cards, dark surface on DPO callout, accent class on Nowość badge, display-2xl on hero h1 at desktop).
- The existing 342 tests must continue to pass — the new tokens are additive; component shapes are unchanged.
- Manual accessibility audit re-run, with focus on: contrast of `accent` on bg-page (≥3:1 for non-text, ≥4.5:1 for text); contrast of white on `primary-800` for the DPO band (must hit AAA 7:1); contrast of `primary-200` underlined link on `primary-800` (≥4.5:1 minimum); reduced-motion still kills every new animation.

### Dependencies

None. No npm install. SVG icons are inline in TSX. Gradient orb is pure CSS. Motion is pure CSS keyframes.

### Backwards compatibility

Additive. The `--color-accent` token is new (no collision). The shadow tokens are new (no collision). The `text-display-2xl` size is new (no collision). The `.lp-hover-lift` class is new (no collision). Existing component tests pass unchanged unless they specifically asserted "no shadow" or "card surface is flat" — they don't.

The DPO callout re-skin from light → dark surface is the only user-visible change to an existing component beyond the landing page itself. The component lives in `frontend/src/pages/components/` and is only consumed by `HomePage.tsx`, so no other route is affected.

### Risk

- **AAA contrast of `text-on-brand` on `primary-800`** — `text-on-brand` is white `#ffffff`; `primary-800` is `#0f2d6b`. WCAG contrast ≈ 13.4:1, well above AAA. Confirmed.
- **`accent` warm coral readability** — `oklch(70% 0.18 50)` (`#e89870`) on white achieves ~2.4:1. NOT usable as text. Only used as a decorative fill (badge background, hover-state icon stroke, decoration). Documented as "non-text accent" in the token comment.
- **Decorative orb visibility in `forced-colors` mode** — the gradient orb is a CSS background gradient. WHCM replaces it with the OS Canvas color, which means the orb disappears. Acceptable degradation: the orb is decorative, not informational. The receipt card behind it remains fully visible because it has its own background + border.
- **Decorative numerals on pain cards** — the `01/02/03` glyphs are decorative and must be `aria-hidden="true"`. Test assertion enforces this.
- **Section background alternation introducing color clash** — `bg-primary-50` on a card + `shadow-card` (primary-tinted) on a card sitting on `bg-primary-50` may look muddy. Smoke-test addresses this; if needed, cards on tinted sections drop `shadow-card` in favor of a `border` only.
- **Hero gradient + orb in Firefox** — Firefox renders OKLCH gradients via its OKLCH support (Firefox 113+). Older Firefox falls back to the browser's stop-only interpolation. No visual breakage; minor color drift acceptable on legacy browsers.
- **Accent CTA on hover** — the primary CTA's hover state changes background from `primary-600` to a coral accent. The text remains white. White on `accent` (`#e89870`) is ~2.4:1 — fails contrast. Mitigation: do NOT use accent as the hover fill on the primary CTA. Instead, the accent is used for: Nowość badge background (with `text-on-brand` only when contrast verified — switch to `text-primary` if not), trust-card icon hover (stroke change, not fill), decorative orb tint. This is enforced in the design and the audit.

## References

- Binding: `docs/research/2026-ui-landing-blueprint.md` (the consolidated 3-agent investigation; this change is the visual layer the blueprint demanded but the previous change didn't ship).
- Binding: `docs/research/2026-ui-trends.md` — OKLCH gradient interpolation as the 2026-modern decoration pattern.
- Binding: `docs/research/2026-ui-competitive.md` — Mercury / Linear / Stripe section-background alternation pattern; Snyk dark-band rhythm anchor.
- Binding: `docs/research/2026-ui-accessibility.md` — reduced-motion gating + contrast verification rules.
