# 2026 UI Accessibility — Research

**Source:** voltagent-biz:ux-researcher, 2026-05-11
**Audience:** Design phase team, UI designer for upcoming Polish GDPR breach-reporting app
**Scope:** Two surfaces — public Reporter form (`/report`) and Admin/DPO panel (`/admin`)
**Status:** Research only — no UI decisions made

---

## Personas in scope

- **Reporter** (one-time user, anonymous or identified): clinic receptionist, NGO accountant, school admin, or random employee who just discovered a breach. Probably stressed. Might be on mobile. Possibly older. Might be using assistive tech.
- **DPO / Administrator** (returning Polish small-org user): often a lawyer or accountant doing DPO as a side function, frequently 40-60 years old, reads a lot of forms, may use bifocals, may use keyboard heavily, expects compact data tables.

Both speak Polish (with diacritics ąćęłńóśźż). WCAG 2.1 AA on the public form (PRD-024).

---

## Question 1 — WCAG 2.2 AA → AAA delta worth pursuing

### Finding 1.1 — AAA contrast (7:1) warranted on Reporter form primary CTA and critical error text

The 4.5:1 AA ratio is the legal floor per PRD-024. EN 301 549 v3.2.1 does not mandate AAA for most public-sector. However, the Reporter persona is a one-time stressed user who may be on a bright mobile screen outdoors (clinic car park, school hallway). Research from WebAIM and Health Literacy Online: higher 7:1 ratio specifically when audience skews older or stressed, because contrast perception degrades under cognitive load.

**Recommendation:** AAA contrast on primary submit button, error message text, 72-hour countdown indicator. Secondary helper text stays at AA.

*Sources: WCAG 2.1 SC 1.4.6; WebAIM Contrast and Color Accessibility; Health Literacy Online font size guidance.*

### Finding 1.2 — AA target size (24×24) is the floor; public form CTAs reach AAA 44×44

WCAG 2.2 added SC 2.5.8 at AA (24×24 minimum), a significant improvement on WCAG 2.1 which had no minimum. But 24px is marginal for a mobile user with a shaking hand. MIT Touch Lab research (mean fingertip width 16-20mm) underlies Apple 44pt + Google 48dp minimums.

**For the Reporter mobile surface: 44×44 CSS px (AAA) for all primary actions.** For Admin panel data-table row actions, 24×24 AA is permissible where density is needed, provided spacing between targets ≥ 8px.

*Sources: WCAG 2.2 SC 2.5.5 (AAA) and SC 2.5.8 (AA); W3C Understanding 2.5.5; MIT Touch Lab via Deque University.*

### Finding 1.3 — Focus appearance: AA-to-AAA gap is primarily indicator area, not contrast

SC 2.4.11 (AA, new in 2.2): focus indicator encloses ≥2 CSS px thick perimeter with 3:1 contrast against unfocused state.
SC 2.4.13 (AAA): indicator area at least as large as the full perimeter of the focused component.

Practical gap on a 200px-wide text input is small. **Both surfaces should implement to 2.4.13 AAA geometry** as a near-zero additional effort — the CSS required is effectively identical. The contrast ratio is 3:1 in both levels; the AAA jump is size.

*Sources: W3C Understanding SC 2.4.13; AllAccessible blog implementation guide; Sara Soueidan focus indicator design guide.*

---

## Question 2 — Focus indicator patterns for 2026

### Finding 2.1 — "Solid outline + offset" is the canonical choice for light-background forms

2-3px solid outline in a high-contrast color (e.g. `#0066cc` on white = 7.4:1) with `outline-offset: 3px`. Creates visible separation from element border, satisfies 2.4.11 geometry, no JavaScript.

GOV.UK Design System uses yellow outline (`#ffdd00`) + black 3px inner shadow — guarantees contrast regardless of background, because at least one of the two colors always contrasts against any background.

*Sources: Sara Soueidan focus indicator guide; WCAG C40 technique; GOV.UK Design System.*

### Finding 2.2 — "Double-ring" / two-color technique solves universal contrast for Admin panel's varied backgrounds

Admin panel has status badges (colored cells), dark toolbar areas, white card surfaces — multiple background colors in one viewport. A double-ring focus indicator (e.g. white 2px inner ring + black 3px outer ring, OR bright outer outline + dark `box-shadow` inset) guarantees ≥3:1 against any background. W3C explicitly names this as CSS technique C40.

Reads as "modern 2026" because it's used in Radix UI, Chakra UI, Material Design 3.

*Sources: W3C CSS Technique C40; W3C Understanding 2.4.13; medienbaecker.com focus outlines article.*

### Finding 2.3 — "Offset shadow" pattern preferred for inputs/controls that already have a visible border

For bordered text inputs — the majority of the Reporter form — a drop-shadow focus ring (`box-shadow: 0 0 0 3px #005fcc`) avoids visual doubling when `outline` layers on top of a border. Used by NHS Digital design system (similarly stressed/diverse population).

**Critical:** `box-shadow` does NOT appear in Windows High Contrast Mode. Fallback `outline: 3px solid transparent` must coexist (the transparent outline becomes visible in WHCM via forced colors).

*Sources: Sara Soueidan focus indicator guide; W3C Understanding 2.4.11; NHS Digital Design System.*

### Finding 2.4 — `:focus-visible` must be used instead of `:focus`, but with `:focus` fallback for Safari < 15.4

Modern `:focus-visible` applies focus styling only when browser heuristics determine keyboard navigation. Prevents visual noise on mouse click. However, SC 2.4.7 (AA) requires focus visible for all interactive components receiving keyboard focus regardless of input modality — safer practice for public-sector form: retain `:focus-visible` with meaningful style + supplement with `:focus` fallback for older browsers.

*Sources: web.dev Focus and Keyboard Operability; WCAG SC 2.4.7; W3C Understanding 2.4.13; TestParty 2025 WCAG 2.4.7 guide.*

---

## Question 3 — Older-user-friendly Admin panel patterns

### Finding 3.1 — Minimum effective body text for 40-60 DPO is 16px; audit timeline + status fields warrant 18px

Health Literacy Online recommends 19px where age-related vision changes are expected. WebAIM + Section508.gov: minimum 16px body with 1.5 line-height for extended reading.

**For Admin audit timeline** (DPO reads in sequence under time pressure): **18px body with 1.6 line-height** is the evidence-backed floor. Labels in compact data tables may descend to 14px only when user can zoom without breaking layout (WCAG SC 1.4.4).

*Sources: Health Literacy Online; Section508.gov typography guidance; WebAIM Typefaces and Fonts; WCAG SC 1.4.4.*

### Finding 3.2 — Compact tables for Admin list, comfortable forms for detail view

Cognitive task differs by surface. **List view** requires rapid scanning across rows — compact row height (40-44px), tight padding, information density. **Detail view** requires comfortable padding (≥12-16px vertical between fields), larger text, grouped sections.

Mixing densities in a single view (e.g. compact table row expanding into a dense form) creates the bifocal user's primary pain: repeated focal-length switching.

**Recommendation:** hard separation between list view and detail view, NOT inline expansion.

*Sources: PatternFly wizard vs progressive form research; NN/G cognitive load articles; Microsoft typography guidance for aging users.*

### Finding 3.3 — Color blindness affects ~8% of male users; status badges must encode state with shape OR text, not color alone

DPO population skews professionals over 40; deuteranomaly (red-green deficiency, 2.32% overall, much higher in males) concentrates here. A six-status workflow (SUBMITTED, IN_REVIEW, PENDING_INFO, ESCALATED_UODO, CLOSED_NO_BREACH, CLOSED_RESOLVED) implemented purely in color will fail for a meaningful minority.

Each status badge must carry: (1) text label, (2) distinct icon or shape, (3) color as additive reinforcement. Red and green must never be the sole differentiator between two active states. Use direct text labels rather than color-coded legends wherever the cell allows.

*Sources: PubMed Worldwide prevalence of red-green color deficiency (Birch 2012); Clauswilke Fundamentals of Data Visualization; WCAG SC 1.4.1.*

### Finding 3.4 — Tablet touch targets for Admin users must be 44×44 CSS px for primary actions

UODO inspectors + Polish DPOs in "side function" roles commonly access internal tools on tablets (iPads, Android tablets). 44×44 CSS px on iPad ≈ 8.25mm physical tap area — near the lower boundary of reliable tap accuracy for users with minor motor changes associated with aging. Status change buttons, note-add triggers, export buttons must meet AAA 44×44 on Admin panel, not merely AA 24×24.

*Sources: W3C Understanding SC 2.5.5; SC 2.5.8; Deque University Target Size documentation.*

---

## Question 4 — Stressed-reporter form patterns

### Finding 4.1 — Wizard with persistent section navigator reduces cognitive load on high-stakes forms

ICO's 30-minute-without-save form is the anti-pattern baseline. NN/G progressive disclosure research + PatternFly form comparison study: multi-step wizards reduce perceived task difficulty IF users can see how many steps remain AND navigate backwards. "Staged disclosure" (wizard) outperforms "progressive disclosure" (scroll) when form has ≥9 distinct sections + conditional logic — exactly the A-through-J structure.

**A persistent step indicator (numbered, named sections, current position) must be visible throughout.** Hiding the section list behind a hamburger menu on mobile reintroduces the cognitive burden it was meant to remove.

*Sources: NN/G Progressive Disclosure; PatternFly wizard study; LogRocket progressive disclosure analysis.*

### Finding 4.2 — Validation on blur + submit-time sweep; onChange validation increases errors for stressed users

Baymard Institute inline form validation research + UX Movement premature validation research: onChange (real-time per-keystroke) validation causes users to switch between form-filling and error-correcting mental modes repeatedly. For stressed users whose working memory is already taxed, mode-switching measurably increases errors and form abandonment.

**Evidence-backed pattern:** validate on blur (when user leaves field), show error inline below the field with ARIA `aria-describedby` linkage, full sweep on submit. The 72-hour contextual warning (notification_delay_reason trigger) appears as non-blocking inline notice, NOT a blocking modal.

*Sources: Baymard Institute inline form validation study; UX Movement onChange research; NN/G 10 Design Guidelines for Reporting Errors in Forms.*

### Finding 4.3 — Trust signals most effective immediately adjacent to data collection point, not in header

Stanford Web Credibility Research: generic badges in headers reduce trust up to 12% in some conditions. For the Reporter form: GDPR consent clause (Section J) is the primary trust-building moment, but several preceding fields collect sensitive organisational data (NIP, REGON, DPO email).

Placing a short contextual trust statement — "Dane są przetwarzane wyłącznie w ramach rejestru naruszeń art. 33 ust. 5 RODO. Nie są udostępniane poza organizację." — adjacent to Section C (Organisation) and Section F (Data categories) is more effective than a single consent block at the end.

The consent checkbox must display the full legal clause text, not a link to it, per GDPR Art. 6 and the CNIL pattern.

*Sources: Stanford Web Credibility Research; UserTesting GDPR UX Best Practices; Medium Privacy-First UX.*

### Finding 4.4 — public_id confirmation screen is the highest-value trust moment

The benchmarks.md anti-pattern — "no status feedback after submission" — is the exact failure of UODO/ZSI and ICO portals. The post-submission screen must:

- Display the public_id (AHE-YYYY-NNN) in large, high-contrast format with copy button.
- Explain what happens next and in what timeframe.
- For identified reporters: confirm email confirmation has been sent.

Removing or minimising this screen (e.g. redirecting immediately) destroys post-completion trust and generates repeat submissions, which rate-limiting (PRD-017) will then reject, further stressing the user.

*Sources: benchmarks.md anti-pattern #1; NN/G minimize cognitive load; LogRocket UX form validation.*

---

## Question 5 — Polish accessibility specifics

### Finding 5.1 — EN 301 549 v3.2.1 is the operative 2026 standard; normatively references WCAG 2.1 AA in full

EU Web Accessibility Directive (Directive 2016/2102) implemented in Poland via Ustawa z dnia 4 kwietnia 2019 r. o dostępności cyfrowej (Dz.U. 2019 poz. 848). Required EN 301 549 compliance by September 2020 for new public-sector sites. EAA (June 28, 2025) extends to broader private sector.

As a student project for single-organisation deployment, PRD-024 sets WCAG 2.1 AA — both legal minimum for analogous systems and reasonable bar for the DPO/reporter context. EN 301 549 adds no accessibility requirements beyond WCAG 2.1 AA for web content; its additional clauses address hardware/software/documentation.

*Sources: EU Directive 2016/2102; Dz.U. 2019 poz. 848; EN 301 549 v3.2.1 (ETSI); EAA frompolandwithdev.com overview.*

### Finding 5.2 — Several common system fonts render Polish diacritics poorly; safe stack for Polish web UIs defined

Microsoft Learn character design standards + Typoteka.pl Polish type history archive: the **ogonek** (ą, ę) is the most commonly misdesigned diacritic in Latin-extended fonts. Problem cases include:
- Older Georgia versions (ogonek angle wrong)
- Palatino Linotype on Windows 7/8 (ogonek detached)
- Many condensed system fonts where **kreska** (acute: ć, ń, ó, ś, ź) appears truncated at small sizes

**Safe stack for form body text:** `Inter, 'Noto Sans', system-ui, -apple-system, sans-serif`. Inter specifically designed with Central European diacritics in mind. Noto Sans = complete Polish Unicode coverage as fallback.

Avoid Georgia and Palatino for form body. Acceptable for decorative headings at large sizes where artifacts less visible.

*Sources: Microsoft Learn Character Design Standards: Diacritics; Typoteka.pl history; LocalFonts.eu diacritics; FontAdvice.com Polish fonts.*

### Finding 5.3 — Windows AltGr key for Polish diacritics conflicts with JS keyboard shortcut handling; use `getModifierState("AltGraph")`

On standard Polish Windows layout, diacritics entered via Right-Alt (AltGr) + base letter: AltGr+a = ą, AltGr+e = ę, AltGr+l = ł, etc. Mozilla Firefox bug #1596916: `KeyboardEvent.altKey` and `KeyboardEvent.ctrlKey` BOTH return `true` when AltGr pressed (AltGr is implemented as Ctrl+Alt on Windows).

Any handler testing `event.ctrlKey && event.key === 'a'` will fire on the Polish user's attempt to type `ą`. Affects modal shortcuts, custom keyboard nav, React `onKeyDown` handlers.

**Correct pattern:** `event.getModifierState("AltGraph")`. Since the form is Polish-primary (NFR-004), every keyboard handler must either avoid Ctrl+letter shortcuts entirely OR use `getModifierState("AltGraph")` to exclude AltGr input from shortcut matching.

*Sources: Mozilla Bugzilla #1596916; W3C UI Events spec; WebAIM Keyboard Accessibility.*

### Finding 5.4 — Polish ustawa dostępności wymaga "oświadczenie o dostępności"; GDPR consent placement creates secondary UX obligation

Under 2019 Polish Digital Accessibility Act (Article 7 transposition of 2016/2102), covered entities must publish accessibility statement + provide feedback mechanism for reporting barriers. While this project is not strictly a public-sector entity, the DPO of any Polish deploying organisation should treat the accessibility statement as best practice.

More immediate: the GDPR consent text in Section J is legally mandated display (PRD-022) but must not create an accessibility barrier itself. Full-clause legal text must be:
- 60-70 characters per line
- 16px minimum
- Adequate contrast
- Checkbox separately focusable from label text — keyboard users must Tab to the checkbox without reading the entire clause each time

*Sources: Dz.U. 2019 poz. 848; EU Directive 2016/2102 Art. 7; WCAG SC 1.3.1 and 2.1.1.*

---

## Five accessibility decisions this project must make before any UI work starts

1. **AAA contrast on Reporter form primary CTA: yes or no?** Recommendation: yes (7:1) for submit button and error text. Must be resolved before color palette is defined — background color cascades into every other contrast decision.

2. **Which system font stack? Self-host or system stack?** Self-hosting Inter requires build-step + GDPR-compatible font CDN decision (Google Fonts not GDPR-compliant without proxy). Blocks all typography work.

3. **Two-color (double-ring) focus indicator or offset-outline pattern?** Different CSS architectures, interact with component library selection. Must be decided before first Admin component is built.

4. **Will keyboard shortcut handlers exist (e.g. Ctrl+S save draft, Escape close modal)?** If yes, every shortcut must be audited against AltGr/Polish keyboard conflict (Finding 5.3). Gates the React keyboard event architecture.

5. **Wizard navigation on mobile: section list always visible or collapsed to step counter?** Always-visible costs screen real estate; collapsed requires clear tap target + label. Determines mobile viewport layout contract before any component work.

---

## Two specific dark patterns to avoid

### Dark Pattern 1 — Pre-emptive error highlighting on required fields before user interaction

Showing all empty required fields as red on initial page load (or after the user lands on a section) is technically "helpful" but psychologically hostile for the Reporter persona. A stressed user arriving under time pressure and emotional strain will read a screen full of red as confirmation that the form is broken or that they have already failed.

Documented in Jessica Enders' "Designing UX: Forms" research + Baymard Institute inline validation study as causing abandonment rate spikes.

**Pattern:** Required fields clearly marked (asterisk + legend) ONLY. Error states appear AFTER user has attempted to interact with a field or has triggered submission.

### Dark Pattern 2 — GDPR consent checkbox pre-checked or consent text buried behind "show more"

GDPR Art. 7 PROHIBITS pre-checked consent boxes — this is a legal violation, not merely a dark pattern. 2019 Polish Digital Accessibility Act and UODO enforcement guidance both confirm.

Adjacent dark pattern: burying full clause text behind an expandable accordion and showing only a short summary with the checkbox — technically meets the letter of GDPR (text is "available") but is the primary mechanism by which meaningful consent is bypassed.

Since this form collects organisational breach data and reporter personal data under Art. 6(1)(a): consent clause must be displayed in full and in readable format as specified in PRD-022, NOT collapsed behind a progressive disclosure element.

---

## Sources

- [WCAG 2.2 Understanding SC 2.4.13 Focus Appearance](https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html)
- [WCAG 2.2 Understanding SC 2.5.5 Target Size Enhanced](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html)
- [WCAG 2.2 Understanding SC 2.5.8 Target Size Minimum](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- [WebAIM: Contrast and Color Accessibility](https://webaim.org/articles/contrast/)
- [Sara Soueidan: Accessible focus indicators](https://www.sarasoueidan.com/blog/focus-indicators/)
- [W3C CSS Technique C40: Two-color focus indicator](https://www.w3.org/WAI/WCAG21/Techniques/css/C40)
- [NN/G: Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- [NN/G: Minimize Cognitive Load](https://www.nngroup.com/articles/minimize-cognitive-load/)
- [NN/G: 10 Design Guidelines for Reporting Errors in Forms](https://www.nngroup.com/articles/errors-forms-design-guidelines/)
- [Baymard Institute: Usability Testing of Inline Form Validation](https://baymard.com/blog/inline-form-validation)
- [UX Movement: Why Users Make More Errors with Instant Inline Validation](https://uxmovement.com/forms/why-users-make-more-errors-with-instant-inline-validation/)
- [PatternFly: Comparing web forms — progressive form vs wizard](https://medium.com/patternfly/comparing-web-forms-a-progressive-form-vs-a-wizard-110eefc584e7)
- [Section508.gov: Accessible Fonts and Typography](https://www.section508.gov/develop/fonts-typography/)
- [Health Literacy Online: Font Size](https://www.techguilds.com/blog/accessible-web-forms-for-older-adults-2)
- [PubMed: Worldwide prevalence of red-green color deficiency (Birch 2012)](https://pubmed.ncbi.nlm.nih.gov/22472762/)
- [Clauswilke: Fundamentals of Data Visualization — Redundant Coding](https://clauswilke.com/dataviz/redundant-coding.html)
- [Mozilla Bugzilla #1596916: AltGr + key Polish keyboard issue](https://bugzilla.mozilla.org/show_bug.cgi?id=1596916)
- [Microsoft Learn: Character Design Standards — Diacritics](https://learn.microsoft.com/en-us/typography/develop/character-design-standards/diacritics)
- [Typoteka.pl: History of Polish Typefaces](https://typoteka.pl/en/history)
- [EN 301 549 V3.2.1 (ETSI)](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/03.02.01_60/en_301549v030201p.pdf)
- [EAA: European Accessibility Act 2025 — Poland context](https://frompolandwithdev.com/blog/eaa-the-european-accessibility-act-2025)
- [AllAccessible: WCAG 2.4.13 Focus Appearance Implementation Guide](https://www.allaccessible.org/blog/wcag-2413-focus-appearance-guide)
- [UserTesting: UX Best Practices for GDPR Compliance](https://www.usertesting.com/blog/ux-best-practices-gdpr-compliance)
- [web.dev: Focus and Keyboard Operability](https://web.dev/learn/accessibility/focus)
