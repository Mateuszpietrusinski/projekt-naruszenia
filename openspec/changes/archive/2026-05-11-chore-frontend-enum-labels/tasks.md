# Tasks: chore-frontend-enum-labels

- [x] 1. Create `frontend/src/shared/i18n/displayLabels.ts` exporting eight `Record<string, string>` dictionaries — `REPORT_TYPE_LABELS`, `REPORTER_ROLE_LABELS`, `BREACH_TYPE_LABELS`, `BREACH_CAUSE_LABELS`, `DETECTION_SOURCE_LABELS`, `PERSON_CATEGORY_LABELS`, `DATA_CATEGORY_LABELS`, `POTENTIAL_CONSEQUENCE_LABELS`. Values are short Polish phrases derived (by hand, shortened) from the form's existing `frontend/src/features/incident-form/schemas/enums.ts` `OPTIONS` arrays. Module-level JSDoc explains the relationship to the form's long labels and the slice-isolation reason for living in `shared/`.
- [x] 2. In the same file export `formatEnum(dict, value)` returning the translated string, `null` for null/undefined, or the raw `value` for unknown keys. On unknown keys emit `console.warn` exactly once per value per session via a module-level `Set<string>` memo, gated on `import.meta.env.DEV`.
- [x] 3. In the same file export `formatEnumList(dict, values)` that maps an array through `formatEnum` and joins with `", "`. Returns `null` for empty / null / undefined arrays.
- [x] 4. Export a test-only `resetEnumLabelWarningsForTests()` that clears the memo Set, so each test starts with a clean slate.
- [x] 5. Write `frontend/src/shared/i18n/__tests__/displayLabels.test.ts`: per-dictionary table-driven test asserting every canonical value (imported from `shared/types/admin.ts` const arrays or the form's `VALUES` arrays) has a label; happy-path translation; null/undefined returns null; unknown-key returns raw + warns once (using `vi.spyOn(console, "warn")`); a second unknown lookup of the same value does NOT warn again until `resetEnumLabelWarningsForTests()` is called.
- [x] 6. Edit `frontend/src/features/admin-incident-detail/components/IncidentSections.tsx`: import the eight dictionaries + `formatEnum` + `formatEnumList` from `@/shared/i18n/displayLabels`. Replace each raw-enum render site:
  - `detail.report_type` → `formatEnum(REPORT_TYPE_LABELS, detail.report_type)`
  - `detail.reporter_role` → `formatEnum(REPORTER_ROLE_LABELS, detail.reporter_role)`
  - `formatList(detail.breach_type)` → `formatEnumList(BREACH_TYPE_LABELS, detail.breach_type)`
  - `detail.breach_cause` → `formatEnum(BREACH_CAUSE_LABELS, detail.breach_cause)`
  - `detail.incident_detection_source` → `formatEnum(DETECTION_SOURCE_LABELS, detail.incident_detection_source)` (if rendered)
  - `formatList(detail.data_categories)` → `formatEnumList(DATA_CATEGORY_LABELS, detail.data_categories)`
  - `formatList(detail.affected_persons_categories)` → `formatEnumList(PERSON_CATEGORY_LABELS, detail.affected_persons_categories)`
  - `formatList(detail.consequences)` → `formatEnumList(POTENTIAL_CONSEQUENCE_LABELS, detail.consequences)`
- [x] 7. Write `frontend/src/features/admin-incident-detail/__tests__/IncidentSections.labels.test.tsx`: render a `<IncidentSections>` with a fixture payload containing every enum field set to one known value plus one array case; assert each expected Polish phrase appears AND each raw `SCREAMING_SNAKE_CASE` value does NOT appear; assert the unknown-value fallback renders the raw string and emits the warning; assert null fields render the em-dash placeholder.
- [x] 8. Verify `cd frontend && npm run typecheck` passes — the `Record<EnumUnion, string>` typing should catch any missing key as a compile error.
- [x] 9. Verify `cd frontend && npm run lint` passes — particularly the `eslint-plugin-import` no-cross-feature rule (the new file in `shared/` is allowed; no slice-to-slice imports added).
- [x] 10. Verify `cd frontend && npm run test -- --run` passes — baseline 143 tests + the new shared dictionary tests + the new component label tests.
