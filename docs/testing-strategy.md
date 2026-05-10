# Testing strategy

Six layers on the backend, four on the frontend. **TDD verifies the code.** **BDD verifies that the running system behaves the way the spec promised.** Both are mandatory; OpenSpec scenarios are the source of truth for BDD.

## Backend layers

| # | Layer | Marker | Purpose | Example |
|---|---|---|---|---|
| 1 | Domain unit | (none) | Pure functions / value objects | `test_incident_status_transitions.py` |
| 2 | Application unit | (none) | Use cases against fake adapters | `test_submit_incident.py` (with `FakeIncidentRepository`) |
| 3 | Adapter integration | `@pytest.mark.integration` | Driven adapters against real PostgreSQL | `test_sqlalchemy_incident_repository.py` |
| 4 | Architectural | `@pytest.mark.architecture` | Dependency rules, inheritance allowlist | `test_dependencies.py`, `test_inheritance.py` |
| 5 | Acceptance | `@pytest.mark.acceptance` | End-to-end story tied to a PRD-### | `test_anonymous_submission_acceptance.py` |
| 6 | **BDD** | `@pytest.mark.bdd` | **Given/When/Then scenarios from `openspec/changes/<change>/specs/`** | `tests/bdd/features/incident_intake.feature` + `steps/intake_steps.py` |

Run any single layer:

```bash
uv run pytest tests/unit/                  # layers 1+2
uv run pytest -m integration                # layer 3
uv run pytest -m architecture               # layer 4 (fastest signal)
uv run pytest -m acceptance                 # layer 5
uv run pytest -m bdd                        # layer 6 (Given/When/Then)
```

## BDD: from OpenSpec spec to executable test

Each `openspec/changes/<change>/specs/<capability>.md` declares Gherkin scenarios:

```gherkin
Scenario: Anonymous reporter submits a valid breach report
  Given the public form is open
  And the reporter chose anonymous mode
  When they submit a complete form
  Then the system returns HTTP 201
  And the response contains a public_id matching "AHE-\d{4}-\d{3}"
  And the database stores reporter_name as NULL
  And one audit_event of type INCIDENT_CREATED is written
  @PRD-002 @PRD-005
```

The `/bdd-from-spec <change>` command translates these scenarios verbatim into a `.feature` file under `backend/tests/bdd/features/` and generates step-definition stubs under `backend/tests/bdd/steps/`. The `@PRD-###` tags drive the traceability check.

A scenario is "executable" when:
- The `.feature` file exists.
- Every step has a step-definition.
- `pytest -m bdd` passes.

A spec scenario without a passing BDD test BLOCKS archiving the OpenSpec change.

### PRD traceability

Every PRD requirement (`PRD-001`, `PRD-002`, …) MUST have at least one acceptance test. Every acceptance test MUST reference at least one PRD-### in its module docstring:

```python
"""Acceptance test for anonymous incident submission.

Covers: PRD-007, PRD-008.
"""
```

A CI script `scripts/check_acceptance_coverage.py` walks `docs/prd.md` and `tests/acceptance/` and fails on:
- A PRD-### in `docs/prd.md` with no acceptance test referencing it (orphan).
- An acceptance test referencing a PRD-### that doesn't exist in `docs/prd.md` (dangling).

### Architecture tests (layer 4)

Two complementary checks:

**Dependency rules** — enforced by `import-linter` (declarative TOML) AND duplicated as a `pytest.mark.architecture` test that calls `lint-imports` programmatically:

- Slices may not import each other.
- Slices may not import `app`.
- Kernel may not import `app` or any slice.
- Within a slice: `adapters → application → domain` only.

**Inheritance allowlist** — AST walk over `src/naruszenia/`. For every `class X(Y):`, fail unless `Y` is in the allowlist (Protocol, Enum, NamedTuple, frozen dataclass, BaseModel, Exception subclass).

Both run on every PR; failure blocks merge.

## Frontend layers

| # | Layer | Tool | Purpose |
|---|---|---|---|
| 1 | Component | Vitest + React Testing Library | Component renders + interacts correctly |
| 2 | Schema | Vitest | Zod schemas accept valid input, reject invalid |
| 3 | **BDD** | **`@amiceli/vitest-cucumber`** | **Given/When/Then UI scenarios from OpenSpec specs** |
| 4 | E2E (optional) | Playwright | Full user flow through real browser |

Frontend BDD `.feature` files live at `frontend/src/features/<feature>/__tests__/*.feature` with matching step files. Same `@PRD-###` tag convention as backend.

Component tests live alongside the feature: `frontend/src/features/<name>/__tests__/`.

## Test data

- Backend: factory functions in `tests/factories/`. No fixtures-as-files for domain objects — call a factory.
- Frontend: MSW (Mock Service Worker) for API stubs in component tests.

## Coverage

We do NOT enforce line coverage. We enforce:
- Architecture tests (always, no exceptions).
- PRD traceability (no orphans, no dangling references).
- At least one acceptance test per slice (as the slice graduates from "scaffolded" to "shipped").

A slice without a passing acceptance test cannot be archived in OpenSpec.
