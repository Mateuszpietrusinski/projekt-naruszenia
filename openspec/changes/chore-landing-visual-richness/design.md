# Design: chore-landing-visual-richness

## Context

Two prior changes shipped the design tokens (`chore-frontend-design-system`) and the content structure (`chore-landing-enhanced`). The result was structurally correct, accessible, and content-complete — but visually flat. The user's frustration is the natural reaction to a textbook-perfect minimal landing on a project that needs to feel alive for a diploma defence and for the stressed reporter who must trust it within seconds.

This change is the visual layer the prior changes left out. It does NOT contradict any earlier decision. It ADDs tokens, decoration, motion, and depth strictly within the constraints the research bundle locked in (no stock photos, no glassmorphism, no mascot, no scroll parallax, no cursor effects, reduced-motion floor).

## Goals / Non-Goals

**Goals**
- Make the landing visually distinct from "wireframe with classes applied" by adding warmth, depth, alternation, and motion — none of which compromises civic-trust register or WCAG 2.2 AA.
- Establish ONE warm accent color to balance the cool-blue palette without introducing a new brand.
- Make the DPO callout a structural rhythm anchor via a dark high-contrast band.
- Give the hero a single decorative visual element (OKLCH gradient orb) that adds depth without requiring custom illustration.
- Give the pain cards typographic decoration (oversized numerals) so they feel designed, not templated.

**Non-Goals**
- Re-skin `/report` (the form) or `/admin*` (admin panel).
- Add manual dark-mode toggle UI. The DPO band uses a dark surface; the rest of the app is light.
- Add a custom-illustration-style hero (commission-grade SVG art). The decorative orb is pure CSS; the icons in trust cards are simple monochrome line glyphs that are hard to get wrong.
- Add any animation library (no Framer Motion, no GSAP, no react-spring). Pure CSS keyframes only.
- Add any image / photo asset. The build output must remain image-free.

## Decisions

### D1 — Accent hue: warm coral, OKLCH h=50

The new `--color-accent` is `oklch(70% 0.18 50)` (≈ `#e89870`), a warm coral that sits perceptually opposite the cool-blue brand on the OKLCH color wheel. It is NOT a second brand color. It is a single emphasis accent used in: the Nowość badge background, hover-state icon strokes on trust cards, decorative numerals on pain cards, the breathing-orb tint variant, and one or two highlight strokes in custom SVG icons.

The token ships as a 3-step micro-ramp (`accent-500`/`accent-600`/`accent-700`) so a future component can pick a hover state without re-deriving the color. The 600 step is the canonical "use this" value.

**Alternatives considered**
- Bright green `oklch(60% 0.18 145)` — rejected: too "success state" feeling, would conflict with the existing semantic `success` token.
- Linear's neon lime `oklch(95% 0.20 110)` — rejected: anti-civic; reads as engineering-tool branding.
- Bright purple à la Stripe `oklch(50% 0.20 290)` — rejected: too marketing-tech, wrong register for Polish civic compliance.
- Pure warm orange `oklch(70% 0.20 60)` — close to chosen, rejected for marginally lower contrast on critical surfaces.

### D2 — Shadow tokens are primary-tinted, not neutral grey

Two new shadows:
- `--shadow-card`: `0 1px 3px oklch(40% 0.08 233 / 8%), 0 1px 2px oklch(40% 0.08 233 / 4%)` — subtle, primary-tinted (faint blue cast).
- `--shadow-elevated`: `0 8px 24px oklch(40% 0.08 233 / 12%), 0 2px 8px oklch(40% 0.08 233 / 6%)` — deeper, layered.

Primary-tinted (not pure-grey) shadows are the Stripe / Linear / Mercury pattern — they bind shadows to brand identity at zero accessibility cost. In `forced-colors` mode the shadows are suppressed (per CSS spec); cards still have visible borders so the loss is purely decorative.

### D3 — Decorative hero orb is pure CSS, not SVG

The hero gradient orb is a 480 × 480 px `radial-gradient(circle at 30% 30%, oklch(75% 0.15 233 / 30%), oklch(75% 0.15 233 / 0%) 70%)` background applied to an `aria-hidden="true"` absolutely-positioned `<div>` behind the receipt card. No SVG. No image asset. No JS. The orb breathes via an 8 s `@keyframes lp-orb-breath { 0%,100% { transform: scale(1); } 50% { transform: scale(1.05); } }`.

This is the safest "image" pattern in 2026 web design — abstract decorative depth without committing to figurative artwork that could look amateurish in a student build.

**Alternatives considered**
- Custom SVG illustration (isometric document → check) — rejected: high effort, high risk of looking amateurish, requires design-engineer time.
- Background image (PNG / WebP) — rejected: image asset adds a network request and contradicts the "no decorative imagery" thread in the research bundle. Inline gradient is free.
- Multi-orb cluster — rejected: visually noisy. One orb, one focal point.

### D4 — Pain-card decorative numerals are typographic, not graphical

Each pain card has a large `01` / `02` / `03` glyph positioned `absolute top-4 right-6`, weight 900, ~80 px, color `accent` at 15% opacity. The numeral is `aria-hidden="true"`; screen-reader users get the actual ordered semantic via the surrounding `<ol>` (already present per the existing component).

This is the typographic-decoration pattern from Stripe / Mercury — visual interest from the existing type system, no added asset, no a11y cost.

### D5 — Inline monochrome line icons in trust cards

Four 32 × 32 inline SVG icons drawn as 2-px stroke, no fill, currentColor:
- `<ShieldLockIcon>` — for "Pełna anonimowość"
- `<GlobeStarsIcon>` — for "Dane przechowywane w UE"
- `<Stopwatch72Icon>` — for "Termin 72 godzin"
- `<UserXIcon>` — for "Bez zakładania konta"

Each icon is a small functional component in `frontend/src/shared/ui/icons/`. No icon library (Lucide / Heroicons / Phosphor). Hand-authored geometry that we own. Default stroke color is `currentColor`; the parent sets `text-primary-600`; on card hover the parent transitions to `text-accent-600` (200 ms).

**Alternatives considered**
- `lucide-react` — rejected: 1.4 MB peer dep; we use 4 icons, not 1400.
- Heroicons — same rejection.
- Pictograms-as-emoji — rejected: emoji rendering is OS-dependent and looks unprofessional in a civic context.

### D6 — Section background alternation creates page rhythm

Top-to-bottom backgrounds:

| Section | Surface | Why |
|---|---|---|
| Hero | gradient `primary-50 → bg-page` + orb | warm welcome, depth |
| Stat | `bg-page` | quiet anchor, lets the number do the work |
| Pain cards | `bg-primary-50` | tinted wash visually groups the three editorial cards |
| Self-assessment | `bg-page` | interactive surface stays neutral |
| Trust cards | `bg-page` | each card is `bg-elevated` (white) on `bg-page` (off-white) |
| Post-submit | `bg-sunken` | slightly recessed feel for a "happens-after" surface |
| How-it-works | `bg-primary-50` | matches pain cards visually (sibling explainer surfaces) |
| **DPO callout** | **`bg-primary-800`** | high-contrast dark band — the rhythm anchor |
| Secondary CTA | `bg-page` | back to light after the dark band |
| FAQ | `bg-page` | quiet close |
| Footer | `bg-sunken` | already the existing footer pattern |

The dark DPO band is the most opinionated decision. It creates a strong visual rhythm: light → tinted → light → tinted → light → recessed → tinted → **DARK** → light → light → recessed. The eye naturally rests at the dark band, which is exactly where we want the DPO secondary audience to find their entry point.

### D7 — Card-hover lift is 4 px Y translate + shadow upgrade

`.lp-hover-lift` is a single utility class:
```css
.lp-hover-lift {
  transition: transform var(--duration-base) var(--ease-out),
              box-shadow var(--duration-base) var(--ease-out);
}
.lp-hover-lift:hover { transform: translateY(-4px); box-shadow: var(--shadow-elevated); }
@media (prefers-reduced-motion: reduce) {
  .lp-hover-lift { transition: none; }
  .lp-hover-lift:hover { transform: none; }
}
```

4 px is the lower end of the perceivable range — enough to register as feedback, gentle enough to not feel jumpy. Applied to: trust cards, pain cards, FAQ summaries (the entire `<summary>` element).

### D8 — Hero H1 uses `text-display-2xl` (new size) at md: and above

New token: `text-display-2xl` = `clamp(2.8125rem, 2.4rem + 1.6vw, 4rem)` (45 px → 64 px), weight 900, line-height 1.1, letter-spacing -0.04em. The hero H1 is `text-display-xl md:text-display-2xl`. Below md:, the existing display-xl prevails — 64 px would crowd mobile viewports.

The weight axis is the secret weapon: Inter variable supports 100-900, and 900 with -0.04em letter-spacing reads "Stripe-quality typography" without changing any other token.

### D9 — Nowość badge uses accent fill with `text-on-brand` contrast guard

The Nowość badge background changes from `bg-primary-100` (today's cool tint) to `bg-accent-600`. Badge text remains `text-on-brand` (white) IF the contrast ≥ 4.5:1; otherwise it becomes `text-primary-950` (near-black). The implementer measures the actual contrast at apply time and picks whichever passes — this is a one-line decision after the OKLCH-to-sRGB conversion settles.

Per the contrast risk in the proposal: `oklch(60% 0.18 50)` is approximately `#c87a55` which yields ~4.8:1 against white — borderline AA, passes. If after measurement it sits below 4.5:1, the badge text switches to `text-primary-950` (black on coral, ≈ 7.5:1, AAA).

## Risks / Trade-offs

- **[D1 accent contrast]** Accent on white is 2.4:1 for text and 3:1 minimum for non-text. Token comment marks it "non-text accent" and the audit rejects any rendering of body text in accent color.
- **[D5 hand-authored SVG icons]** Hand-drawing 4 SVGs from scratch is risky for visual quality. Mitigation: keep them simple (geometric, 2 px stroke, no curves we can't get right in 20 lines of SVG path). The implementer references a permissively licensed icon set (Heroicons under MIT, Lucide under ISC) for the geometric form, but re-authors the paths in our own code so no asset is imported.
- **[D6 dark DPO band]** The dramatic light → dark → light transition is a strong design choice. If the academic panel finds it jarring, the fallback is to swap `bg-primary-800` → `bg-primary-100` (light blue tint). One CSS variable change. Documented in the audit checklist.
- **[D7 hover lift on touch devices]** Pure-hover styles don't apply on touch (iOS/Android). On those, cards never lift. Acceptable — touch users don't expect hover affordances. No `@media (hover: hover)` guard needed because the rule is opt-in via class.
- **[D8 64 px hero on tablet]** A 64 px H1 at the 1024 px viewport breakpoint may wrap awkwardly with the Polish headline "Zgłoś naruszenie ochrony danych osobowych" (~ 45 characters). Mitigation: the `clamp()` curve hits 64 px only at 1440 px+; at 1024 px the size resolves to ~52 px which the headline accommodates.
- **[Pain card numerals + tinted surface]** The decorative `01/02/03` at 15% accent opacity sits over `bg-primary-50`. Test that the numeral remains perceptible against the tinted background — increase to 20% opacity if not. Audit checklist verifies.
- **[Token sprawl]** Adding accent + shadow + display-2xl + lp-hover-lift class adds 4 new vocab items developers must learn. Mitigation: design-tokens.css comment block at the top of the new section explains each new token's intended use in one line.

## Migration Plan

1. **Tokens land first.** `design-tokens.css` + `tailwind.config.js` ship the new color + shadow + type tokens. No component changes yet — existing components keep rendering identically.
2. **Inline SVG icon components** land next, in `frontend/src/shared/ui/icons/`. Tests assert each icon renders an `<svg>` with the documented viewBox + the icon's signature path (no snapshot — explicit assertions).
3. **HomePage rewrite** (already mostly in place from `chore-landing-enhanced`) gets the new gradient hero, the orb, the H1 size bump, the section-background classes, and the lp-hover-lift class on cards.
4. **DPO callout component** is re-skinned (dark surface, white text, primary-200 link).
5. **HeroPreviewCard + PostSubmitNarrative receipt** get the elevated shadow + sit on top of the orb (hero only).
6. **PainCards** get the decorative numerals + lp-hover-lift.
7. **TrustCards** consume the new icons + lp-hover-lift.
8. **AppHeader Nowość badge** uses accent color.
9. **Tests run**: existing 342 + ~12 new visual-assertion tests = ~354.
10. **Manual accessibility audit** focuses on contrast pairs introduced by this change (accent on white, white on primary-800, primary-200 on primary-800).
11. **Visual smoke** in Chrome / Firefox / Safari. Compare to the prior landing screenshot in the user's session.

Rollback: single `git revert` restores the flat landing.

## Open Questions

- **OQ-1** — should the warm accent ALSO appear on the primary CTA fill (more visual punch) or stay decorative only? **Default**: stay decorative. Primary CTA remains `bg-primary-600` (the institutional blue). The accent appears around the CTA (Nowość badge nearby + hover halo on adjacent decorative element), never as the CTA fill. This preserves PRD-024 AAA contrast on the canonical action.
- **OQ-2** — DPO band background: `primary-800` (dark navy) or `primary-700` (slightly lighter)? **Default**: `primary-800`. The contrast on white text is so high (13.4:1) that AAA is comfortably exceeded; the deeper surface reads more institutional than a mid-blue.
- **OQ-3** — Should the orb breathe (8 s scale loop) or stay static? **Default**: breathe, PRM-gated. The motion is so subtle it reads as "alive" without registering as animation, in motion-aware browsers.
- **OQ-4** — Decorative pain-card numerals: `01 02 03` or `1 2 3`? **Default**: `01 02 03`. Zero-padding gives a digital-product feel (DevTools, Notion, Linear) and the typographic rhythm reads cleaner at the larger weight.
- **OQ-5** — How-it-works section also gets numerals? **Default**: yes, same treatment as pain cards but at slightly smaller scale (~60 px, not 80 px). Consistent visual language across the two numbered sections.
