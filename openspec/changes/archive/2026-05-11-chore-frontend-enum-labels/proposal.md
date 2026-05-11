# Proposal: chore-frontend-enum-labels

## Why

The admin incident-detail page renders backend enum values as raw `SCREAMING_SNAKE_CASE` strings — `CONFIDENTIALITY`, `HUMAN_ERROR`, `PRELIMINARY`, `EMPLOYEE_REPORT` etc. — directly inside the DPO-facing Polish UI. The DPO persona sees "Typ naruszenia: CONFIDENTIALITY" where they expect "Typ naruszenia: Naruszenie poufności". This breaks the trust and clarity the admin console is supposed to provide and reads like a developer-mode debug view.

The full Polish translations already exist in `frontend/src/features/incident-form/schemas/enums.ts` (where the public form renders them as `<option label>` text), but the cross-feature import rule prevents `admin-incident-detail` from reusing those constants. The fix is small: a new shared dictionary of *short* admin-display labels under `shared/i18n/`, callable from any feature without violating slice isolation.

## What Changes

- **NEW**: `frontend/src/shared/i18n/displayLabels.ts` exports short Polish labels for seven enum domains — `report_type`, `reporter_role`, `breach_type`, `breach_cause`, `detection_source`, `person_category`, `data_category`, `potential_consequence`. Labels are SHORT (one phrase, no parenthetical hint), distinct from the form's long option labels which keep their existing hints.
- **MODIFIED**: `frontend/src/features/admin-incident-detail/components/IncidentSections.tsx` — every raw enum render site routes through the new label dictionary. Unknown values fall back to the raw string (defensive; logs a console warning in dev).
- **MODIFIED**: `frontend/src/features/admin-dashboard/components/IncidentTable.tsx` — the `report_type` cell (if/when it surfaces; currently the column shows only public_id + status + risk_level, but the shared dict is wired so future column additions are pre-translated).
- **NEW TESTS**: unit tests for the dictionary; component-level assertion that `IncidentSections` renders "Naruszenie poufności" given `breach_type=["CONFIDENTIALITY"]`.

NOT in scope:
- The form's `incident-form/schemas/enums.ts` is unchanged. Its long option labels stay form-local. Drift between the two dictionaries is accepted as a small known cost (the alternative — single shared dict with both short and long variants — would force a refactor of the well-tested form).
- `StatusBadge` and `RiskLevelPill` keep their existing label maps (they already translate to Polish correctly).
- `AuditTimeline` keeps its existing `EVENT_TYPE_LABELS` map (already translates).
- Backend wire format is unchanged. Enum values on the wire (`CONFIDENTIALITY`, `HUMAN_ERROR`, etc.) stay as machine identifiers for stable DB storage, audit-log queries, and PDF/CSV exports.

## Capabilities

### New Capabilities

None. This is a UI polish change — no new product capability.

### Modified Capabilities

- `frontend-admin-panel` — adds a UX requirement that the incident-detail view displays enum values as Polish short labels rather than raw identifiers. The existing `StatusBadge` + `RiskLevelPill` + `AuditTimeline` requirements are unchanged.

## Impact

### Code

- `frontend/src/shared/i18n/displayLabels.ts` — new file (~120 lines of static dictionaries + a small `formatEnum` helper + a `formatEnumList` for array-typed fields).
- `frontend/src/features/admin-incident-detail/components/IncidentSections.tsx` — replace 7 raw-render sites with `formatEnum` calls. Re-use the existing `formatList` helper but route values through `formatEnum` first.
- `frontend/src/features/admin-dashboard/components/IncidentTable.tsx` — small wiring change if any column renders an enum (today none do, but the import is added in preparation; harmless if unused).

### Tests

- `frontend/src/shared/i18n/__tests__/displayLabels.test.ts` — table-driven test asserting every enum value declared in `shared/types/admin.ts` (and the form's `enums.ts` value union) has a label, plus the unknown-value fallback behaviour.
- `frontend/src/features/admin-incident-detail/__tests__/IncidentSections.labels.test.tsx` — render assertion: given a detail payload with `breach_type=["CONFIDENTIALITY"]`, the rendered text contains "Naruszenie poufności" and does NOT contain the raw string "CONFIDENTIALITY".

### Dependencies

None. No new npm packages.

### Backwards compatibility

Pure presentation change. No backend changes, no wire-format changes, no DB changes, no schema migrations. The fallback path (unknown enum value → raw string) means that if backend adds a new enum value before this dictionary is updated, the UI degrades gracefully to the pre-change behaviour for that single value.

### Risk

The accepted risk is **drift** between the form's long labels (`incident-form/schemas/enums.ts`) and the admin's short labels (`shared/i18n/displayLabels.ts`). If the backend ever adds a new enum value, two places need updating. Mitigation: the test in `displayLabels.test.ts` iterates over the canonical type union and fails CI when a value lacks a label — so missing the *admin* dictionary is caught immediately. The *form*'s dictionary is structurally covered by its own form tests. The two never being perfectly synchronised is acceptable because they serve different audiences (the form wants the long hint, the admin wants the short summary).
