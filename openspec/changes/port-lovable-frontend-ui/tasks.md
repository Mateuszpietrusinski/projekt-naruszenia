## 1. Pre-flight + baseline

- [ ] 1.1 Confirm working tree is clean and create branch `feat/port-lovable-frontend-ui` off `main`.
- [ ] 1.2 Run `cd frontend && npm run typecheck && npm run lint && npm run test && npm run build` — record baseline pass + bundle size in the PR description.
- [ ] 1.3 Open `lovable-frontend/src/routes/index.tsx`, `routes/report.tsx`, `routes/admin/login.tsx`, `components/site-chrome.tsx`, and `styles.css` side-by-side with the corresponding files under `frontend/src/` so subsequent tasks can visually diff during edits.
- [ ] 1.4 Take a baseline visual screenshot of `/`, `/report`, `/admin/login`, `/admin`, `/admin/incidents/:id` under the CURRENT visual and save to `docs/checklists/lovable-port-baseline-<route>.png` for before/after comparison.

## 2. Design tokens (foundation)

- [x] 2.1 Edit `frontend/src/shared/design-tokens.css`: replace the `:root` block values per design.md §D2 table (keep all current token NAMES; only change the VALUES to lovable's OKLCH hue-233 teal-indigo + hue-50 coral).
- [x] 2.2 In the same file, ADD the new tokens: `--color-surface-tinted`, `--color-surface-sunken`, `--color-border-strong`, `--color-primary-50`, `--color-primary-100`, `--color-primary-200`, `--color-primary-500`, `--color-primary-700`, `--color-primary-800`, `--color-primary-900`, `--color-accent-coral`, `--shadow-civic-sm`, `--shadow-civic-md`, `--shadow-civic-lg`.
- [x] 2.3 ADD a `@media (prefers-color-scheme: dark)` block to `design-tokens.css` mirroring lovable's dark-mode token overrides (keep current dark tokens if they exist; only adjust the values that drift).
- [x] 2.4 Edit `frontend/tailwind.config.js`: register the new tokens under `theme.extend.colors` (`surface-tinted`, `surface-sunken`, `border-strong`, `primary-50…900`, `accent-coral`) and under `theme.extend.boxShadow` (`civic-sm`, `civic-md`, `civic-lg`). Keep existing token registrations.
- [ ] 2.5 Run `cd frontend && npm run dev` and visually inspect `/`, `/report`, `/admin/login`, `/admin`, `/admin/incidents/:id` — every existing screen still renders with no broken classes; the brand hue has shifted but layout is intact.
- [x] 2.6 Run `npm run typecheck` and `npm run test` — every existing test still passes (no token NAME was removed).

## 3. Global CSS extras

- [x] 3.1 Edit `frontend/src/index.css`: tighten the global heading rules per design.md §D9 (`h1` weight 900, letter-spacing -0.04em, fluid clamp; `h2` weight 800; `h3` weight 700).
- [x] 3.2 ADD `@keyframes breathe` and `.orb-breathe` rules from lovable's `styles.css` to `index.css`. Confirm the existing `@media (prefers-reduced-motion: reduce)` global override at the bottom of `index.css` already collapses `.orb-breathe` to no animation; if not, add it explicitly.
- [x] 3.3 ADD `@view-transition { navigation: auto; }` and `::view-transition-old(root), ::view-transition-new(root) { animation-duration: 240ms; }` rules to `index.css`. The reduced-motion override collapses the duration to 1 ms.
- [x] 3.4 ADD lovable's `@layer base` font-feature-settings rule (`"ss01", "cv11"`) and `::selection` rule.
- [x] 3.5 ADD the `details.faq > summary` styling block from lovable (`list-style: none`, chevron rotation on `[open]`).
- [x] 3.6 If OQ-1 is decided in favour of lovable's GOV.UK focus ring, swap the global `:focus-visible` rule to a 3 px yellow outline + near-black box-shadow per lovable. Otherwise keep the current `outline: 2px solid var(--color-primary-600)`.
- [ ] 3.7 Visually inspect `/` with `npm run dev` — headlines render in their new heavier weights, no orb element exists yet (it ships in task 6.1), but the page should still look intact.

## 4. AppHeader rewrite

- [x] 4.1 Replace the body of `frontend/src/shared/ui/AppHeader.tsx` with a port of lovable's `SiteHeader` from `lovable-frontend/src/components/site-chrome.tsx`. Use `<Link>` from `react-router-dom` (NOT TanStack `Link`). The component takes no props (the `nowoscBadge` prop is removed).
- [x] 4.2 Inline the shield-with-checkmark SVG glyph verbatim from lovable. Wrap the logo + wordmark in `<Link to="/">`.
- [x] 4.3 Render the 5-item navigation: `Strona główna` (Link to `/`), `Jak to działa` (Link to `/#jak-to-dziala`, `hidden md:inline-block`), `FAQ` (Link to `/#faq`, `hidden md:inline-block`), `Panel IOD` (Link to `/admin/login`, `hidden sm:inline-block`), `Zgłoś naruszenie` (Link to `/report` with `bg-primary text-primary-foreground shadow-civic-md` styling).
- [x] 4.4 Delete `frontend/src/shared/design-tokens/contrast.ts` and the `nowoscBadge` related exports (`ACCENT_600_HEX`, `ON_BRAND_HEX`, `PRIMARY_950_HEX`) — they were only consumed by the deleted badge.
- [x] 4.5 Update every test in `frontend/src/shared/ui/__tests__/` that references `nowoscBadge` or "Nowość" — either delete the test (if it's the only thing it tested) or update it to assert absence.
- [x] 4.6 Write `frontend/src/shared/ui/__tests__/AppHeader.lovable.test.tsx` per design.md §D13 (asserts wordmark, glyph, 5 nav items, href values).
- [x] 4.7 Run `npm run test` — every test passes; the new AppHeader test passes.

## 5. AppFooter rewrite

- [x] 5.1 Replace the body of `frontend/src/shared/ui/AppFooter.tsx` with a port of lovable's `SiteFooter`. Use `<Link>` from `react-router-dom`.
- [x] 5.2 Render the 3-column structure: brand column (shield glyph + UODOprep + project paragraph), "Podstawa prawna" column with 3-item list, "Bezpieczeństwo" column with 3-item list.
- [x] 5.3 Render the bottom bar: copyright (`© {new Date().getFullYear()} UODOprep — projekt dyplomowy, AHE Łódź. Wszelkie prawa zastrzeżone.`) on the left, "WCAG 2.2 AA · Polska wersja językowa" on the right. Use `flex-col items-start sm:flex-row sm:items-center`.
- [x] 5.4 Write `frontend/src/shared/ui/__tests__/AppFooter.lovable.test.tsx` asserting the 3 columns, the bottom-bar copyright (regex `© \d{4} UODOprep`), and the "WCAG 2.2 AA · Polska wersja językowa" string.
- [x] 5.5 Run `npm run test` — every test passes.

## 6. Landing page sections — Hero + breathing orb

- [x] 6.1 CREATE `frontend/src/pages/components/Hero.tsx` mirroring lovable's `<Hero>` from `routes/index.tsx`. Include the breathing-orb `<div aria-hidden>` with the radial-gradient inline style + `orb-breathe` class, the RODO badge, the `<h1>` with non-breaking-space-separated copy, the lead paragraph, the primary CTA (`<Link to="/report">` with `bg-primary shadow-civic-md`), the secondary anchor link to `#samoocena`, and the three-stat `<dl>`.
- [x] 6.2 Import the Polish copy strings from `frontend/src/pages/landing-copy.ts` (task 11 finalises the copy file; for now hard-code the strings inside `Hero.tsx` and refactor later).
- [x] 6.3 Write `frontend/src/pages/components/__tests__/Hero.test.tsx` asserting the h1 text, the RODO badge, the primary CTA href, the secondary link href, the 3-stat `<dl>` with final values rendered on first paint, and the breathing-orb element's `aria-hidden="true"`.

## 7. Landing page sections — TrustStrip

- [x] 7.1 CREATE `frontend/src/pages/components/TrustStrip.tsx`. Render four icon+label trust signals (shield + "Anonimowe zgłoszenie", lock + "Dane w UE", clock + "72-godzinny termin", EU-flag + "Bez konta") in a `flex` row at `md:` and a 2×2 grid below.
- [x] 7.2 Reuse existing `frontend/src/shared/ui/icons/*` where possible; if a needed icon is missing, copy a minimal inline SVG from lovable's `components/icons/index.tsx`.
- [x] 7.3 Mark every icon `aria-hidden="true"`.
- [x] 7.4 Write `__tests__/TrustStrip.test.tsx` asserting four labelled items and the four label strings.

## 8. Landing page sections — SelfAssessment restyle

- [x] 8.1 Edit `frontend/src/pages/components/SelfAssessment.tsx`: KEEP the existing `useState`-based 3-question decision tree logic + the "to nie zastąpi opinii Inspektora Ochrony Danych" disclaimer. REWRITE the markup + Tailwind classes to match lovable's section styling (tinted surface, rounded card, `shadow-civic-md` on the result box).
- [x] 8.2 Add `id="samoocena"` to the section root so the hero secondary link scrolls correctly.
- [x] 8.3 Update `__tests__/SelfAssessment.test.tsx`: the decision-logic tests stay; restyle-related tests may need their class-string assertions loosened.

## 9. Landing page sections — AfterSubmit

- [x] 9.1 CREATE `frontend/src/pages/components/AfterSubmit.tsx`. Add `id="po-wyslaniu"`. Render the `<h2>` "Co się stanie po wysłaniu zgłoszenia?" + an `<ol>` of four numbered step blocks per the spec (AHE-RRRR-NNN receipt, 24 h IOD acknowledgement, 72 h triage, UODO draft decision).
- [x] 9.2 Use the same Tailwind utility set as lovable's `<AfterSubmit>` if present; otherwise mirror the visual rhythm from `lovable-frontend/src/routes/index.tsx`.
- [x] 9.3 Write `__tests__/AfterSubmit.test.tsx` asserting the 4 numbered steps and the canonical phrases ("numer referencyjny", "24 godzin", "72 godzin", "UODO").

## 10. Landing page sections — HowItWorks + DpoCallout + Faq

- [x] 10.1 CREATE `frontend/src/pages/components/HowItWorks.tsx` with `id="jak-to-dziala"`, `<h2>` "Jak to działa", and three numbered step blocks.
- [x] 10.2 CREATE `frontend/src/pages/components/DpoCallout.tsx` with `<h2>` "Jesteś Inspektorem Ochrony Danych?", a 2-sentence body, and the `<Link to="/admin/login">` "Otwórz panel IOD" CTA on a `bg-primary-50` or `bg-surface-tinted` surface.
- [x] 10.3 CREATE `frontend/src/pages/components/Faq.tsx` with `id="faq"`, `<h2>` "Najczęściej zadawane pytania", and six native `<details class="faq">` + `<summary>` blocks.
- [x] 10.4 Each section ships with a sibling test in `__tests__/`. The Faq test exercises clicking the first `<summary>` and verifies the `open` attribute appears.

## 11. Landing page wiring + copy consolidation

- [x] 11.1 Replace `frontend/src/pages/landing-copy.ts` wholesale. Export every Polish string visible on the landing page, organised by section (`HERO_*`, `TRUST_*`, `SELF_ASSESSMENT_*`, `AFTER_SUBMIT_*`, `HOW_IT_WORKS_*`, `DPO_*`, `FAQ_*`).
- [x] 11.2 Refactor each new section component from tasks 6–10 to import its copy strings from `landing-copy.ts` (replace the hard-coded strings from task 6.2).
- [x] 11.3 Rewrite `frontend/src/pages/HomePage.tsx`: a 30-line shell that mounts `<SkipToMain>`, `<AppHeader>`, `<main id="tresc">` containing `<Hero>`, `<TrustStrip>`, `<SelfAssessment>`, `<AfterSubmit>`, `<HowItWorks>`, `<DpoCallout>`, `<Faq>`, then `<AppFooter>`.
- [x] 11.4 Remove all imports + JSX from `HomePage.tsx` that referenced the deleted components.
- [x] 11.5 DELETE the following files and their `__tests__/` sibling tests: `frontend/src/pages/components/HeroPreviewCard.tsx`, `StatCounter.tsx`, `PainCards.tsx`, `PostSubmitNarrative.tsx`, `LandingFaq.tsx`.
- [x] 11.6 DELETE `frontend/src/shared/ui/withViewTransition.ts` and `frontend/src/shared/ui/useCountUp.ts`. Grep the codebase to confirm zero imports remain; if any importer survives the deletion, address it.
- [x] 11.7 Write `frontend/src/pages/__tests__/HomePage.lovable.test.tsx` asserting the seven-section render order, the anchor-link wiring, the `aria-hidden` orb, the skip-to-main behavior.
- [x] 11.8 Run `npm run typecheck && npm run lint && npm run test` — all green.
- [ ] 11.9 Run `npm run dev` and visually validate `/` against `lovable-frontend/src/routes/index.tsx` side-by-side. Capture a screenshot at 1440×900 and save to `docs/checklists/lovable-port-after-home.png`.

## 12. /report shell re-skin

- [x] 12.1 Edit `frontend/src/features/incident-form/IncidentFormPage.tsx`. The current page-level shell (whatever header/footer/intro the file ships) is REPLACED by: `<SkipToMain>`, `<AppHeader>`, `<main class="mx-auto max-w-3xl px-5 py-16">`, the intro shell (back-link → h1 → intro paragraph → 72h callout card), the existing `<form>` body unchanged, the `<ConfirmationView>` conditional unchanged, `<AppFooter>`.
- [x] 12.2 The 72h callout card uses lovable's exact markup: `flex items-start gap-4 rounded-xl border-l-4 border-primary bg-primary-50 p-5 text-sm text-primary-900` with an inline clock SVG (`aria-hidden="true"`) and a body that bolds "Termin 72 godzin (RODO Art. 33(1))." and explains the deadline is non-negotiable.
- [x] 12.3 The back-link `<Link to="/">` shows "← Powrót na stronę główną" with `text-sm text-muted-foreground hover:text-foreground`.
- [x] 12.4 Write `frontend/src/features/incident-form/__tests__/IncidentFormPage.shell.test.tsx` asserting: the chrome (`<AppHeader>`, `<AppFooter>`) mounts; the back-link href is `/`; the intro h1 reads "Formularz zgłoszenia"; the callout card contains the bolded "Termin 72 godzin" phrase; the existing `<form>` still mounts BELOW the callout in DOM order; submitting the form still transitions to the confirmation view.
- [x] 12.5 Run every existing `incident-form` test — all pass unchanged.
- [ ] 12.6 Visually validate `/report` side-by-side with `lovable-frontend/src/routes/report.tsx`. Note: the form body BELOW the callout still uses the existing field styling; this is acceptable per design.md §D6.

## 13. /admin/login shell re-skin

- [x] 13.1 Locate the existing login-page file under `frontend/src/features/admin-auth/` (likely `LoginPage.tsx` or `components/LoginPage.tsx`). Edit it: wrap the existing `<form>` in the chrome (`<SkipToMain>`, `<AppHeader>`, `<main class="mx-auto max-w-md px-5 py-20">`, card wrapper, `<AppFooter>`).
- [x] 13.2 Add the header block above the form: a 40×40 px primary-tinted square (`grid h-10 w-10 place-items-center rounded-md bg-primary-50 text-primary`) with an inline shield-lock SVG glyph; an `<h1 class="text-2xl font-bold tracking-tight">` "Panel IOD"; a subtitle `<p class="text-sm text-muted-foreground">` "Wyłącznie dla Inspektorów Ochrony Danych".
- [x] 13.3 Re-style the form inputs with lovable's classes: `mt-2 w-full rounded-md border border-border bg-surface px-3 py-2.5 text-base text-foreground placeholder:text-muted-foreground focus:border-primary`.
- [x] 13.4 Re-style the submit button with `bg-primary text-primary-foreground shadow-civic-md hover:bg-primary-700`.
- [x] 13.5 Do NOT touch: the React Hook Form + Zod wiring, the `useLogin` (or equivalent) hook, the submit handler, the error rendering, the 429 rate-limit logic, the navigation-on-success logic.
- [x] 13.6 Write `frontend/src/features/admin-auth/__tests__/LoginPage.shell.test.tsx` asserting: the chrome mounts; the `<h1>` "Panel IOD" is present; the subtitle is present; the shield-lock glyph is present; the form posts to `/api/auth/login` with `credentials: "include"` on submit (mock); the access token is stored in `AuthContext` on 200; the inline error renders on 401.
- [x] 13.7 Run every existing `admin-auth` test — all pass unchanged.
- [ ] 13.8 Visually validate `/admin/login` side-by-side with `lovable-frontend/src/routes/admin/login.tsx`.

## 14. Admin dashboard + detail visual sanity

- [ ] 14.1 Run `npm run dev` and open `/admin` while logged in. Confirm the `<AppHeader>` and `<AppFooter>` render around the dashboard content. Verify the table, filters, and pagination still look acceptable on the new teal-indigo palette.
- [ ] 14.2 If any `<StatusBadge>` or `<RiskLevelPill>` color regresses below WCAG 2.2 AA contrast on the new palette, add the missing token VALUE to `design-tokens.css` (keeping the existing name) and re-run.
- [ ] 14.3 Open `/admin/incidents/<any id>`. Confirm the detail page, the PATCH form, the audit timeline, the attachments manager, and the CSV/PDF export buttons all render acceptably. Adjust shadow values on any card that visually breaks.
- [x] 14.4 Run the full `frontend/` test suite (`npm run test`) — all green.

## 15. BDD specs (Polish G/W/T → vitest-cucumber)

- [ ] 15.1 Run `/bdd-from-spec port-lovable-frontend-ui` (or invoke the BDD bridge manually) to translate the Given/When/Then scenarios from `specs/frontend-design-system/spec.md`, `specs/frontend-public-form/spec.md`, `specs/frontend-admin-panel/spec.md` into `.feature` files under `frontend/src/**/__features__/`.
- [ ] 15.2 Implement the step definitions where missing. Most scenarios assert DOM structure, which is testable with `@testing-library/react` + jsdom.
- [ ] 15.3 Run `npm run test -- --run` and confirm every new `.feature` scenario passes.

## 16. Accessibility + visual regression checks

- [ ] 16.1 Run the manual checklist at `docs/checklists/landing-page-a11y.md` end-to-end on the new `/`. Capture results and resolve any failures BEFORE merging.
- [ ] 16.2 Run a forced-colors check (Chrome DevTools → Rendering → Emulate CSS media → forced-colors: active) on `/` and `/admin/login`. Confirm CTAs remain visibly bordered and links remain underlined.
- [ ] 16.3 Run the `prefers-reduced-motion: reduce` check in DevTools. Confirm the breathing orb is static, the view-transition fade is collapsed, and the heading layout is unchanged.
- [ ] 16.4 Run the `prefers-color-scheme: dark` check. Confirm dark-mode tokens render the page in the lovable dark palette.
- [ ] 16.5 Zoom the landing page to 400% at a 320 px viewport. Confirm no horizontal scrollbar appears and trust-strip items stack acceptably.

## 17. PRD traceability

- [ ] 17.1 Run `/sync-prd` (or invoke the `prd-keeper` agent) to confirm every PRD-### tag referenced in the new spec scenarios resolves to an existing PRD line in `docs/prd.md`. If any PRD is missing, add it via `prd-keeper`.
- [ ] 17.2 Confirm at least one acceptance test in `frontend/` carries each PRD-### tag introduced by this change.

## 18. Delete lovable-frontend (final cleanup)

- [ ] 18.1 Verify EVERY visual element from `lovable-frontend/src/routes/index.tsx`, `routes/report.tsx`, `routes/admin/login.tsx`, `components/site-chrome.tsx`, and `styles.css` has shipped in `frontend/src/`. Walk the lovable files top-to-bottom; tick off each block against its `frontend/` counterpart.
- [x] 18.2 `git rm -r lovable-frontend/` (or equivalent in IDE). Stage the deletion.
- [x] 18.3 Confirm `frontend/` builds, lints, type-checks, and tests cleanly after the deletion.
- [ ] 18.4 Update `CLAUDE.md` "Where things live" table: replace any reference to `lovable-frontend/` with the corresponding `frontend/` location, or simply remove the row if it was a temporary entry.

## 19. Pre-merge verification

- [x] 19.1 `cd frontend && npm run typecheck && npm run lint && npm run test && npm run build` — all green.
- [ ] 19.2 `pre-commit run --all-files` (or `make precommit`) — all green.
- [ ] 19.3 Final visual diff: capture screenshots of `/`, `/report`, `/admin/login`, `/admin`, `/admin/incidents/:id` and save to `docs/checklists/lovable-port-after-<route>.png`. Inspect against the baselines from task 1.4 — every route should look visually upgraded (lovable's register) without functional regressions.
- [ ] 19.4 Update the PR description with: (a) summary of changes, (b) before/after screenshots, (c) link to this change folder, (d) checklist of OQ-1, OQ-2, OQ-3, OQ-5 resolutions.

## 20. Post-merge follow-ups (out of scope, documented here)

- [ ] 20.1 Re-skin the incident form A–J body to match lovable's input styling (separate change `chore-incident-form-restyle`).
- [ ] 20.2 Re-skin the admin dashboard table + filters (separate change `chore-admin-dashboard-restyle`).
- [ ] 20.3 Re-skin the admin incident detail page (separate change `chore-admin-detail-restyle`).
- [ ] 20.4 Decide on archiving `chore-landing-visual-richness` and `chore-landing-enhanced` as superseded by this change.
