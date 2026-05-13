## ADDED Requirements

### Requirement: Hero right column renders a product preview card using real design-system components

The landing-page hero SHALL include a `<HeroPreviewCard>` in the right column at the `lg:` breakpoint and above. The card SHALL render the application's REAL `<StatusBadge>` and `<RiskLevelPill>` components, NOT a custom-styled mock. The card SHALL display a sample case identifier `AHE-2026-042`, a status badge with value `SUBMITTED`, a risk pill with value `HIGH`, a sample timestamp, and a sample IOD note. The card SHALL display a visually-rendered "PRZYKŁAD" watermark using `aria-hidden="true"` AND be wrapped in a `<figure>` whose `<figcaption>` reads "Przykład numeru sprawy — nie jest to prawdziwe zgłoszenie" for screen readers.

#### Scenario: Hero preview card renders the real StatusBadge component

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered at desktop width (≥1024 px)
- **THEN** the hero right column contains an element rendered by the `<StatusBadge>` component with the `status="SUBMITTED"` token resolution
- **AND** the rendered DOM does NOT include the raw string `SUBMITTED` exposed in user text (the badge translates to a Polish short label)
- **AND** the card contains a `<code>` element with the exact text `AHE-2026-042`

#### Scenario: Preview watermark is decorative and figcaption is the accessible truth

`@PRD-024 @frontend`

- **WHEN** the hero preview card is rendered
- **THEN** a visible "PRZYKŁAD" text overlay is marked `aria-hidden="true"`
- **AND** the surrounding `<figure>` has a `<figcaption>` containing the literal string "Przykład numeru sprawy — nie jest to prawdziwe zgłoszenie"
- **AND** the figcaption is positioned in the DOM such that a screen reader announces it before the badge/pill contents

---

### Requirement: Stat bar displays the UODO 2024 statistic with attribution and reduced-motion-aware counter

Immediately below the hero CTAs, the landing page SHALL render a stat bar containing the number `14 842` (formatted with Polish non-breaking space thousands separator), the caption "zgłoszeń naruszeń przyjęte przez UODO w 2024 r.", and an attribution link to `https://uodo.gov.pl/en/553/2063` with link text "źródło: Sprawozdanie roczne UODO 2024". When the stat enters the viewport, the displayed number SHALL animate from `0` to `14 842` over approximately 1500 milliseconds via `IntersectionObserver`. The animation SHALL fire at most once per page mount. Under `@media (prefers-reduced-motion: reduce)`, the final value `14 842` SHALL render immediately with no animation.

#### Scenario: Stat bar renders the final number when reduced-motion is preferred

`@PRD-024 @frontend`

- **WHEN** the visitor has `prefers-reduced-motion: reduce` active
- **AND** the landing page mounts
- **THEN** the stat bar renders the displayed value as `14 842` (with non-breaking space)
- **AND** no transition or animation is applied to the number element

#### Scenario: Source attribution link is present and points at UODO

`@PRD-001 @frontend`

- **WHEN** the stat bar is rendered
- **THEN** an `<a>` element with text containing "Sprawozdanie roczne UODO 2024" is present
- **AND** the link's `href` resolves to `https://uodo.gov.pl/en/553/2063`
- **AND** the link has `rel="noopener noreferrer"` and `target="_blank"`

---

### Requirement: Three editorial pain cards anchor-scroll to the corresponding deeper sections

The landing page SHALL render a `<PainCards>` section between the stat bar and the trust signals. The section SHALL contain exactly three cards in the documented order:

1. Heading "Boisz się, że to nie naruszenie?" — anchor target `#self-assessment`
2. Heading "Nie wiesz, które pola są obowiązkowe?" — anchor target `#how-it-works`
3. Heading "Co się stanie po wysłaniu?" — anchor target `#post-submit`

Each card SHALL include the question as an `<h3>`, a 2-sentence body in `<p>`, and an anchor link with arrow-suffixed text. Each card SHALL participate in the opacity-only stagger-fade animation (80 ms stagger). Anchor links SHALL trigger smooth scrolling to the target section.

#### Scenario: Three pain cards render in the documented order with anchor links

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the document contains exactly three pain cards
- **AND** the first card's heading text is "Boisz się, że to nie naruszenie?"
- **AND** the first card's anchor link's `href` resolves to `#self-assessment`
- **AND** the second card's heading text is "Nie wiesz, które pola są obowiązkowe?"
- **AND** the second card's anchor link's `href` resolves to `#how-it-works`
- **AND** the third card's heading text is "Co się stanie po wysłaniu?"
- **AND** the third card's anchor link's `href` resolves to `#post-submit`

---

### Requirement: Post-submit narrative section explains 4 steps after submission and shows a receipt mock

The landing page SHALL render a `<PostSubmitNarrative>` section with `id="post-submit"`. The section SHALL contain a heading "Co się stanie po wysłaniu?", an ordered list of 4 steps describing public_id generation, optional email confirmation, IOD intake, and decision notification, AND a static receipt card identical in structure to the hero `<HeroPreviewCard>` (same `<StatusBadge>` + `<RiskLevelPill>` components).

#### Scenario: Post-submit section renders four numbered steps

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the section with `id="post-submit"` contains exactly four `<li>` elements as numbered steps
- **AND** the first step's text contains the substring "AHE-"
- **AND** the third step's text contains the substring "IOD"
- **AND** the section includes a receipt card with a `<StatusBadge>` and a `<RiskLevelPill>`

---

### Requirement: DPO callout is a visible mid-page section, in addition to the existing header link

The landing page SHALL render a `<DpoCallout>` section between the post-submit narrative and the secondary CTA band. The section SHALL contain a heading "Jesteś IOD lub administratorem?", a 2-sentence body referencing Art. 33 ust. 5 RODO, and a link "Otwórz panel IOD →" with `href="/admin/login"`. The existing tiny "Panel IOD" link in `<AppHeader>` is unchanged — the new section ADDS a more discoverable surface; it does not REMOVE the header link.

#### Scenario: DPO callout renders with admin login link

`@PRD-001 @PRD-008 @frontend`

- **WHEN** the landing page is rendered
- **THEN** a `<DpoCallout>` section is present with the heading "Jesteś IOD lub administratorem?"
- **AND** the section contains an anchor element with text "Otwórz panel IOD" and `href="/admin/login"`
- **AND** the body text contains the substring "Art. 33 ust. 5"
- **AND** the existing header link "Panel IOD" → `/admin/login` is ALSO present in the document (both surfaces coexist)

---

### Requirement: FAQ section renders 6 Polish questions as native `<details>` accordion

The landing page SHALL render a `<LandingFaq>` section between the secondary CTA band and the footer. The section SHALL contain exactly 6 `<details>` elements, each with a `<summary>` containing the question and a body containing the answer. The questions and answers are documented in `docs/research/2026-ui-landing-blueprint.md` §FAQ. No JavaScript-driven accordion — native HTML `<details>` only.

#### Scenario: FAQ renders 6 native details elements

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the FAQ section contains exactly 6 `<details>` elements
- **AND** each `<details>` element has a `<summary>` child
- **AND** the first question's summary text is "Czy mogę zgłosić naruszenie anonimowo?"
- **AND** no `<details>` element has the `open` attribute set by default (all start collapsed)

#### Scenario: FAQ summary is keyboard-focusable and toggles on Enter

`@PRD-024 @frontend`

- **WHEN** the user tabs to a FAQ `<summary>` element and presses Enter
- **THEN** the corresponding `<details>` element gains the `open` attribute
- **AND** the answer body is exposed in the accessibility tree (no longer `aria-hidden`)
- **AND** the focus indicator on the summary uses the global `:focus-visible` rule

---

### Requirement: Opacity-only stagger-fade animation on cards, gated behind prefers-reduced-motion

The trust cards, pain cards, and explainer steps SHALL fade in from `opacity: 0` to `opacity: 1` over 600 ms on viewport entry, with 80 ms stagger between sibling cards within a section. The animation SHALL be defined in `frontend/src/index.css` as a single `.lp-stagger-fade` class using `animation-timeline: view()` with `animation-range: entry 0% entry 25%`. The animation SHALL NOT apply `transform`, `translate`, or `scale` — opacity only. Under `@media (prefers-reduced-motion: reduce)`, the rule SHALL collapse to `opacity: 1; animation: none;`.

#### Scenario: Stagger-fade uses opacity only, no transform

`@PRD-024 @frontend`

- **WHEN** the landing page renders without reduced-motion preference
- **AND** the `.lp-stagger-fade` keyframes are inspected via the resolved CSS
- **THEN** the `@keyframes lp-fade-in` rule contains an `opacity` declaration
- **AND** the `@keyframes lp-fade-in` rule does NOT contain `transform`, `translate`, `scale`, `rotate`, or `top`/`left`/`bottom`/`right` properties

#### Scenario: Reduced-motion override forces opacity to 1 without animation

`@PRD-024 @frontend`

- **WHEN** the user has `prefers-reduced-motion: reduce` active
- **AND** the landing page renders
- **THEN** every `.lp-stagger-fade` element's resolved `opacity` is `1`
- **AND** the resolved `animation-name` is `none`

---

### Requirement: View Transitions API drives `/` → `/report` navigation when supported

The primary CTA on the landing page (and the two outcome CTAs in `<SelfAssessment>`) SHALL navigate to `/report` via `document.startViewTransition(() => navigate('/report'))` when the API is available. When `'startViewTransition' in document` is falsy (Firefox + older browsers), the navigation SHALL proceed via the standard router `navigate('/report')` with no cross-fade and no JavaScript error.

#### Scenario: Browser without View Transitions API navigates without transition

`@PRD-001 @frontend`

- **WHEN** the test environment stubs `document.startViewTransition` to `undefined`
- **AND** the visitor clicks the primary CTA "Zgłoś naruszenie"
- **THEN** the router navigates to `/report`
- **AND** no JavaScript error is logged
- **AND** the test environment confirms `startViewTransition` was NOT invoked

#### Scenario: Browser with View Transitions API wraps the navigation

`@PRD-001 @frontend`

- **WHEN** the test environment stubs `document.startViewTransition` with a recorded mock
- **AND** the visitor clicks the primary CTA "Zgłoś naruszenie"
- **THEN** `document.startViewTransition` is invoked exactly once
- **AND** the callback passed to it triggers the router `navigate('/report')`

---

### Requirement: `<AppHeader>` accepts an optional nowoscBadge prop and renders it when provided

`<AppHeader>` SHALL accept an optional `nowoscBadge?: { text: string; href: string }` prop. When provided, the component SHALL render a pill-styled badge between the wordmark and the "Panel IOD" link with the badge text and link target from the prop. When the prop is absent or `undefined`, no badge SHALL be rendered. The landing page SHALL pass `{ text: "Nowość — Eksport UODO PDF dostępny", href: "#" }`. Other consumers (admin layouts, login pages) SHALL omit the prop.

#### Scenario: AppHeader renders the badge when prop is provided

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the header contains a badge with the text "Nowość — Eksport UODO PDF dostępny"
- **AND** the badge is an anchor element with `href="#"` (placeholder)
- **AND** the badge has a `data-todo="changelog"` attribute for future code-search

#### Scenario: AppHeader without the prop renders no badge

`@PRD-001 @frontend`

- **WHEN** the `<AdminLoginPage>` mounts `<AppHeader>` without passing the `nowoscBadge` prop
- **THEN** the rendered header contains no element with `data-todo="changelog"`
- **AND** the badge text "Nowość" does NOT appear in the document

---

### Requirement: Landing page section ordering is canonical

The landing page body SHALL render the following sections in this exact top-to-bottom order: hero (with `<HeroPreviewCard>` right column) → stat bar → pain cards → self-assessment → trust cards → post-submit narrative → how-it-works → DPO callout → secondary CTA band → FAQ. The `<AppFooter>` follows. A future change SHALL NOT reorder these sections without amending this requirement.

#### Scenario: Sections render in the documented order

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **AND** the test queries all `<section>` elements within `<main>` in DOM order
- **THEN** the first section is the hero
- **AND** the section at index 1 contains the UODO stat number `14 842`
- **AND** the section at index 2 contains exactly three pain cards
- **AND** the section at index 3 has `id="self-assessment"`
- **AND** the section at index 6 has `id="how-it-works"`
- **AND** the section at index 7 contains the DPO callout heading "Jesteś IOD lub administratorem?"

---

### Requirement: Footer includes a "Oparte na" line citing GDPR Art. 33 and UODO ZSI

`<AppFooter>` SHALL include a small muted text line "Oparte na: GDPR Art. 33 · UODO ZSI" between the project credit and the accessibility/GDPR placeholder links. The line SHALL render in `text-muted` color and `text-xs` size.

#### Scenario: Footer renders the regulatory-basis line

`@PRD-001 @frontend`

- **WHEN** the landing page is rendered
- **THEN** the footer contains an element with text content containing the substring "Oparte na: GDPR Art. 33"
- **AND** the same element contains the substring "UODO ZSI"
- **AND** the element's resolved color matches `text-muted` (`--color-text-muted`)
