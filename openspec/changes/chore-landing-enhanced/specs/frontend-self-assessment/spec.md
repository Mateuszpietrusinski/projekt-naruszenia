## ADDED Requirements

### Requirement: Self-assessment is a client-side 3-question decision tree on the landing page

The landing page SHALL render a `<SelfAssessment>` section between the editorial pain cards and the trust signals. The section SHALL present three sequential questions with the following structure:

- **Krok 1 — "Co się stało?"** (multi-select checkbox group): five options covering breach event types (unauthorised access, loss/destruction, modification, accidental disclosure, device theft).
- **Krok 2 — "Jakie dane?"** (multi-select checkbox group): six options covering data category families (identification, contact, financial, health, children, other).
- **Krok 3 — "Czy dane były zaszyfrowane?"** (single-select radio): three options (`Tak, klucz jest bezpieczny`, `Nie, dostęp był możliwy`, `Nie wiem`).

The component SHALL store state locally via React `useState`. The component MUST NOT persist any state to `localStorage`, `sessionStorage`, the URL, or a backend call.

#### Scenario: Section renders the three-step structure with documented labels

`@PRD-001 @frontend`

- **WHEN** the visitor scrolls to or anchors directly to the `<SelfAssessment>` section
- **THEN** the section heading is "Czy to naruszenie? Sprawdź w 3 krokach."
- **AND** three fieldsets with legends "Krok 1 — Co się stało?", "Krok 2 — Jakie dane?", "Krok 3 — Czy dane były zaszyfrowane?" are present in DOM order
- **AND** Krok 1 contains exactly five checkbox inputs
- **AND** Krok 2 contains exactly six checkbox inputs
- **AND** Krok 3 contains exactly three radio inputs grouped under a shared `name` attribute

---

### Requirement: Outcome panel routes both branches to `/report` with appropriate framing

When the user has made at least one selection in EACH of the three steps, the component SHALL render an outcome panel BELOW the third step. The outcome resolves to one of two states:

- **Probable UODO notification** if (any K1 selected) AND (any K2 selected) AND (K3 ≠ "encrypted_safe"). Headline: "Prawdopodobnie powinieneś/naś zgłosić naruszenie do UODO." Body explains the 72-hour deadline. CTA: "Otwórz formularz zgłoszeniowy →" linking to `/report`.
- **Internal-only documentation** otherwise. Headline: "Może to nie być naruszenie wymagające zgłoszenia do UODO." Body explains the Art. 33(5) internal register obligation. CTA: "Zgłoś wewnętrznie →" linking to `/report`.

BOTH outcome panels SHALL include the disclaimer text "Wynik nie zastępuje opinii Inspektora Ochrony Danych — formularz jest jedynie wstępną wskazówką." in `text-secondary` color.

#### Scenario: K1+K2 selected with K3="encrypted_safe" surfaces the internal-only outcome

`@PRD-001 @frontend`

- **WHEN** the visitor selects "Nieautoryzowany dostęp do danych" in Krok 1, "Dane finansowe" in Krok 2, and "Tak, klucz jest bezpieczny" in Krok 3
- **THEN** the outcome panel displays the headline "Może to nie być naruszenie wymagające zgłoszenia do UODO."
- **AND** the panel renders a CTA button or link with the text "Zgłoś wewnętrznie" linking to `/report`

#### Scenario: K1+K2 selected with K3="exposed" surfaces the probable-notify outcome

`@PRD-001 @frontend`

- **WHEN** the visitor selects "Kradzież urządzenia" in Krok 1, "Dane zdrowotne" in Krok 2, and "Nie, dostęp był możliwy" in Krok 3
- **THEN** the outcome panel displays the headline "Prawdopodobnie powinieneś/naś zgłosić naruszenie do UODO."
- **AND** the panel renders a CTA button or link with the text "Otwórz formularz zgłoszeniowy" linking to `/report`
- **AND** the body text contains the string "72 godzin"

#### Scenario: Outcome panel always renders the IOD disclaimer

`@PRD-001 @frontend`

- **WHEN** any combination of selections renders an outcome panel
- **THEN** the panel contains the literal string "Wynik nie zastępuje opinii Inspektora Ochrony Danych"

#### Scenario: Incomplete selections suppress the outcome panel

`@PRD-001 @frontend`

- **WHEN** the visitor selects items in Krok 1 only (Krok 2 empty AND Krok 3 unselected)
- **THEN** no outcome panel is rendered
- **AND** the section does NOT show the disclaimer text

---

### Requirement: Self-assessment does NOT persist state across page reloads

The `<SelfAssessment>` component MUST NOT write to `localStorage`, `sessionStorage`, `IndexedDB`, `document.cookie`, or `window.history.state`. The component MUST NOT include the selection state in the URL via query string or hash fragment.

#### Scenario: Page reload clears all selections

`@PRD-027 @frontend`

- **WHEN** the visitor makes selections in all three steps and then reloads the page
- **THEN** the `<SelfAssessment>` section renders with zero checkboxes checked and no radio selected
- **AND** the outcome panel is not rendered
- **AND** `localStorage.length === 0` AND `sessionStorage.length === 0` immediately after reload (no auth surface present)

---

### Requirement: Outcome panel transitions respect prefers-reduced-motion

When the outcome panel appears or changes between the two branches, the appearance SHALL be a 200 ms opacity fade. Under `@media (prefers-reduced-motion: reduce)`, the panel SHALL appear instantaneously with no transition.

#### Scenario: Reduced-motion preference skips the fade transition

`@PRD-024 @frontend`

- **WHEN** the visitor has `prefers-reduced-motion: reduce` active
- **AND** completes the third step triggering an outcome panel
- **THEN** the panel renders at full opacity immediately
- **AND** the resolved `transition-duration` of the panel element is `1ms`
