# Design: chore-frontend-enum-labels

## Context

The frontend has two consumers of GDPR breach-report enum values: the public form (`incident-form/`) and the admin console (`admin-incident-detail/`, `admin-dashboard/`). The public form's `schemas/enums.ts` already contains every Polish label as `BREACH_TYPE_OPTIONS = [{ value, label }, ...]` for use as `<option label>`. The admin console has no such mapping and renders raw `SCREAMING_SNAKE_CASE` values directly in section panels — "Typ naruszenia: CONFIDENTIALITY" — which is the bug this change closes.

The slice-isolation rule (`docs/architecture.md` + ESLint zone rules) forbids `admin-incident-detail` from importing `incident-form`. Without that rule we'd reuse the form's existing dictionary; with it we need a shared home.

A wider single-shared-dictionary refactor (Option A in the prior exploration — move ALL labels into `shared/i18n/` and have the form derive its options from it) was considered and rejected for this change because it touches the form, which is fully shipped and tested, and would force re-validating the long hint copy. We accept the small drift cost of two parallel dictionaries.

## Goals / Non-Goals

**Goals**
- Replace every raw-enum render site in the admin incident-detail with a translated Polish short label.
- Provide a single typed helper `formatEnum(domain, value)` that any future admin feature can import.
- Catch missing-label gaps in CI via a table-driven test.

**Non-Goals**
- Do not refactor the form's existing `BREACH_TYPE_OPTIONS` / similar `OPTIONS` constants. They stay as the form's source of truth for long option text.
- Do not move `StatusBadge` / `RiskLevelPill` / `AuditTimeline` label maps. Those already render Polish correctly and re-housing them isn't the bug being closed.
- Do not introduce a full i18n library (`react-i18next`, `lingui`, etc.). This app is Polish-only for the diploma project; static dictionaries are sufficient.
- Do not change backend wire format. Enum values stay `SCREAMING_SNAKE_CASE` over the API and in the DB.

## Decisions

### D1 — Dictionary structure

`shared/i18n/displayLabels.ts` exports one `Record<EnumType, string>` per domain, plus a generic helper:

```text
REPORT_TYPE_LABELS:           Record<ReportType, string>
REPORTER_ROLE_LABELS:         Record<ReporterRole, string>
BREACH_TYPE_LABELS:           Record<BreachType, string>
BREACH_CAUSE_LABELS:          Record<BreachCause, string>
DETECTION_SOURCE_LABELS:      Record<DetectionSource, string>
PERSON_CATEGORY_LABELS:       Record<PersonCategory, string>
DATA_CATEGORY_LABELS:         Record<DataCategory, string>
POTENTIAL_CONSEQUENCE_LABELS: Record<PotentialConsequence, string>

formatEnum<E extends string>(
  dict: Record<string, string>,
  value: E | null | undefined,
): string | null
```

Each `Record` is declared with the enum's TypeScript union as the key, so a `keyof` change in the union (i.e. backend added a new enum value) is a hard compile error until the dictionary catches up. `formatEnum` handles the null/undefined case (returns `null`) and the unknown-value case (returns the raw `value` and emits a `console.warn` in dev only).

**Alternatives considered**
- One flat `LABELS` object keyed by domain string — rejected: loses TypeScript exhaustiveness checking.
- A function per domain (`breachTypeLabel(v)`, `breachCauseLabel(v)`) — rejected: more boilerplate at the call site, less composable for array-typed fields.

### D2 — Short labels only, no long variant

`BREACH_TYPE_LABELS["CONFIDENTIALITY"]` is `"Naruszenie poufności"` — short, one phrase, no parenthetical hint. The form's existing `BREACH_TYPE_OPTIONS["CONFIDENTIALITY"].label` is `"Naruszenie poufności (nieuprawniony dostęp / ujawnienie)"` — long, with a definition. The two live in different files and serve different audiences.

The user explicitly asked for short labels in the admin panel.

**Alternatives considered**
- Single dictionary with both `short` and `long` properties per value — rejected: forces the form refactor (Option A in exploration) which is out of scope for this change.
- Use the form's long label everywhere — rejected: too long for the admin's two-column "label : value" panels.

### D3 — Array helper `formatEnumList`

Many admin fields are array-typed: `breach_type`, `data_categories`, `affected_persons_categories`, `consequences`. The admin already has a `formatList` helper that joins arrays with `", "`. The new helper composes them:

```text
formatEnumList(dict, values) =
    values?.length
      ? values.map(v => formatEnum(dict, v)).join(", ")
      : null
```

Callers replace `formatList(detail.breach_type)` with `formatEnumList(BREACH_TYPE_LABELS, detail.breach_type)`.

### D4 — Unknown-value fallback

`formatEnum(dict, "MYSTERY_VALUE")` returns `"MYSTERY_VALUE"` (the raw string) AND emits one `console.warn` per unknown value per session (via a Set memo to avoid log spam). In production builds the warn is suppressed (vite's `import.meta.env.DEV` guard). The fallback ensures a backend that ships a new enum value before the frontend catches up degrades gracefully instead of crashing the page with `undefined`.

### D5 — Source of truth for canonical short labels

The canonical Polish phrasing comes from the form's existing long labels, shortened by hand. Where the form uses `"Naruszenie poufności (nieuprawniony dostęp / ujawnienie)"`, the admin gets `"Naruszenie poufności"`. The implementer transcribes the short variant during this change. No automatic derivation — the long label's parenthetical is too varied to strip reliably.

## Risks / Trade-offs

- **[Drift between form and admin labels]** Form long label could be edited without the admin short label following. → Mitigation: each dictionary has its own test that fails CI on missing keys. A diff between the two is a manual review point during PR — small (~30 values total) and stable.
- **[Console warnings spam]** A misbehaving backend that emits unknown enum values would flood `console.warn` in dev. → Mitigation: the per-session memo Set means each unknown value warns at most once per page lifecycle.
- **[Translation review]** The implementer transcribes short Polish labels from memory / context. → Mitigation: tests assert exact label text; if a translation feels wrong during code review, fix it in the same PR before merge.

## Migration Plan

No data migration. Single deploy: ship the new dictionary + the updated `IncidentSections`. No coordination with backend, no DB change.

## Open Questions

- **OQ1** — should the `formatEnum` warning suppression also apply to vitest? Today the unit test for unknown-value fallback would see the warning in stderr. **Default decision**: yes, suppress in tests too (memo'd; tests can clear the memo via a `resetEnumLabelWarningsForTests` helper).
- **OQ2** — where does the canonical `EnumType` union live? Today the form's `enums.ts` has `BreachType = z.infer<typeof BREACH_TYPE>`; the admin currently re-imports from `shared/types/admin.ts`. **Default decision**: the dictionary uses `Record<string, string>` with a separate exhaustiveness test that iterates `Object.values(BREACH_TYPE_VALUES)` (a const array of the values) — this avoids tying the dictionary's TypeScript shape to whichever feature happens to own the type union.
