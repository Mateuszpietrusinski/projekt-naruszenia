# 2026 Landing-Page Blueprint — Research

**Sources:** voltagent-biz:product-manager + voltagent-research:trend-analyst + voltagent-research:competitive-analyst, 2026-05-12
**Trigger:** The user described the first landing (`HomePage.tsx` post-`chore-frontend-design-system`) as "not what I had in mind" and asked for an eye-catching enhancement that respects the existing design tokens.
**Status:** Research only. Binding context for the upcoming `chore-landing-enhanced` change.

## The seven convergent moves (all three agents independently endorsed)

1. **Replace the hero blockquote with a product preview card** showing a mocked-up case-confirmation in the real design tokens (`AHE-2026-001 · Status: Zarejestrowane · Ryzyko: WYSOKIE · IOD: W trakcie oceny`). Mark with a faint "PRZYKŁAD" watermark. Product-as-hero pattern from Mercury / Linear / Vanta — signals "this is a real tool" not "this is a page about a tool."
2. **Anchor a real UODO statistic** below the hero CTA: `W 2024 r. UODO przyjął 14 842 zgłoszenia naruszeń` with attribution link to the UODO 2024 Annual Report. Non-rounded, third-party, verifiable — converts abstract regulatory context into a concrete proof point. Optional 0→14,842 counter animation on IntersectionObserver entry, gated behind `prefers-reduced-motion`.
3. **Self-assessment triage** (not a placeholder) — 3-question yes/no decision tree directly above or behind the secondary CTA. Inspired by the ICO pattern documented in `benchmarks.md`. Answers route to "Prawdopodobnie zgłosić" → `/report` or "Wewnętrznie udokumentuj" → still `/report` but framed as internal-only.
4. **"Co się stanie po wysłaniu?"** — a missing-from-current-landing section that closes the `benchmarks.md` anti-pattern #1 (`po wysłaniu cisza`). 4-step narrative + a static receipt mockup.
5. **Three editorial pain cards** as the structural rhythm anchor (Snyk pattern):
   - "Boisz się, że to nie naruszenie?" → links to self-assessment
   - "Nie wiesz, które pola są obowiązkowe?" → links to form preview / section map
   - "Co się stanie po wysłaniu?" → links to receipt narrative
6. **DPO callout** as a visible mid-page section, NOT a tiny header link. "Jesteś IOD?" → `/admin/login` with a 2-sentence rationale referencing GDPR Art. 33(5).
7. **Opacity-only stagger-in motion** on the trust cards and explainer steps (CSS `animation-timeline: view()`, 80ms stagger). Opacity only — no translate — so WCAG 2.1 AA compliant. Gated behind `@media (not (prefers-reduced-motion: reduce))`.

## Three additional discretionary moves

- **A**: bump h1 weight from `font-bold` (700) to `font-extrabold` (800) at `lg:` breakpoint + `tracking-tighter` (-0.04em).
- **B**: "Nowość: Eksport UODO PDF" badge next to the wordmark in `<AppHeader>`, linked to a future changelog.
- **C**: View Transitions API cross-fade on `/` → `/report` navigation.

## Closest single reference

**Mercury** (mercury.com). Same constraints (regulated, high-trust, form-driven product, sophisticated audience). Product-screenshot hero, named institutional partnerships, non-rounded specific numbers, zero gradients/characters/AI-era copy. Translate:
- Mercury's "FDIC 20x usual coverage" → our "14 842 zgłoszeń w 2024" + Art. 33 GDPR cite
- Mercury's product-screenshot hero → our case-confirmation mock with real StatusBadge + RiskLevelPill
- Mercury's named institutional partnerships (J.P. Morgan, Morgan Stanley) → AHE Łódź + UODO statutory basis

## Consensus bans (do NOT add)

- Cursor-following glow / Aceternity-style spotlight effects
- Fake "live users" / fake activity counters
- Diagonal SVG section dividers (peaked 2017-2019)
- Stock photography of diverse hands on keyboards
- 3D mascot characters
- Marquee logo strip (no real social proof exists for a student project)
- Customer testimonials
- "AI-era" positioning copy
- Newsletter signup, free trial, multi-CTA conversion funnel
- Live chat widget
- Modal-heavy onboarding overlays
- Animated dark gradient mesh

## Final Polish copy (canonical, hard-coded in JSX)

### Hero

- H1: `Zgłoś naruszenie ochrony danych osobowych`
- Lead: `Formularz zgodny z RODO Art. 33. Bez logowania, anonimowo, w 72 godziny.`
- Primary CTA: `Zgłoś naruszenie` → `/report`
- Secondary link: `lub sprawdź, czy to faktycznie naruszenie?` → scrolls to self-assessment section

### Stat bar (immediately below hero, before pain cards)

- Number: `14 842`
- Caption: `zgłoszenia naruszeń przyjęte przez UODO w 2024 r.`
- Source link: `źródło: Sprawozdanie roczne UODO 2024 ↗` → https://uodo.gov.pl/en/553/2063

### Three editorial pain cards

Each card: a heading-as-question + 2 sentences + an anchor link.

1. Heading: `Boisz się, że to nie naruszenie?` · Body: `Nie każde zdarzenie wymaga zgłoszenia do UODO. Sprawdź w 3 prostych krokach.` · Link: `Zobacz pytania kontrolne →` (anchors to self-assessment).
2. Heading: `Nie wiesz, które pola są obowiązkowe?` · Body: `Formularz prowadzi przez 10 sekcji (A-J) i pokazuje, co jest wymagane prawem.` · Link: `Zobacz strukturę formularza →` (anchors to "Jak działa zgłoszenie?").
3. Heading: `Co się stanie po wysłaniu?` · Body: `Otrzymasz numer sprawy, IOD przejmie ocenę ryzyka. Bez logowania, bez czekania w kolejce.` · Link: `Zobacz dalsze kroki →` (anchors to post-submit section).

### Self-assessment section

Heading: `Czy to naruszenie? Sprawdź w 3 krokach.`

Krok 1 — `Co się stało?` (multi-select checkboxes): `Nieautoryzowany dostęp do danych` · `Utrata lub zniszczenie danych` · `Zmiana lub modyfikacja danych` · `Przypadkowe ujawnienie danych` · `Kradzież urządzenia (laptop, nośnik)`.

Krok 2 — `Jakie dane?` (multi-select): `Imiona i nazwiska` · `Adresy e-mail lub telefony` · `Dane finansowe (numery kont, karty)` · `Dane zdrowotne` · `Dane dzieci (< 18 lat)` · `Inne`.

Krok 3 — `Czy dane były zaszyfrowane?` (single-select radio): `Tak, klucz jest bezpieczny` · `Nie, dostęp był możliwy` · `Nie wiem`.

Outcome — if (any K1 selected) AND (any K2 selected) AND (K3 ≠ "Tak, klucz jest bezpieczny"):
- Headline: `Prawdopodobnie powinieneś/naś zgłosić naruszenie do UODO.`
- Body: `Masz 72 godziny od momentu wykrycia naruszenia. Formularz prowadzi przez wszystkie wymagane pola.`
- CTA: `Otwórz formularz zgłoszeniowy →` linking to `/report`.

Outcome — else:
- Headline: `Może to nie być naruszenie wymagające zgłoszenia do UODO.`
- Body: `Ale jeśli chcesz to udokumentować wewnętrznie (Art. 33 ust. 5 RODO), możesz wypełnić formularz anonimowo — żaden e-mail ani UODO nie zostanie powiadomiony.`
- CTA: `Zgłoś wewnętrznie →` linking to `/report`.

### "Co się stanie po wysłaniu?" (4-step narrative + receipt mock)

Heading: `Co się stanie po wysłaniu?`

Steps (list):

1. `Otrzymasz numer sprawy (np. AHE-2026-042)` — `Zachowaj go. Pozwala śledzić status zgłoszenia bez logowania.`
2. `Jeśli się zidentyfikowałeś/aś, dostaniesz potwierdzenie e-mailem` — `E-mail zawiera numer sprawy i podsumowanie zgłoszenia. Nie wysyłamy żadnych innych wiadomości.`
3. `IOD przejmuje sprawę` — `Inspektor Ochrony Danych analizuje zgłoszenie, ocenia ryzyko i decyduje o zawiadomieniu UODO oraz osób poszkodowanych.`
4. `Otrzymasz informację o decyzji` — `Jeśli zgłosimy do UODO, poznasz numer referencyjny UODO.`

Receipt mock (visual element, NOT real data): card showing `AHE-2026-042` · `Status: Zarejestrowane` · `Otrzymano: 12.05.2026, 14:32 UTC` · `Ryzyko: WYSOKIE` · `IOD: W trakcie oceny` styled with the real `<StatusBadge>` + `<RiskLevelPill>` tokens.

### DPO callout

Heading: `Jesteś IOD lub administratorem?`
Body: `Zaloguj się do panelu, aby przeglądać zgłoszenia, prowadzić rejestr naruszeń (Art. 33 ust. 5 RODO) i eksportować raporty do UODO.`
CTA link: `Otwórz panel IOD →` linking to `/admin/login`.

### FAQ (6 questions)

1. `Czy mogę zgłosić naruszenie anonimowo?` → `Tak. Zaznacz "Zgłoś anonimowo" w sekcji B formularza. Nie zachowujemy Twoich danych kontaktowych ani adresu IP po wygaśnięciu okresu retencji.`
2. `Co to UODO i czy zawsze trzeba zgłaszać?` → `UODO to Urząd Ochrony Danych Osobowych — polski organ nadzorczy ds. RODO. Nie wszystkie naruszenia wymagają zgłoszenia (np. zaszyfrowane dane bez ujawnienia klucza). Formularz pomoże podjąć decyzję.`
3. `Czy mam 72 godziny od odkrycia czy od zdarzenia?` → `Od stwierdzenia naruszenia (discovery). Jeśli odkryłeś/aś naruszenie miesiąc po zdarzeniu, termin liczy się od momentu wykrycia.`
4. `Co jeśli przegapię 72 godziny?` → `Możesz zgłosić po 72h, ale musisz uzasadnić opóźnienie. Lepiej zgłosić późno niż wcale — formularz prowadzi przez uzasadnienie automatycznie.`
5. `Czy moje dane są bezpieczne?` → `Tak. Serwer i baza danych są w UE. Nie korzystamy z zewnętrznych usług śledzących ani CDN. Czcionki są hostowane lokalnie.`
6. `Jak eksportuję zgłoszenie do UODO?` → `Po wypełnieniu formularza IOD może wyeksportować raport jako PDF zgodny z UODO ZSI. Następnie loguje się na biznes.gov.pl i przesyła oficjalne zawiadomienie.`

### Footer (extension to current)

Add a small `Oparte na: GDPR Art. 33 · UODO ZSI` text line in muted color between the existing project credit and the accessibility/GDPR links. Optionally a 24px monochrome EU-flag icon (official 12-stars-on-blue SVG, monochrome rendering for forced-colors safety) adjacent to "Dane przechowywane w UE" if we want one institutional mark.

## Motion budget (research-bounded)

All gated behind `@media (not (prefers-reduced-motion: reduce))`:
- Hero h1: NONE on load
- Stat bar: counter `0 → 14 842` over 1.5s on IntersectionObserver entry; immediately final value if reduced-motion
- Pain cards: opacity 0→1, 80ms stagger between cards, no translate
- Trust cards: same pattern (opacity-only stagger)
- Self-assessment outcome panel: 200ms fade on choice change
- View Transitions API cross-fade on `/` → `/report` navigation
- NOTHING ELSE — no parallax, no cursor effects, no scroll-jacking

## Sources

- voltagent-biz:product-manager session 2026-05-12 (content blueprint, objection map, anti-content)
- voltagent-research:trend-analyst session 2026-05-12 (Mercury hero pattern, OKLCH section alternation, UODO 14842 statistic, scroll-driven CSS support state)
- voltagent-research:competitive-analyst session 2026-05-12 (Mercury / Snyk three-pain-cards / Okta pill nav / Wise transparent-before-commit / DeleteMe institutional badge array)
- [UODO — 2024 Annual Report](https://uodo.gov.pl/en/553/2063) (data point: 14 842 zgłoszeń)
- [Evil Martians — 100 devtool landing pages, 2025](https://evilmartians.com/chronicles/we-studied-100-devtool-landing-pages-here-is-what-actually-works-in-2025)
- [MDN — CSS scroll-driven animations](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Scroll-driven_animations)
- [Smashing Magazine — Introduction to CSS scroll-driven animations, Dec 2024](https://www.smashingmagazine.com/2024/12/introduction-css-scroll-driven-animations/)
- [Mercury — homepage](https://mercury.com/) (closest single reference)
- [Wise Business — homepage](https://wise.com/gb/business/) ("transparent before you commit" pattern)
- [Snyk — homepage](https://snyk.io/) (three-pain-cards editorial structure)
- [DeleteMe — homepage](https://joindeleteme.com/) (institutional badge array)
- [Okta — homepage](https://www.okta.com/) (pill nav pattern)
- Existing project research bundle: `2026-ui-trends.md`, `2026-ui-competitive.md`, `2026-ui-accessibility.md`
