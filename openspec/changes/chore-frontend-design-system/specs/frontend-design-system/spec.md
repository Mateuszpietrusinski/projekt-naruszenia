## ADDED Requirements

### Requirement: Design tokens published as OKLCH CSS custom properties under :root

The frontend SHALL publish a single canonical token surface at `frontend/src/shared/design-tokens.css` consumed via `:root` CSS custom properties. The token namespace SHALL cover: a 12-step `primary` tonal ramp authored in OKLCH at hue 233; a 12-step `neutral` tonal ramp authored in OKLCH at hue 250; four single-value semantic tokens (`success`, `warning`, `danger`, `info`); five surface tokens (`bg-page`, `bg-elevated`, `bg-sunken`, `border`, `border-strong`); four text tokens (`text-primary`, `text-secondary`, `text-muted`, `text-on-brand`). Every token value SHALL be authored in `oklch()` syntax; sRGB fallback hex SHALL appear only in commentary, not as the primary value. `tailwind.config.js` SHALL reference these tokens via `theme.extend.colors`.

#### Scenario: Tokens loaded as CSS custom properties on page boot

`@PRD-024 @frontend`

- **WHEN** the browser loads any page in the app and `getComputedStyle(document.documentElement)` is queried
- **THEN** the returned style object SHALL include non-empty values for every documented token name (`--color-primary-600`, `--color-neutral-900`, `--color-text-primary`, `--color-bg-page`, etc.)
- **AND** each value SHALL be either an `oklch()` string OR a resolved sRGB representation produced by the browser's OKLCH-to-sRGB conversion

#### Scenario: Primary CTA contrast against text-on-brand passes AAA

`@PRD-024 @frontend`

- **WHEN** the resolved value of `--color-primary-600` is layered with the resolved value of `--color-text-on-brand`
- **THEN** the WCAG 2.x contrast ratio SHALL be at least 7:1 (AAA)
- **AND** verified by a unit test that parses the resolved colours and runs the contrast formula

#### Scenario: Body text contrast against bg-page passes AAA

`@PRD-024 @frontend`

- **WHEN** `--color-text-primary` is layered with `--color-bg-page`
- **THEN** the WCAG 2.x contrast ratio SHALL be at least 7:1 (AAA)

#### Scenario: text-muted only passes AA for large text

`@PRD-024 @frontend`

- **WHEN** `--color-text-muted` is layered with `--color-bg-page`
- **THEN** the WCAG 2.x contrast ratio SHALL be at least 4.5:1 (AA)
- **AND** the design-tokens documentation explicitly marks this token as "large text only (≥18px or weight ≥600)"

---

### Requirement: Inter variable font self-hosted and loaded without third-party CDN

The frontend SHALL self-host the Inter variable font (v4.0 or later) as a static `.woff2` asset under `frontend/public/fonts/`. The font SHALL be loaded via a single `@font-face` declaration in `frontend/src/index.css` with `font-display: swap`. The build output SHALL NOT contain any network request to `fonts.googleapis.com`, `fonts.gstatic.com`, or any other third-party font host. The fallback stack SHALL be `Inter, "Noto Sans", system-ui, -apple-system, sans-serif`.

#### Scenario: No requests to Google Fonts on page load

`@PRD-024 @frontend`

- **WHEN** any page in the app loads in a browser with the network panel recording
- **THEN** the request list SHALL NOT include any host matching `*.googleapis.com` or `*.gstatic.com`
- **AND** the Inter font file SHALL be served from the same origin as the application

#### Scenario: Polish diacritics render correctly at every type-scale size

`@PRD-024 @frontend`

- **WHEN** Polish text containing `ą ć ę ł ń ó ś ź ż` is rendered at each of the 8 defined type sizes (text-xs, text-sm, text-base, text-lg, text-xl, text-2xl, text-3xl, text-display-xl)
- **THEN** the ogonek on `ą` and `ę` SHALL be rendered with correct angle and attachment
- **AND** the kreska on `ć`, `ń`, `ó`, `ś`, `ź` SHALL be fully distinct from the base letter
- **AND** the kropka on `ż` SHALL be fully visible

---

### Requirement: Typography scale is fluid via clamp() and anchored on Perfect-Fourth ratio

The frontend SHALL declare 8 named font sizes (`text-xs`, `text-sm`, `text-base`, `text-lg`, `text-xl`, `text-2xl`, `text-3xl`, `text-display-xl`) in `tailwind.config.js` `theme.extend.fontSize`. Each size SHALL be a `clamp(min, fluid-formula, max)` value spanning viewport widths from 375 px (mobile minimum) to 1440 px (desktop maximum). The progression between named sizes SHALL approximate a Perfect-Fourth (1.333) ratio. Minimum body text SHALL be 16 px; minimum legal/fine-print text SHALL be 12 px and SHALL only be used in the footer copyright line.

#### Scenario: text-base resolves to at least 16px on mobile

`@PRD-024 @frontend`

- **WHEN** the viewport width is 375 px and an element with `font-size: var(--font-size-base)` is rendered
- **THEN** the resolved `font-size` SHALL be at least 16 px

#### Scenario: text-display-xl resolves smoothly between min and max viewport

`@PRD-024 @frontend`

- **WHEN** the viewport is resized continuously from 375 px to 1440 px while an element with `font-size: var(--font-size-display-xl)` is rendered
- **THEN** the resolved `font-size` SHALL increase monotonically from 37.9 px (at 375 px viewport) to 50.5 px (at 1440 px viewport)

---

### Requirement: prefers-reduced-motion globally overrides all transitions and animations to 1 ms

The frontend SHALL include a global `@media (prefers-reduced-motion: reduce)` block in `frontend/src/index.css` that overrides `animation-duration`, `animation-iteration-count`, `transition-duration`, and `scroll-behavior` for `*`, `*::before`, and `*::after`. Individual components MUST NOT bypass this override.

#### Scenario: All transitions collapse under reduced-motion

`@PRD-024 @frontend`

- **WHEN** the user's OS-level reduce-motion preference is enabled
- **AND** any page in the app is loaded
- **THEN** every element's resolved `transition-duration` SHALL be `1 ms` (or `0s` if the element has no declared transition)
- **AND** every element's resolved `animation-duration` SHALL be `1 ms`
- **AND** `scroll-behavior` on the root SHALL be `auto`

---

### Requirement: Global :focus-visible rule meets WCAG SC 2.4.13 AAA geometry

The frontend SHALL include a global `:focus-visible` rule in `frontend/src/index.css` that applies a 2 px solid outline in `var(--color-primary-600)` with `outline-offset: 3px` and `border-radius: 2px` to every focusable element. Component-level focus styles MAY override the default ONLY to add a two-colour technique (white inner ring + dark outer ring) for elements rendered on coloured surfaces. The `:focus` pseudo-class SHALL NOT receive a visible outline (`:focus-visible` only), to suppress mouse-click focus rings.

#### Scenario: Tab-key navigation paints the AAA focus indicator on every interactive element

`@PRD-024 @frontend`

- **WHEN** the user navigates the landing page using only the Tab key
- **THEN** each focused element SHALL show a 2-px-thick outline in `--color-primary-600` with a 3-px offset from the element border
- **AND** the outline contrast against the surrounding surface SHALL be at least 3:1

#### Scenario: Mouse click does NOT paint a focus ring

`@PRD-024 @frontend`

- **WHEN** the user clicks an interactive element (button, link) with a mouse pointer
- **THEN** no focus outline SHALL be painted around the clicked element

---

### Requirement: Landing page replaces the placeholder and exposes the primary CTA to /report

The `/` route SHALL render a complete landing page at `frontend/src/pages/HomePage.tsx`. The page SHALL contain: a banner header (`<header role="banner">`) with the application wordmark and an admin entry link; a hero with an `<h1>` headline "Zgłoś naruszenie ochrony danych osobowych", a lead paragraph stating "Formularz zgodny z RODO Art. 33. Bez logowania, anonimowo, w 72 godziny.", a primary CTA button labelled "Zgłoś naruszenie" linking to `/report`, and a secondary placeholder link "sprawdź, czy to faktycznie naruszenie?"; a trust signals section with three (mobile) or four (desktop) cards covering anonymity, EU data residency, 72-hour deadline, and (desktop only) no-account-required; a "Jak działa zgłoszenie?" 3-step explainer; a secondary CTA band repeating the primary action; a footer (`<footer role="contentinfo">`) with project credit, accessibility-statement link, GDPR data-processing link, and a "wersja akademicka" disclaimer. The page SHALL NOT render the previous "aplikacja w fazie scaffoldingu" copy.

#### Scenario: Landing page renders the value-prop hero

`@PRD-001 @frontend`

- **WHEN** the visitor opens `/`
- **THEN** the document contains an `<h1>` whose text content matches "Zgłoś naruszenie ochrony danych osobowych"
- **AND** the document contains a primary CTA button or link whose text content matches "Zgłoś naruszenie" and whose `href` is `/report`
- **AND** the document does NOT contain the text "aplikacja w fazie scaffoldingu"

#### Scenario: Primary CTA meets AAA target size

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at 375 px viewport
- **THEN** the primary CTA button's rendered `height` SHALL be at least 44 CSS px
- **AND** the rendered `width` SHALL be at least 200 CSS px

#### Scenario: Trust cards render with semantic landmarks

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at desktop width (≥1024 px)
- **THEN** the document contains exactly four trust-signal cards visible in the trust section
- **AND** each card has a heading element and a body paragraph
- **AND** each card includes a single icon that is decorative (marked `aria-hidden="true"`)

#### Scenario: Trust cards collapse to three on mobile

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at 375 px viewport
- **THEN** exactly three trust-signal cards are visible in the trust section
- **AND** the fourth desktop-only card is removed from the accessibility tree (not merely visually hidden)

#### Scenario: Landing page has exactly one of each landmark role

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the document contains exactly one element with `role="banner"` (the `<header>`)
- **AND** exactly one element with `role="main"` (the `<main id="main-content">`)
- **AND** exactly one element with `role="contentinfo"` (the `<footer>`)

#### Scenario: Skip-to-main link is the first focusable element

`@PRD-024 @frontend`

- **WHEN** the landing page loads and the user presses Tab once
- **THEN** the focused element is a link whose text content matches "Przejdź do głównej treści"
- **AND** the link's `href` is `#main-content`
- **AND** activating the link moves focus to the `<main>` element

---

### Requirement: Landing page reflows cleanly at 320 px viewport with 400% zoom

The landing page SHALL satisfy WCAG SC 1.4.10 Reflow: no horizontal scrollbar appears, no content is clipped, when the viewport is set to 320 CSS px width with 400% zoom level. Trust cards SHALL stack vertically. The hero CTA SHALL remain a full-width button or constrained to the viewport with adequate padding.

#### Scenario: No horizontal scroll at 320px viewport

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at viewport width 320 CSS px with `zoom: 4`
- **THEN** the document's horizontal scrollbar SHALL NOT appear
- **AND** every visible block remains within the viewport's `clientWidth`

---

### Requirement: Forced-colors mode preserves CTA visibility and trust card borders

The landing page SHALL remain operable in Windows High Contrast Mode (`@media (forced-colors: active)`). The primary CTA SHALL retain a visible border via either an explicit `border: 1px solid ButtonText` or a `:focus-visible` outline that survives forced-colors substitution. Trust card borders SHALL remain visible via CSS `border` (not `box-shadow`). No information conveyed by background colour alone SHALL be lost.

#### Scenario: Primary CTA remains operable in forced-colors mode

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered with `forced-colors: active` simulated in Chrome DevTools
- **THEN** the primary CTA button is visibly bordered or outlined
- **AND** the CTA's label text remains visible
- **AND** the link role and target are unchanged

---

### Requirement: AppHeader and AppFooter shared components consumed by HomePage

The frontend SHALL ship two new components: `frontend/src/shared/ui/AppHeader.tsx` rendering the application banner, and `frontend/src/shared/ui/AppFooter.tsx` rendering the application footer. `HomePage.tsx` SHALL consume both. The existing `frontend/src/features/incident-form/` (the `/report` route) and `frontend/src/features/admin-*` (the `/admin*` routes) SHALL NOT consume these components in this change — they keep their current shells unchanged.

#### Scenario: HomePage renders AppHeader and AppFooter

`@PRD-024 @frontend`

- **WHEN** the landing page mounts at `/`
- **THEN** the rendered tree contains exactly one `<AppHeader>` element
- **AND** exactly one `<AppFooter>` element
- **AND** these components are NOT rendered by `IncidentFormPage` or any admin-feature page

#### Scenario: Footer exposes accessibility-statement and GDPR-processing links

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the footer contains a link whose text content matches "Oświadczenie o dostępności"
- **AND** a link whose text content matches "Informacja o przetwarzaniu danych"
- **AND** a paragraph containing the literal string "wersja akademicka"
