## ADDED Requirements

### Requirement: Design tokens adopt lovable's hue-233 teal-indigo + hue-50 coral OKLCH palette

The frontend SHALL adopt the OKLCH palette from `lovable-frontend/src/styles.css`. The token VALUES SHALL match lovable's `:root` block: `primary-700` ≈ `oklch(0.345 0.140 233)` is the canonical brand hue; `accent` ≈ `oklch(0.605 0.180 50)` is the warm coral accent; `success`, `warning`, `destructive` match lovable's single-value semantic tokens. The token NAMES in `frontend/src/shared/design-tokens.css` SHALL remain backward-compatible with the previous design-system change so the `Button`, `Field`, `StatusBadge`, `RiskLevelPill`, and admin-feature components continue to compile. New token names SHALL be added (not aliased): `--color-surface-tinted`, `--color-surface-sunken`, `--color-border-strong`, `--color-primary-50` through `--color-primary-900`, `--color-accent-coral`, `--shadow-civic-sm`, `--shadow-civic-md`, `--shadow-civic-lg`. Every new token SHALL be registered in `frontend/tailwind.config.js` `theme.extend.colors` or `theme.extend.boxShadow` and SHALL be reachable as a Tailwind utility (e.g. `bg-surface-tinted`, `shadow-civic-md`, `text-primary-700`).

#### Scenario: Lovable palette is reachable via :root custom properties

`@PRD-024 @frontend`

- **WHEN** the browser loads any page in the app
- **AND** `getComputedStyle(document.documentElement)` is queried
- **THEN** the returned style object contains a non-empty value for `--color-primary-700` matching `oklch(0.345 0.140 233)` (or its sRGB-mapped equivalent)
- **AND** the returned style object contains a non-empty value for `--color-accent-coral` matching `oklch(0.605 0.180 50)` (or its sRGB-mapped equivalent)

#### Scenario: New shadow tokens are exposed as Tailwind utilities

`@PRD-024 @frontend`

- **WHEN** an element with `className="shadow-civic-md"` is rendered
- **THEN** the element's resolved `box-shadow` is non-empty
- **AND** the resolved value matches the `--shadow-civic-md` token

#### Scenario: New surface tokens are exposed as Tailwind utilities

`@PRD-024 @frontend`

- **WHEN** an element with `className="bg-surface-tinted"` is rendered
- **THEN** the element's resolved `background-color` matches the `--color-surface-tinted` token

#### Scenario: Existing tokens (--color-primary-600, --color-text-primary, …) continue to resolve

`@PRD-024 @frontend`

- **WHEN** the browser loads any page in the app and `getComputedStyle(document.documentElement)` is queried
- **THEN** every previously-defined token name listed in `frontend/src/shared/design-tokens.css` (the names from the `chore-frontend-design-system` change) returns a non-empty value
- **AND** the components that import those names compile without referencing a deleted custom property

---

### Requirement: Decorative breathing-orb animation is CSS-only and reduced-motion-gated

The frontend SHALL include a `@keyframes breathe` declaration in `frontend/src/index.css` matching lovable's `styles.css`: 0% → translate(0,0) scale(1) opacity 0.55; 50% → translate(0,-8px) scale(1.04) opacity 0.75; 100% → 0% values. The `.orb-breathe` utility class SHALL run this animation for 8 s with `ease-in-out` and `infinite` iteration. The orb element on the landing page hero SHALL be marked `aria-hidden="true"` and SHALL use this class. Under `@media (prefers-reduced-motion: reduce)`, the class SHALL apply `animation: none !important` so the orb renders static.

#### Scenario: Breathing orb element is marked aria-hidden

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the document contains an element with `class` containing `orb-breathe`
- **AND** that element carries `aria-hidden="true"`
- **AND** that element is positioned behind the hero content (`z-index` below the hero text/CTA)

#### Scenario: Orb animation collapses under reduced-motion

`@PRD-024 @frontend`

- **WHEN** the user has `prefers-reduced-motion: reduce` active and the landing page is rendered
- **THEN** the resolved `animation-name` on the `.orb-breathe` element is `none` (or the computed `animation-duration` is `0s` / `1ms` after the global reduce-motion override is applied)

---

### Requirement: Landing page mounts the lovable 7-section layout in order

The `/` route SHALL render `frontend/src/pages/HomePage.tsx` as a shell that mounts seven sections in the documented order, replacing the previous landing layout. The order SHALL be: `Hero` → `TrustStrip` → `SelfAssessment` (with `id="samoocena"`) → `AfterSubmit` (with `id="po-wyslaniu"`) → `HowItWorks` (with `id="jak-to-dziala"`) → `DpoCallout` → `Faq` (with `id="faq"`). The shell SHALL also mount `<SkipToMain>`, `<AppHeader>`, and `<AppFooter>`. The previous landing-page section components (`HeroPreviewCard`, `StatCounter`, `PainCards`, `PostSubmitNarrative`, `LandingFaq`) SHALL be deleted from the codebase.

#### Scenario: Sections render in the documented order

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the document contains exactly seven distinct section elements inside `<main>`
- **AND** the first section is the hero (contains an `<h1>` and the breathing orb)
- **AND** the trust strip appears second
- **AND** the section with `id="samoocena"` appears third
- **AND** the section with `id="po-wyslaniu"` appears fourth
- **AND** the section with `id="jak-to-dziala"` appears fifth
- **AND** the DPO callout appears sixth
- **AND** the section with `id="faq"` appears seventh and last

#### Scenario: Previous landing components are removed from the codebase

`@PRD-024 @frontend`

- **WHEN** the source tree is searched
- **THEN** `frontend/src/pages/components/HeroPreviewCard.tsx` does NOT exist
- **AND** `frontend/src/pages/components/StatCounter.tsx` does NOT exist
- **AND** `frontend/src/pages/components/PainCards.tsx` does NOT exist
- **AND** `frontend/src/pages/components/PostSubmitNarrative.tsx` does NOT exist
- **AND** `frontend/src/pages/components/LandingFaq.tsx` does NOT exist
- **AND** the corresponding test files do NOT exist

---

### Requirement: Hero section renders the breathing orb, RODO badge, headline, lead, two CTAs, and a three-stat description list

The `<Hero>` section SHALL render: a decorative `<div aria-hidden>` with the breathing orb visual centered behind the hero content; a pill-shaped RODO compliance badge with the text "Zgodne z RODO Art. 33 i 34"; an `<h1>` with the text "Zgłoś naruszenie ochrony danych osobowych." (the word "danych" SHALL be preceded by a non-breaking space); a lead `<p>` referencing "Bezpłatne narzędzie dla małych organizacji" and the bolded "72 godzin"; a primary CTA `<Link to="/report">` with the text "Rozpocznij zgłoszenie" + a right-arrow icon, styled with `bg-primary`, `text-primary-foreground`, and `shadow-civic-md`; a secondary anchor link to `#samoocena` with the text "Sprawdź, czy to naruszenie"; a three-column `<dl>` block at the bottom of the hero with stats `Zgłoszeń w 2024 → 14 842 → do UODO`, `Termin zgłoszenia → 72 h → RODO Art. 33(1)`, `Konto / opłaty → brak → możesz pozostać anonimowy/a`. The stat numbers SHALL render with their final value on first paint (no animation).

#### Scenario: Hero headline contains the canonical Polish copy

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the document contains an `<h1>` whose text content matches "Zgłoś naruszenie ochrony danych osobowych." (with the non-breaking space between "ochrony" and "danych")

#### Scenario: Hero RODO badge is present

`@PRD-001 @frontend`

- **WHEN** the hero is rendered
- **THEN** the document contains a visible element with the text content "Zgodne z RODO Art. 33 i 34"
- **AND** that element is positioned above the `<h1>` in the rendered DOM

#### Scenario: Hero primary CTA routes to /report

`@PRD-001 @frontend`

- **WHEN** the hero is rendered
- **THEN** the document contains a `<a>` element whose accessible name matches "Rozpocznij zgłoszenie"
- **AND** that link's `href` resolves to `/report`
- **AND** the link element carries the Tailwind class `bg-primary`

#### Scenario: Hero secondary link scrolls to the self-assessment section

`@PRD-001 @frontend`

- **WHEN** the hero is rendered
- **THEN** the document contains a `<a>` element whose accessible name matches "Sprawdź, czy to naruszenie"
- **AND** that link's `href` is `#samoocena`

#### Scenario: Hero stats render final values on first paint

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered for the first time
- **THEN** the hero `<dl>` contains exactly three `<dt>`/`<dd>` pairs
- **AND** the first `<dd>` displays the literal text "14 842" (with Polish non-breaking space) on first paint, without animation
- **AND** the second `<dd>` displays "72 h" on first paint
- **AND** the third `<dd>` displays "brak" on first paint

---

### Requirement: AppHeader renders the UODOprep wordmark, shield glyph, and 5-item navigation

The `frontend/src/shared/ui/AppHeader.tsx` component SHALL render a sticky `<header role="banner">` with `backdrop-filter: saturate(1.4)`. The header SHALL contain: a brand `<Link to="/">` composed of an inline shield-with-checkmark SVG glyph on a `bg-primary` 32×32 px rounded background + the wordmark text "UODOprep" + (at `sm:` breakpoint and above) the subtitle "— zgłoszenia naruszeń"; a navigation list with five items in this order: `Strona główna` (Link to `/`), `Jak to działa` (Link to `/#jak-to-dziala`, hidden below `md:`), `FAQ` (Link to `/#faq`, hidden below `md:`), `Panel IOD` (Link to `/admin/login`, hidden below `sm:`), `Zgłoś naruszenie` (Link to `/report`, styled as a filled primary button with `bg-primary` + `shadow-civic-md`). The header SHALL NOT render any "Nowość" badge.

#### Scenario: AppHeader contains the UODOprep wordmark

`@PRD-024 @frontend`

- **WHEN** any route mounts and `<AppHeader>` renders
- **THEN** the header element contains the literal text "UODOprep"
- **AND** the header element contains an inline `<svg>` glyph with a shield path

#### Scenario: AppHeader contains all five navigation items

`@PRD-024 @frontend`

- **WHEN** the header is rendered at desktop width (≥1024 px)
- **THEN** the navigation contains exactly five `<a>` or `<Link>` elements with accessible names "Strona główna", "Jak to działa", "FAQ", "Panel IOD", "Zgłoś naruszenie"
- **AND** the "Zgłoś naruszenie" link's `href` is `/report`
- **AND** the "Panel IOD" link's `href` is `/admin/login`
- **AND** the "Jak to działa" link's `href` is `/#jak-to-dziala`

#### Scenario: AppHeader does NOT render the Nowość badge

`@PRD-024 @frontend`

- **WHEN** the header is rendered
- **THEN** the document does NOT contain any element with the text content matching "Nowość"
- **AND** the document does NOT contain any element with the attribute `data-todo="changelog"`

---

### Requirement: AppFooter renders the 3-column civic footer and bottom bar

The `frontend/src/shared/ui/AppFooter.tsx` component SHALL render a `<footer role="contentinfo">` with `border-t border-border bg-surface-sunken`. The footer SHALL contain: three columns at `md:` breakpoint and above (single column below), each ≈1/3 width: (1) brand column with the shield glyph + "UODOprep" wordmark + the paragraph "Warstwa przygotowawcza zgłoszeń naruszeń ochrony danych osobowych zgodnie z RODO Art. 33 i 34. Projekt dyplomowy, AHE Łódź."; (2) "Podstawa prawna" column with `<h4>` heading and a `<ul>` of three items (RODO Art. 33/34, Ustawa 10 maja 2018, Dz.U. 2019 poz. 848); (3) "Bezpieczeństwo" column with `<h4>` heading and a `<ul>` of three items (Dane wyłącznie w UE, Brak zewnętrznych skryptów śledzących, Czcionki samohostowane). A bottom bar separated by `border-t border-border` SHALL render: a left-aligned copyright "© {current year} UODOprep — projekt dyplomowy, AHE Łódź. Wszelkie prawa zastrzeżone." and a right-aligned label "WCAG 2.2 AA · Polska wersja językowa".

#### Scenario: Footer contains all three columns at desktop

`@PRD-024 @frontend`

- **WHEN** the footer is rendered at desktop width (≥768 px)
- **THEN** the footer contains exactly three column blocks
- **AND** the second column contains an `<h4>` whose text content is "Podstawa prawna"
- **AND** the third column contains an `<h4>` whose text content is "Bezpieczeństwo"

#### Scenario: Footer bottom bar contains copyright and WCAG line

`@PRD-024 @frontend`

- **WHEN** the footer is rendered
- **THEN** the document contains text matching the regex `© \d{4} UODOprep`
- **AND** the document contains the literal text "WCAG 2.2 AA · Polska wersja językowa"

---

### Requirement: Heading-weight scale uses extra-heavy weights tightened with negative letter-spacing

The frontend SHALL update the global `h1`, `h2`, `h3` rules in `frontend/src/index.css` to use the following declarations: `h1 { font-size: clamp(2.625rem, 4.4vw + 1rem, 4rem); line-height: 1.04; letter-spacing: -0.04em; font-weight: 900; }`, `h2 { font-size: clamp(1.875rem, 2.4vw + 1rem, 2.625rem); line-height: 1.1; letter-spacing: -0.025em; font-weight: 800; }`, `h3 { font-size: clamp(1.25rem, 0.8vw + 1rem, 1.5rem); line-height: 1.25; letter-spacing: -0.015em; font-weight: 700; }`. Polish diacritics SHALL remain legible at every weight (no clipping, no horizontal collision between adjacent strokes at typical viewport sizes).

#### Scenario: H1 weight is 900 at desktop viewport

`@PRD-024 @frontend`

- **WHEN** an `<h1>` is rendered in a 1440 px viewport
- **THEN** the resolved `font-weight` is `900`
- **AND** the resolved `letter-spacing` corresponds to `-0.04em` of the resolved `font-size`

#### Scenario: H2 weight is 800

`@PRD-024 @frontend`

- **WHEN** an `<h2>` is rendered
- **THEN** the resolved `font-weight` is `800`

#### Scenario: H3 weight is 700

`@PRD-024 @frontend`

- **WHEN** an `<h3>` is rendered
- **THEN** the resolved `font-weight` is `700`

---

### Requirement: TrustStrip section renders the four trust signals as a horizontal strip

The `<TrustStrip>` section SHALL render a row of four icon+label trust signals visible at `md:` breakpoint and above (2×2 grid below). The four signals SHALL be: shield icon + "Anonimowe zgłoszenie"; lock icon + "Dane w UE"; clock icon + "72-godzinny termin"; EU-flag icon + "Bez konta". Each label SHALL be wrapped in a `<span>` with `text-sm font-medium`. Each icon SHALL be marked `aria-hidden="true"`. The strip SHALL be visually separated from the hero above and the self-assessment below by `border-y` or generous vertical padding.

#### Scenario: Trust strip renders exactly four labelled items

`@PRD-024 @frontend`

- **WHEN** the trust strip is rendered at ≥768 px viewport
- **THEN** the section contains exactly four labelled items
- **AND** the labels are "Anonimowe zgłoszenie", "Dane w UE", "72-godzinny termin", "Bez konta"
- **AND** each item carries an inline SVG icon marked `aria-hidden="true"`

---

### Requirement: AfterSubmit section explains 4 steps and includes one receipt card

The `<AfterSubmit>` section SHALL render with `id="po-wyslaniu"`. The section SHALL contain: an `<h2>` heading matching "Co się stanie po wysłaniu zgłoszenia?"; an ordered list `<ol>` of exactly four steps (numbered visually 1-4) covering: (1) Otrzymujesz numer referencyjny w formacie AHE-RRRR-NNN; (2) IOD potwierdza odbiór w ciągu 24 godzin; (3) Klasyfikacja ryzyka i pogłębiona ocena w terminie 72 godzin; (4) Powiadomienie o decyzji oraz, jeśli wymagane, draft do UODO. Each step SHALL include a numbered indicator, a `<h3>` step title, and a 1-2-sentence body paragraph.

#### Scenario: AfterSubmit renders four numbered steps

`@PRD-001 @frontend`

- **WHEN** the after-submit section is rendered
- **THEN** the section contains an `<ol>` with exactly four `<li>` children
- **AND** the first step references "numer referencyjny" or "AHE-"
- **AND** the second step references "24 godzin" or "potwierdz"
- **AND** the third step references "72 godzin"
- **AND** the fourth step references "UODO"

---

### Requirement: HowItWorks section renders three numbered steps with anchor target

The `<HowItWorks>` section SHALL render with `id="jak-to-dziala"`. The section SHALL contain an `<h2>` heading matching "Jak to działa", plus exactly three step blocks (numbered 1-3) describing: (1) the form sections A-J, (2) the conditional validation + Zod schema mirror, (3) the AHE-RRRR-NNN public reference number and copy-to-clipboard confirmation.

#### Scenario: How-it-works section is reachable via anchor

`@PRD-001 @frontend`

- **WHEN** the landing page renders and the visitor navigates to `/#jak-to-dziala`
- **THEN** the section with `id="jak-to-dziala"` exists in the DOM
- **AND** the section contains an `<h2>` with the text "Jak to działa"
- **AND** the section contains exactly three numbered step blocks

---

### Requirement: DpoCallout section routes IOD users to the admin login

The `<DpoCallout>` section SHALL render a mid-page block addressed to IODs and controllers. The block SHALL contain: an `<h2>` matching "Jesteś Inspektorem Ochrony Danych?"; a 2-sentence body explaining that the panel is reserved for IODs and what they can do there; a primary CTA `<Link to="/admin/login">` with text "Otwórz panel IOD" + right-arrow icon, styled with `bg-primary` and `shadow-civic-md`. The block SHALL use a tinted surface (`bg-surface-tinted` or `bg-primary-50`) to distinguish it from the surrounding sections.

#### Scenario: DPO callout routes to /admin/login

`@PRD-001 @frontend`

- **WHEN** the DPO callout is rendered
- **THEN** the section contains a `<a>` whose accessible name matches "Otwórz panel IOD"
- **AND** that link's `href` resolves to `/admin/login`

---

### Requirement: Faq section uses native details/summary accordion with anchor target

The `<Faq>` section SHALL render with `id="faq"`. The section SHALL contain an `<h2>` heading matching "Najczęściej zadawane pytania", plus six native `<details class="faq">` elements with `<summary>` headings. Each `<details>` SHALL contain a question summary and a 1-3-paragraph body answering it. The `<summary>` SHALL render a rotating chevron via the `.chev` class (rotates 90° when `[open]`). The accordion SHALL function without JavaScript (no `useState`, no Radix Accordion).

#### Scenario: FAQ renders six native details elements

`@PRD-001 @frontend`

- **WHEN** the FAQ section is rendered
- **THEN** the section contains an `<h2>` matching "Najczęściej zadawane pytania"
- **AND** the section contains exactly six `<details>` elements with the class "faq"
- **AND** each `<details>` element has a `<summary>` child with non-empty text content

#### Scenario: FAQ details element opens on summary click

`@PRD-024 @frontend`

- **WHEN** the user clicks the first `<summary>` element
- **THEN** the parent `<details>` element gains the `open` attribute
- **AND** the body content of the first answer becomes visible

---

### Requirement: View Transitions API cross-fade is enabled via CSS @view-transition rule

The frontend SHALL include `@view-transition { navigation: auto; }` in `frontend/src/index.css` to opt every same-origin navigation into the native View Transitions API. The frontend SHALL also include the rule `::view-transition-old(root), ::view-transition-new(root) { animation-duration: 240ms; }` to constrain the fade duration. Under `@media (prefers-reduced-motion: reduce)`, the fade duration SHALL collapse to `0s` (covered by the global reduce-motion override). No JavaScript helper (`withViewTransition`, `navigateWithTransition`) SHALL be required; the existing `withViewTransition.ts` helper SHALL be deleted.

#### Scenario: View transition CSS rule is present

`@PRD-024 @frontend`

- **WHEN** the `frontend/src/index.css` file is inspected
- **THEN** the file contains the literal string `@view-transition` followed by `{ navigation: auto; }` (whitespace-flexible)
- **AND** the file contains a `::view-transition-old(root)` or `::view-transition-new(root)` rule with an `animation-duration` of `240ms`

#### Scenario: withViewTransition helper is deleted

`@PRD-024 @frontend`

- **WHEN** the source tree is searched
- **THEN** `frontend/src/shared/ui/withViewTransition.ts` does NOT exist
- **AND** no source file imports `navigateWithTransition` or `withViewTransition`

## REMOVED Requirements

### Requirement: Hero right column renders a product preview card using real design-system components

**Reason**: Replaced by lovable's hero design which uses a decorative breathing orb and a 3-stat `<dl>` block in place of the case-confirmation preview card. The mock card pattern is retired because lovable's hero is denser and visually stronger without it.

**Migration**: The `<HeroPreviewCard>` component and its tests are deleted. The `<StatusBadge>` and `<RiskLevelPill>` components remain available for the admin pages where they are functionally required.

---

### Requirement: Stat bar displays the UODO 2024 statistic with attribution and reduced-motion-aware counter

**Reason**: Replaced by the three-stat `<dl>` block embedded in the hero (lovable's pattern). The UODO 14 842 number is retained as the first stat; the IntersectionObserver counter animation is removed.

**Migration**: The `<StatCounter>` component and `useCountUp` hook are deleted. The number renders with its final value on first paint inside the hero `<dl>`. The attribution to UODO is moved to the hero stat's `<p class="mt-1 text-xs text-muted-foreground">` line (or to the FAQ as a footnote — implementer's discretion).

---

### Requirement: Three editorial pain cards anchor-scroll to the corresponding deeper sections

**Reason**: Replaced by lovable's `<TrustStrip>` (four trust signals) plus the secondary hero link to `#samoocena`. The pain-cards pattern is retired because the lovable structure delivers the same narrative routing with one horizontal strip instead of three vertical cards.

**Migration**: The `<PainCards>` component and its tests are deleted. Self-assessment is still reachable via the hero secondary link.

---

### Requirement: Post-submit narrative section explains 4 steps after submission and shows a receipt mock

**Reason**: Replaced by the new `<AfterSubmit>` section. The four-step narrative is preserved; the receipt mock is dropped because lovable's hero does not include one.

**Migration**: The `<PostSubmitNarrative>` component is deleted. The 4-step narrative content moves into the new `<AfterSubmit>` component under `frontend/src/pages/components/AfterSubmit.tsx`.

---

### Requirement: Nowość announcement badge in AppHeader

**Reason**: Lovable's `SiteHeader` does not include the "Nowość — Eksport UODO PDF dostępny" badge. The new visual register relies on the wordmark + RODO badge in the hero to convey freshness.

**Migration**: The `nowoscBadge` prop on `<AppHeader>` is removed. The `data-todo="changelog"` attribute and the contrast helper that backed the badge are deleted alongside.

## MODIFIED Requirements

### Requirement: Landing page replaces the placeholder and exposes the primary CTA to /report

The `/` route SHALL render a complete landing page at `frontend/src/pages/HomePage.tsx`. The page SHALL contain (in this fixed order, top to bottom): `<SkipToMain>`; `<AppHeader>`; `<main id="tresc">` containing `<Hero>`, `<TrustStrip>`, `<SelfAssessment>`, `<AfterSubmit>`, `<HowItWorks>`, `<DpoCallout>`, `<Faq>`; `<AppFooter>`. The hero SHALL include the breathing-orb decoration, the RODO compliance badge, the `<h1>` "Zgłoś naruszenie ochrony danych osobowych.", the lead paragraph, the primary CTA "Rozpocznij zgłoszenie" linking to `/report`, the secondary anchor link "Sprawdź, czy to naruszenie" linking to `#samoocena`, and the three-stat `<dl>`. The page SHALL NOT render the previous "aplikacja w fazie scaffoldingu" copy, the previous `<HeroPreviewCard>`, the previous `<PainCards>`, or any "Nowość" badge.

#### Scenario: Landing page renders the lovable hero copy

`@PRD-001 @frontend`

- **WHEN** the visitor opens `/`
- **THEN** the document contains an `<h1>` whose text content matches "Zgłoś naruszenie ochrony danych osobowych."
- **AND** the document contains a `<Link>` whose accessible name matches "Rozpocznij zgłoszenie" and whose `href` is `/report`
- **AND** the document does NOT contain the text "aplikacja w fazie scaffoldingu"
- **AND** the document does NOT contain any element whose text content matches "Nowość"

#### Scenario: Primary CTA meets AAA target size

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered at 375 px viewport
- **THEN** the primary CTA button's rendered `height` SHALL be at least 44 CSS px
- **AND** the rendered `width` SHALL be at least 200 CSS px

#### Scenario: Landing page has exactly one of each landmark role

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the document contains exactly one element with `role="banner"` (the `<AppHeader>`'s `<header>`)
- **AND** exactly one element with `role="main"` (the `<main id="tresc">`)
- **AND** exactly one element with `role="contentinfo"` (the `<AppFooter>`'s `<footer>`)

#### Scenario: Skip-to-main link is the first focusable element

`@PRD-024 @frontend`

- **WHEN** the landing page loads and the user presses Tab once
- **THEN** the focused element is a link whose text content matches "Przejdź do treści"
- **AND** the link's `href` is `#tresc`
- **AND** activating the link moves focus to the `<main>` element

---

### Requirement: AppHeader and AppFooter shared components consumed by every route

The frontend SHALL ship two components: `frontend/src/shared/ui/AppHeader.tsx` and `frontend/src/shared/ui/AppFooter.tsx`. Both components SHALL render on the routes `/`, `/report`, `/admin/login`, `/admin`, and `/admin/incidents/:public_id`. `AppHeader` SHALL render the UODOprep wordmark with shield glyph + the 5-item navigation. `AppFooter` SHALL render the 3-column civic footer + bottom bar. Both components SHALL accept no required props.

#### Scenario: Every public route renders AppHeader and AppFooter

`@PRD-024 @frontend`

- **WHEN** any of the routes `/`, `/report`, `/admin/login` mounts
- **THEN** the rendered tree contains exactly one `<AppHeader>` element
- **AND** exactly one `<AppFooter>` element

#### Scenario: Every protected admin route renders AppHeader and AppFooter

`@PRD-024 @frontend`

- **WHEN** an authenticated admin opens `/admin` or `/admin/incidents/<id>`
- **THEN** the rendered tree contains exactly one `<AppHeader>` element
- **AND** exactly one `<AppFooter>` element

#### Scenario: Footer exposes the WCAG and Polish-version labels

`@PRD-024 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the footer contains a text node matching "WCAG 2.2 AA · Polska wersja językowa"
- **AND** the footer contains a copyright text matching the regex `© \d{4} UODOprep`
