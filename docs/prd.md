# Product Requirements (PRD)

Single source of truth for what the system does. Each requirement has a stable ID (`PRD-###`) referenced by acceptance tests.

> Status: **draft skeleton**. Requirements will be added through OpenSpec changes (`openspec/changes/`) and traced by acceptance tests.

## Vision

A small organisation (NGO, clinic, SME, university) needs a way to:
1. Let employees, customers or external researchers report a suspected personal-data breach.
2. Let the DPO/owner triage and document each report.
3. Generate an internal breach register (Art. 33 (5) GDPR).
4. Optionally export a draft to UODO's official ZSI form.

This system is NOT a clone of UODO ZSI. It is the **internal** layer that sits between an incident and the eventual external notification.

## Functional requirements (placeholder)

The following IDs are reserved; bodies will be filled in via OpenSpec changes.

- `PRD-001` Public form accepts a breach report without a user account.
- `PRD-002` Reporter can choose anonymous or identified submission.
- `PRD-003` Form captures GDPR Art. 33 (3) elements: nature, contact, consequences, measures.
- `PRD-004` Form supports staged submission: preliminary / complete / supplementary (CNIL pattern).
- `PRD-005` Each submission yields a public ID (e.g. `AHE-2026-001`) returned to the reporter.
- `PRD-006` Reporter receives an email confirmation with the public ID (when not anonymous).
- `PRD-007` Admin authenticates via email + password (bcrypt; JWT access + refresh).
- `PRD-008` Admin lists all submissions with filters (status, severity, date).
- `PRD-009` Admin views full submission detail with audit timeline.
- `PRD-010` Admin can change submission status; status change is audit-logged.
- `PRD-011` Admin can add internal notes; notes are audit-logged.
- `PRD-012` Admin can upload supporting attachments to a submission.
- `PRD-013` System computes ENISA severity score on demand.
- `PRD-014` Admin exports the internal register as CSV.
- `PRD-015` Admin exports a single submission as a PDF "draft for UODO".
- `PRD-016` Reporter IP is anonymised after 72 hours.
- `PRD-017` Rate limiting on the public form: 10 req/min per IP.
- `PRD-018` Rate limiting on `/api/auth/login`: 5 req/min per IP.
- `PRD-019` All admin actions are written to an immutable audit log.
- `PRD-020` Audit log is exposed read-only; never editable through any API.
- `PRD-021` System enforces TLS in production via security headers (HSTS, CSP, X-Frame-Options).

## Non-functional requirements

- `NFR-001` API response p95 < 200 ms for read endpoints under 100 RPS.
- `NFR-002` Frontend Lighthouse score ≥ 90 (performance, accessibility, best practices, SEO).
- `NFR-003` WCAG 2.1 AA compliance on the public form.
- `NFR-004` Polish language as primary; helptext and error messages in Polish.

## Out of scope (v1)

- Multi-tenant deployment.
- ePUAP / Profile Zaufany integration for direct UODO submission.
- Advanced workflow engines / SLAs.
- SOC 2 / ISO 27001 evidence collection (Vanta-style).

## How to add a requirement

1. Open an OpenSpec change: `/opsx:propose <change-name>`.
2. Add the new `PRD-###` to this file under the right section.
3. The change's `tasks.md` includes "Add acceptance test for PRD-###".
4. CI's `check_acceptance_coverage.py` will refuse to merge if the test is missing.
