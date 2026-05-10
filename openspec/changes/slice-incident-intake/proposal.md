# OpenSpec Change: slice-incident-intake

## Status

Draft — awaiting review before dispatch to `slice-builder`.

## Legal contract

This slice is the primary implementation of **GDPR Art. 33 ust. 3 lit. a-d** as defined in `docs/research/regulacje.md §2`:

| RODO obligation | lit. | Fields implemented in this slice |
|---|---|---|
| Nature of breach; categories and approx. number of data subjects; categories and approx. number of records | **a** | `breach_type`, `breach_cause`, `breach_cause_detail`, `incident_description`, `incident_summary`, `affected_person_categories`, `affected_persons_count_estimate`, `affected_data_categories`, `affected_records_count_estimate`, `special_categories_art9`, `children_involved` |
| DPO / contact point details | **b** | `dpo_name`, `dpo_email`, `dpo_phone`, `controller_contact_name`, `controller_contact_email` |
| Probable consequences of the breach | **c** | `potential_consequences`, `consequences_description`, `risk_level`, `risk_justification` |
| Measures taken or proposed | **d** | `containment_measures`, `remediation_measures`, `communication_with_subjects`, `subjects_notified`, `subjects_notification_reason` |
| 72-hour delay justification (Art. 33 ust. 1) | — | `notification_delay_reason` (conditional) |

The 72-hour clock is detected server-side: when `report_date - incident_detected_date > 72h`, `notification_delay_reason` becomes mandatory (`docs/research/schema-formularza.md §4 — logika warunkowa`).

## Research citations

- `docs/research/regulacje.md` — §2 (Art. 33), §6 (EDPB 9/2022 risk scoring factors)
- `docs/research/schema-formularza.md` — §1 (field table, sections A–H, J), §2 (enum dictionaries), §3 (Art. 33 mapping), §4 (conditional UX logic)
- `docs/research/benchmarks.md` — three inspirations below adopted directly:
  1. **ICO self-assessment tool** → ENISA side-panel risk score computed in domain as a pure function (`compute_risk_score`) — gives reporters an immediate severity signal without requiring admin involvement.
  2. **CNIL save-and-resume / staged submission** → `report_type` enum (`PRELIMINARY` / `COMPLETE` / `SUPPLEMENTARY`) carried as a first-class field; the form can be submitted in preliminary mode and supplemented later.
  3. **RSA Archer / OneTrust role model** → `reporter_role` enum captures the submitter's organisational role for the DPO's triage context.
- Anti-patterns deliberately avoided:
  1. **No-status black hole** — submission returns `public_id` immediately; PRD-006 (email confirmation) is out of scope for this slice but the `public_id` handshake is implemented here.
  2. **Single long form without sections** — addressed in UX by the multi-step wizard (frontend feature, separate change); the backend validates per-section fields as a flat payload.
  3. **Syntactic-only validation** — `notification_delay_reason`, `breach_cause_detail`, and `subjects_notification_reason` are all semantically required based on sibling field values.

## Form sections implemented

This slice implements schema sections from `docs/research/schema-formularza.md §1`:

| Section | Name | Status |
|---|---|---|
| A | Identyfikacja zgłoszenia | Implemented (server-generated fields: `report_id`, `report_date`, `status`) |
| B | Zgłaszający | Implemented (anonymous / identified mode) |
| C | Organizacja | Implemented |
| D | Opis incydentu | Implemented |
| E | Kategoria naruszenia | Implemented |
| F | Dane objęte naruszeniem | Implemented |
| G | Skutki i ryzyko | Implemented |
| H | Działania podjęte | Implemented |
| I | Załączniki | **Out of scope** — separate `slice-attachments` change |
| J | Zgody i oświadczenia | Implemented (`consent_data_processing`, `declaration_truthfulness`) |

## PRD requirements covered

| ID | Requirement | How this slice delivers it |
|---|---|---|
| PRD-001 | Public form accepts a breach report without a user account | `POST /api/incidents` is unauthenticated; no JWT required |
| PRD-002 | Reporter can choose anonymous or identified submission | `reporter_anonymous` flag; conditional identity fields |
| PRD-003 | Form captures GDPR Art. 33 (3) elements | All four lit. a–d covered (see legal contract table above) |
| PRD-004 | Staged submission: preliminary / complete / supplementary | `report_type` enum; PRELIMINARY mode relaxes completeness of optional fields |
| PRD-005 | Each submission yields a public ID | `next_public_id(year, last_seq)` kernel primitive; `public_id` returned in 201 response |
| PRD-013 | System computes ENISA severity score | `compute_risk_score(report)` pure domain function; `risk_level` persisted |
| PRD-016 | Reporter IP anonymised after 72 hours | `reporter_ip` stored as `INET`; a scheduled job (different slice) NULLs it after 72h. This slice writes it on submit |
| PRD-017 | Rate limiting 10 req/min per IP | slowapi `@limiter.limit("10/minute")` on `POST /api/incidents` |

Note: PRD-006 (email confirmation to reporter) is referenced by this slice (reporter e-mail is persisted for identified submissions) but the actual email delivery belongs to a future `slice-notifications` change.

## PRD gaps to file

The following requirements are implied by the implementation but have no dedicated PRD-### yet. The `prd-keeper` agent must add them before acceptance tests can pass the traceability check:

1. **PRD-GAP-01 — 72-hour delay justification is mandatory when detection-to-report gap exceeds 72h.** Currently covered implicitly under PRD-003 but not its own line in `docs/prd.md`. Should be `PRD-022`.
2. **PRD-GAP-02 — `breach_cause = OTHER` requires `breach_cause_detail`.** Conditional validation rule not explicitly listed in the PRD. Should be `PRD-023`.
3. **PRD-GAP-03 — `subjects_notified = FALSE` requires `subjects_notification_reason`.** Same: implicit from schema but not a PRD line. Should be `PRD-024`.
4. **PRD-GAP-04 — `reporter_anonymous = FALSE` requires first name, last name, email, and role.** Implicit conditional. Should be `PRD-025`.
5. **PRD-GAP-05 — `supervisory_authority_notified = TRUE` requires `supervisory_notification_date`.** Should be `PRD-026`.
6. **PRD-GAP-06 — `org_has_dpo = TRUE` requires `dpo_name` and `dpo_email`; `org_has_dpo = FALSE` requires `controller_contact_name` and `controller_contact_email`.** Should be `PRD-027`.

These gaps do not block authoring this OpenSpec change; they block creating acceptance tests. Action: dispatch `prd-keeper` to add PRD-022..027 before `slice-builder` marks the slice as shipped.

## What this change delivers

One HTTP endpoint, one use case, one repository port, one event publisher port, one HTTP router:

- `POST /api/incidents` — accepts a `NewIncidentRequest` Pydantic model, validates all sections A–H and J, creates an `IncidentReport` domain object, persists it, publishes an `IncidentSubmitted` domain event, and returns a `SubmitIncidentResponse` with `public_id` and `status`.
- `SubmitIncident` — driving Protocol: `(request: NewIncidentRequest) -> IncidentSubmitResult`.
- `IncidentRepository` — driven Protocol: `save(report: IncidentReport) -> IncidentReport`, `next_sequence(year: int) -> int`.
- `EventPublisher` — driven Protocol: `publish(event: DomainEvent) -> None`.
- `Clock` — driven Protocol: `now() -> Timestamp`.

## Out of scope

- File uploads / attachments (Section I) — `slice-attachments`.
- Admin review, status changes, internal notes — `slice-admin-review`.
- Authentication / JWT — `slice-auth`.
- Export to CSV or PDF — `slice-export`.
- Audit log read endpoint — `slice-audit-log` (writing the audit event is done here via event bus).
- Email confirmation delivery — future `slice-notifications`.
- Wiring into `naruszenia.app.composition` — `app-composition` change.

## Affected files

### Backend source

```
backend/src/naruszenia/slices/incident_intake/__init__.py
backend/src/naruszenia/slices/incident_intake/domain/__init__.py
backend/src/naruszenia/slices/incident_intake/domain/entities.py
backend/src/naruszenia/slices/incident_intake/domain/enums.py
backend/src/naruszenia/slices/incident_intake/domain/events.py
backend/src/naruszenia/slices/incident_intake/domain/exceptions.py
backend/src/naruszenia/slices/incident_intake/domain/risk_score.py
backend/src/naruszenia/slices/incident_intake/application/__init__.py
backend/src/naruszenia/slices/incident_intake/application/ports/__init__.py
backend/src/naruszenia/slices/incident_intake/application/ports/driving.py
backend/src/naruszenia/slices/incident_intake/application/ports/driven.py
backend/src/naruszenia/slices/incident_intake/application/use_cases/__init__.py
backend/src/naruszenia/slices/incident_intake/application/use_cases/submit_incident.py
backend/src/naruszenia/slices/incident_intake/adapters/__init__.py
backend/src/naruszenia/slices/incident_intake/adapters/driving/__init__.py
backend/src/naruszenia/slices/incident_intake/adapters/driving/http_incidents.py
backend/src/naruszenia/slices/incident_intake/adapters/driven/__init__.py
backend/src/naruszenia/slices/incident_intake/adapters/driven/sqlalchemy_incident_repository.py
```

### Database migration

```
backend/alembic/versions/<timestamp>_create_incident_table.py
```

### Tests

```
backend/tests/slices/incident_intake/__init__.py
backend/tests/slices/incident_intake/domain/test_entities.py
backend/tests/slices/incident_intake/domain/test_risk_score.py
backend/tests/slices/incident_intake/application/test_submit_incident.py
backend/tests/slices/incident_intake/adapters/test_sqlalchemy_incident_repository.py
backend/tests/slices/incident_intake/adapters/test_http_incidents.py
backend/tests/acceptance/test_incident_intake_acceptance.py
```

### BDD

```
backend/tests/bdd/features/incident_intake.feature
backend/tests/bdd/steps/incident_intake_steps.py
```
