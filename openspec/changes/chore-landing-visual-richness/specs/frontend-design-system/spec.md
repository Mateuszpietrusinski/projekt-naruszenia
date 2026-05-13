## ADDED Requirements

### Requirement: Design tokens include warm accent + primary-tinted shadows + display-2xl size

The token surface SHALL ship a new `--color-accent-{500,600,700}` 3-step micro-ramp in OKLCH at hue 50 (warm coral), exposed via `theme.extend.colors.accent.{500,600,700}` in `tailwind.config.js`. The token comment SHALL explicitly mark accent as "non-text decorative — minimum 3:1 against bg-page guaranteed; do NOT use as body text color."

The token surface SHALL ship two new shadow tokens `--shadow-card` and `--shadow-elevated`, both primary-tinted (faint blue cast via `oklch(40% 0.08 233 / X%)`), exposed under `theme.extend.boxShadow.{card,elevated}`.

The typography scale SHALL gain a 9th size `text-display-2xl` = `clamp(2.8125rem, 2.4rem + 1.6vw, 4rem)` (45 px → 64 px), default weight 900, line-height 1.1, letter-spacing -0.04em.

#### Scenario: Accent token resolves to the documented OKLCH color

`@PRD-024 @frontend`

- **WHEN** any element with `bg-accent-600` class is rendered
- **THEN** `getComputedStyle()` resolves the background-color to the OKLCH equivalent of `oklch(60% 0.18 50)` (≈ `#c87a55`) OR its browser-mapped sRGB representation
- **AND** the value is a non-empty resolved color string

#### Scenario: Shadow tokens are primary-tinted, not pure grey

`@PRD-024 @frontend`

- **WHEN** any element with `shadow-card` class is rendered
- **THEN** the resolved `box-shadow` string contains `oklch(` indicating OKLCH authorship
- **AND** the string includes hue value `233` (the primary hue)

#### Scenario: display-2xl renders larger than display-xl at desktop

`@PRD-024 @frontend`

- **WHEN** two elements with `text-display-xl` and `text-display-2xl` classes are rendered at viewport width 1440 px
- **THEN** the resolved `font-size` of `text-display-2xl` is strictly greater than `text-display-xl`
- **AND** the resolved `font-weight` of `text-display-2xl` is `900`

---

### Requirement: Hero section uses gradient background + decorative OKLCH orb

The hero `<section>` SHALL render with a `linear-gradient(180deg, var(--color-primary-50), var(--color-bg-page))` background. Behind the `<HeroPreviewCard>`, an absolutely-positioned `aria-hidden="true"` `<div>` SHALL render a `radial-gradient(circle at 30% 30%, oklch(75% 0.15 233 / 30%), oklch(75% 0.15 233 / 0%) 70%)` decorative orb at 480 × 480 px. The orb SHALL have an 8 s `lp-orb-breath` keyframe animation (scale 1.0 ↔ 1.05), suppressed under `@media (prefers-reduced-motion: reduce)`.

#### Scenario: Hero renders the linear gradient background

`@PRD-024 @frontend`

- **WHEN** the landing page hero `<section>` is rendered
- **THEN** the section's resolved `background-image` is a linear gradient
- **AND** the gradient stops resolve to `--color-primary-50` and `--color-bg-page`

#### Scenario: Decorative orb is aria-hidden and not in the accessibility tree

`@PRD-024 @frontend`

- **WHEN** the hero is rendered
- **THEN** an element matching the orb selector exists with `aria-hidden="true"`
- **AND** the orb element's resolved `background-image` is a radial-gradient

#### Scenario: Reduced-motion preference disables the orb breathing animation

`@PRD-024 @frontend`

- **WHEN** the user has `prefers-reduced-motion: reduce` active
- **AND** the landing page renders
- **THEN** the orb element's resolved `animation-name` is `none`

---

### Requirement: Section background alternation is enforced and includes a dark DPO band

The landing page sections SHALL render with the following background tokens in DOM order: hero (gradient), stat (`bg-page`), pain cards (`bg-primary-50`), self-assessment (`bg-page`), trust cards (`bg-page`), post-submit (`bg-sunken`), how-it-works (`bg-primary-50`), DPO callout (`bg-primary-800`, dark), secondary CTA (`bg-page`), FAQ (`bg-page`), footer (`bg-sunken`).

The DPO callout SHALL render its heading and body text in `text-on-brand` (white). The internal admin link SHALL render in `text-primary-200` with `underline` decoration, achieving a contrast ratio of at least 4.5:1 against `bg-primary-800`.

#### Scenario: DPO callout section uses bg-primary-800 with white text

`@PRD-024 @PRD-008 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the DPO callout section's resolved `background-color` equals `--color-primary-800`
- **AND** the heading's resolved `color` equals `--color-text-on-brand` (white)
- **AND** the contrast ratio between heading text and section background is at least 7:1 (AAA)

#### Scenario: Pain cards section sits on the tinted primary-50 surface

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the pain cards section's resolved `background-color` equals `--color-primary-50`

#### Scenario: Post-submit section sits on the sunken surface

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the post-submit section's resolved `background-color` equals `--color-bg-sunken`

---

### Requirement: Hero H1 renders at text-display-2xl on md: breakpoint and above

The hero H1 SHALL render with `text-display-xl` at viewports below 768 px and `text-display-2xl` at viewports ≥ 768 px. The H1 SHALL have weight 900 (font-extrabold not weight-only Tailwind name — actual computed weight `900`) and letter-spacing -0.04em at the larger breakpoint.

#### Scenario: Hero H1 grows to display-2xl size on desktop

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at viewport width 1280 px
- **THEN** the hero `<h1>` element's resolved `font-size` is at least 56 px
- **AND** the resolved `font-weight` is `900`

#### Scenario: Hero H1 stays at display-xl on mobile

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at viewport width 375 px
- **THEN** the hero `<h1>` element's resolved `font-size` is between 32 px and 45 px

---

### Requirement: Trust cards render monochrome line icons authored inline

Each of the trust-signal cards SHALL render exactly one inline `<svg>` icon as its leading visual. The icons are: `<ShieldLockIcon>` (anonimowość), `<GlobeStarsIcon>` (Dane w UE), `<Stopwatch72Icon>` (72 godzin), `<UserXIcon>` (Bez konta). Each icon component SHALL:

- Live in `frontend/src/shared/ui/icons/<Name>.tsx`.
- Render as a 32 × 32 SVG with `stroke="currentColor"`, `stroke-width="2"`, `fill="none"`.
- Accept a `className` prop forwarded to the root `<svg>`.
- Be `aria-hidden="true"` because the card heading is the accessible label.
- Be authored inline (no asset import, no icon library dependency).

#### Scenario: Each trust card renders its documented inline SVG icon

`@PRD-024 @frontend`

- **WHEN** the landing page trust-cards section is rendered
- **THEN** the first card contains exactly one `<svg>` element rendered by `<ShieldLockIcon>`
- **AND** the second card contains exactly one `<svg>` element rendered by `<GlobeStarsIcon>`
- **AND** the third card contains exactly one `<svg>` element rendered by `<Stopwatch72Icon>`
- **AND** each icon's `<svg>` has `aria-hidden="true"`
- **AND** each icon's `<svg>` resolves to a 32 × 32 viewBox

---

### Requirement: Pain cards render decorative typographic numerals

Each pain card SHALL render a decorative `01` / `02` / `03` numeral positioned absolute-top-right at approximately 80 px font-size, weight 900, `color: var(--color-accent-600)` at 15% opacity. The numeral element SHALL be `aria-hidden="true"`. The card's existing semantic order is preserved by the surrounding `<ol>` from prior changes.

#### Scenario: Each pain card renders an aria-hidden decorative numeral

`@PRD-024 @frontend`

- **WHEN** the pain cards section is rendered
- **THEN** the first card contains an element with text content `01` AND `aria-hidden="true"`
- **AND** the second card contains an element with text content `02` AND `aria-hidden="true"`
- **AND** the third card contains an element with text content `03` AND `aria-hidden="true"`
- **AND** each numeral element's resolved opacity is approximately 0.15

---

### Requirement: lp-hover-lift class adds 4 px translateY + shadow upgrade on hover, PRM-gated

A global `.lp-hover-lift` CSS class in `frontend/src/index.css` SHALL apply a 200 ms transition on `transform` and `box-shadow`, and on `:hover` translate the element 4 px up the Y axis AND swap `box-shadow` from `--shadow-card` to `--shadow-elevated`. Under `@media (prefers-reduced-motion: reduce)`, the transition AND the hover transform SHALL be neutralized. Applied to: trust cards, pain cards, FAQ `<summary>` elements.

#### Scenario: Card hover lifts the card 4 px in motion-allowed mode

`@PRD-024 @frontend`

- **WHEN** the user (without reduced-motion preference) hovers a trust card
- **THEN** the rendered `transform` includes `translateY(-4px)`
- **AND** the rendered `box-shadow` resolves to `--shadow-elevated`

#### Scenario: Reduced-motion neutralizes the hover lift

`@PRD-024 @frontend`

- **WHEN** the user has `prefers-reduced-motion: reduce` active
- **AND** hovers a trust card
- **THEN** the rendered `transform` does NOT include `translateY(-4px)`
- **AND** the resolved `transition-duration` is `1 ms` (matches the existing global reduced-motion override)

---

### Requirement: Nowość badge uses accent fill with verified contrast

The Nowość badge in `<AppHeader>` SHALL render with `background-color: var(--color-accent-600)`. The badge text SHALL render in whichever of `text-on-brand` or `text-primary-950` achieves at least 4.5:1 contrast against the accent fill. The decision SHALL be made by an automated contrast test in the existing AppHeader test file (not by visual eyeballing).

#### Scenario: Badge text color resolves contrast at runtime

`@PRD-024 @frontend`

- **WHEN** the `<AppHeader>` is rendered with the `nowoscBadge` prop
- **THEN** the badge element's resolved `background-color` equals `--color-accent-600`
- **AND** the badge element's resolved text color, when combined with the background, achieves at least 4.5:1 contrast (verified by the test using a shared contrast helper)

---

### Requirement: Hero preview card and post-submit receipt mock receive shadow-elevated

The `<HeroPreviewCard>` component SHALL render with `box-shadow: var(--shadow-elevated)`. The matching receipt mock inside `<PostSubmitNarrative>` SHALL render with the same shadow. The trust cards and pain cards SHALL render with `box-shadow: var(--shadow-card)` at rest.

#### Scenario: HeroPreviewCard uses the elevated shadow

`@PRD-024 @frontend`

- **WHEN** the landing page hero is rendered
- **THEN** the `<HeroPreviewCard>` root element's resolved `box-shadow` matches the `--shadow-elevated` value (parsed via comparing the box-shadow css string)
- **AND** the same is true of the receipt mock inside the post-submit section

#### Scenario: Trust cards use the lighter card shadow at rest

`@PRD-024 @frontend`

- **WHEN** the landing page trust-cards section is rendered
- **THEN** each trust card's resolved `box-shadow` (without hover) matches the `--shadow-card` value
