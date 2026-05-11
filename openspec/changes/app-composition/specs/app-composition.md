---
side: backend
covers:
  - PRD-021
---

# Spec: app-composition

Executable end-to-end scenarios that prove the six capabilities (kernel + 5 slices) are wired together into one runnable FastAPI app. Heavy slice-level testing already lives in each slice's BDD; this layer asserts that the assembled monolith answers HTTP requests end-to-end against a real `AsyncSession`.

## Scenario 1 — Health endpoint responds after composition

```gherkin
@PRD-021 @backend
Scenario: Composed app serves /health with security headers
  Given a Settings instance with NARUSZENIA_ENV=development
  And the composed FastAPI app
  When GET /health
  Then response is HTTP 200
  And response body contains {"status": "ok"}
  And response includes X-Content-Type-Options: nosniff
  And response includes X-Frame-Options: DENY
```

## Scenario 2 — Anonymous incident submission round-trip

```gherkin
@PRD-001 @PRD-005 @PRD-019 @backend
Scenario: End-to-end anonymous breach submission writes incident + audit_event
  Given the composed FastAPI app backed by an in-process SQLite-async DB
  And alembic upgrade head has been applied
  When POST /api/incidents with a minimal valid anonymous payload
  Then response is HTTP 201
  And response body public_id matches /^AHE-\d{4}-\d{3}$/
  And the incident table contains one row with reporter_name = NULL
  And the audit_event table contains one row with event_type = INCIDENT_CREATED
```

## Scenario 3 — Admin login + protected list

```gherkin
@PRD-007 @PRD-008 @backend
Scenario: Admin can log in and list incidents
  Given an admin user "alice@example.com" with password "Sup3rS3cret!"
  And the composed app
  When POST /api/auth/login with valid credentials
  Then response is HTTP 200 with an access_token
  When GET /api/incidents with the access_token as Authorization
  Then response is HTTP 200
  And response body has fields items, total, returned, offset
```
