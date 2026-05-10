# Product Requirements Document (PRD)

**Web application for personal data breach incident reporting** — GDPR Art. 33/34 compliance helper for small organisations.

Status: **Live** — Requirements traced to acceptance tests; OpenSpec changes reference PRDs; BDD scenarios executable.

---

## Vision

A small organisation (NGO, clinic, SME, university) often lacks dedicated IT-security or GDPR expertise. When a suspected breach occurs, the organisation must:

1. **Assess whether to notify UODO** (Art. 33 RODO) — within 72 hours of discovery.
2. **Assess whether to notify affected persons** (Art. 34 RODO) — if high risk.
3. **Document the incident internally** (Art. 33 ust. 5 RODO) — regardless of external notification.

This system bridges the gap: it provides a **public form for intake**, a **DPO/admin panel for triage and classification**, and an **internal breach register** with optional export for UODO submission.

**The system is NOT a clone of UODO's ZSI portal.** It is the *preparation layer* that sits between incident detection and formal external notification. Once the DPO has classified the breach and documented the analysis, they can export a draft ready for submission to UODO via the official e-service.

---

## Glossary

| Term | Definition |
|---|---|
| **Reporter** | Any person (employee, customer, external researcher) who submits a breach report via the public form. May be anonymous. |
| **DPO / Administrator** | The Data Protection Officer or organisation owner who accesses the admin panel (with password). Reviews, triages, and classifies reports. |
| **Incident** | A suspected or confirmed breach event: unauthorised access, modification, loss, or destruction of personal data. |
| **Public ID** | Deterministic identifier (format `AHE-YYYY-NNN`) returned to the reporter at submission. Allows reference without exposing internal UUIDs. |
| **Audit Event** | An immutable log entry: who did what, when, on which incident. Written to the database in the same transaction as the action. |
| **Breach Register** | Internal table (`incidents` + `audit_events`) that documents all reported breaches per Art. 33 ust. 5 RODO. |

---

## Functional Requirements

### A. Public Form / Incident Intake

#### PRD-001 — Public form accepts breach report without authentication
The system MUST provide an HTTP-accessible form at `/report` that does not require login, allowing any user (authenticated or not) to submit a breach report.

*Source: schema-formularza.md §1; benchmarks.md "Trzy najlepsze inspiracje" (CNIL) + architektura-szkic.md "Flow zgłoszenia publicznego"*

```gherkin
Scenario: Reporter reaches public form without login
  Given the reporter opens https://app.example.com/report in a browser
  When the page loads
  Then no login prompt is shown
  And the form HTML is served with HTTP 200
  And the form contains at least 30 visible fields or field groups
@PRD-001 @frontend @backend
```

---

#### PRD-002 — Reporter can choose anonymous or identified submission
The system MUST support two submission modes: (1) anonymous (no name, email, or phone stored), and (2) identified (reporter name, email, phone, role recorded). The choice is made via a boolean toggle or radio group (`reporter_anonymous` field).

*Source: schema-formularza.md §B; conventions.md "Different kinds are configurations"*

```gherkin
Scenario: Reporter chooses anonymous mode
  Given the public form is open
  When the reporter toggles "Submit anonymously" to ON
  Then fields `reporter_first_name`, `reporter_last_name`, `reporter_email` are hidden
  And the form will save reporter_anonymous=TRUE
  
Scenario: Reporter provides their details
  Given the public form is open
  When the reporter toggles "Submit anonymously" to OFF
  Then fields `reporter_first_name`, `reporter_last_name`, `reporter_email` become visible and required
  And the form will save reporter_anonymous=FALSE
@PRD-002 @frontend
```

---

#### PRD-003 — Form captures all mandatory Art. 33 ust. 3 lit. a–d elements
The system MUST collect data sufficient to fulfil GDPR Art. 33 ust. 3 reporting requirements: (a) nature of breach + affected person/record counts, (b) DPO/contact details, (c) probable consequences, (d) containment/remediation measures. All captured fields MUST be mapped to Art. 33 (3) as documented in schema-formularza.md §3.

*Source: regulacje.md §2 + schema-formularza.md §3; benchmarks.md "Tabela porównawcza"*

```gherkin
Scenario: Form structure maps to Art. 33(3) requirements
  Given the form schema is defined in backend/src/naruszenia/slices/*/schemas/
  When a developer runs `pytest -m architecture` to verify mapping
  Then every field tagged with `art_33_lit_X` corresponds to exactly one Art. 33 ust. 3 lit. a/b/c/d requirement
  And the mapping is documented in docs/prd.md Traceability Matrix
@PRD-003 @backend
```

---

#### PRD-004 — Form supports staged submission: preliminary / complete / supplementary
The system MUST accept three submission types via `report_type` enum: (1) PRELIMINARY (incomplete, filed to beat 72-hour deadline), (2) COMPLETE (full data), (3) SUPPLEMENTARY (follow-up to a prior report). The choice defaults to COMPLETE if omitted.

*Source: regulacje.md §2 (72h deadline) + schema-formularza.md §A + benchmarks.md "CNIL: zapis i etapowość"*

```gherkin
Scenario: Reporter submits preliminary report to meet 72h deadline
  Given the public form is open
  When the reporter selects report_type=PRELIMINARY
  And submits the form with only incident description and date
  Then the system returns HTTP 201
  And stores the incident with status=SUBMITTED and report_type=PRELIMINARY
  And the reporter receives a public_id (e.g. AHE-2026-042) for reference
  
Scenario: DPO submits supplementary data 3 days later
  Given an open PRELIMINARY incident AHE-2026-042
  When the form is re-opened with the public_id
  And the reporter uploads additional evidence
  And selects report_type=SUPPLEMENTARY
  Then the form merges the new data into the same incident
  And creates ONE new audit_event of type SUPPLEMENTARY_ADDED
@PRD-004 @backend @frontend
```

---

#### PRD-005 — Public ID returned to reporter at submission
The system MUST generate and return a deterministic public identifier (format `AHE-YYYY-NNN`, e.g. `AHE-2026-001`) for every accepted incident, immediately upon HTTP 201 response. The ID MUST be human-readable and never expose the internal UUID.

*Source: schema-formularza.md §1A + benchmarks.md "Nisza projektu" (punkt 5); architektura-szkic.md "Przepływ zgłoszenia"*

```gherkin
Scenario: Reporter receives public_id on successful submit
  Given a valid incident submission
  When POST /api/incidents returns HTTP 201
  Then the JSON response contains `{ "public_id": "AHE-2026-001" }`
  And public_id increments sequentially within each calendar year
  And the public_id is stored in the database and is unique
  And the public_id is visible on the confirmation page without requiring login
  
Scenario: Public ID is human-readable and traceable
  Given multiple incidents submitted in 2026
  Then public_ids are: AHE-2026-001, AHE-2026-002, …, AHE-2026-365, …
  And no internal UUID (`/^[0-9a-f-]{36}$/`) is ever shown to reporters
@PRD-005 @backend @frontend
```

---

#### PRD-006 — Reporter receives email confirmation with public ID (when identified)
The system MUST send an email confirmation to the reporter's address (when `reporter_anonymous=FALSE`) containing the public_id and a link to view the submission status. Anonymous submissions do NOT trigger an email.

*Source: schema-formularza.md §B; benchmarks.md anti-pattern #1 ("zaimplementuj e-mail potwierdzający")*

```gherkin
Scenario: Identified reporter receives confirmation email
  Given a reporter submits with reporter_email="alice@example.com"
  When the incident is stored successfully (HTTP 201)
  Then an email is sent to alice@example.com
  And the email contains the public_id (e.g. "AHE-2026-042")
  And the email contains a link to /report/{public_id} for status tracking
  And the email is sent within 5 seconds of submission
  
Scenario: Anonymous reporter does not receive email
  Given a reporter submits with reporter_anonymous=TRUE
  When the incident is stored successfully (HTTP 201)
  Then NO email is sent
  And the reporter is shown the public_id on the confirmation page (in-browser only)
@PRD-006 @backend
```

---

### B. Authentication & Authorisation

#### PRD-007 — Admin authenticates via email + password with bcrypt + JWT
The system MUST provide a login endpoint `POST /api/auth/login` accepting email + password. The backend MUST verify the password using bcrypt (cost ≥ 12), issue a short-lived access token (15 minutes, JWT HS256 or RS256) and a longer-lived refresh token (7 days, stored in httpOnly SameSite=Strict cookie). Admin panel routes MUST require a valid access token.

*Source: architektura-szkic.md §4 "Zagrożenia OWASP"; schema-formularza.md (no explicit auth field, but admin access required for PRD-008+)*

```gherkin
Scenario: Admin logs in with valid credentials
  Given admin email="dpo@example.com" and password_hash=bcrypt("secret123", cost=12)
  When POST /api/auth/login with { "email": "dpo@example.com", "password": "secret123" }
  Then response is HTTP 200
  And response contains { "access_token": "<JWT>", "token_type": "bearer" }
  And a refresh token is set in httpOnly cookie with SameSite=Strict
  And one audit_event of type ADMIN_LOGIN_SUCCESS is written
  
Scenario: Admin uses access token to access protected endpoint
  Given an access_token from successful login
  When GET /api/incidents with Authorization: Bearer <token>
  Then response is HTTP 200 with incident list
  
Scenario: Request without valid token is rejected
  Given no Authorization header (or expired token)
  When GET /api/incidents
  Then response is HTTP 401 Unauthorized
  And the incident list is NOT disclosed
@PRD-007 @backend
```

---

#### PRD-008 — Admin reviews list of all submissions with filters and pagination
The system MUST expose `GET /api/incidents` (admin-only, JWT required) returning a paginated list of incidents with optional filters: status (SUBMITTED, IN_REVIEW, ESCALATED_UODO, CLOSED_NO_BREACH, CLOSED_RESOLVED), date range, severity level, reporter email (partial match). Pagination MUST support limit + offset.

*Source: benchmarks.md "OneTrust IM" + "RSA Archer CIBR" (list + filters); architektura-szkic.md Tydzień 3*

```gherkin
Scenario: Admin filters incidents by status and date
  Given 50 incidents in the database with various statuses and dates
  When GET /api/incidents?status=IN_REVIEW&date_from=2026-05-01&date_to=2026-05-10&limit=20&offset=0
  Then response is HTTP 200 with at most 20 incidents matching the filters
  And each incident includes: public_id, status, created_at, reporter_email (if not anonymous), summary
  And response includes { "total": 50, "returned": 20, "offset": 0 }
  
Scenario: Admin searches by reporter email
  Given incidents from alice@ex.com and bob@other.com
  When GET /api/incidents?reporter_email=alice
  Then only incidents from alice@ex.com are returned
@PRD-008 @backend
```

---

#### PRD-009 — Admin views full incident detail with audit timeline
The system MUST expose `GET /api/incidents/{public_id}` (JWT required) returning the complete incident record: all form fields, captured attachments, and an immutable list of audit_events (type, actor, timestamp, payload) sorted by creation date.

*Source: architektura-szkic.md "Przepływ logowania" + Tydzień 3; benchmarks.md "DFIR-IRIS" (timeline)*

```gherkin
Scenario: Admin views incident detail
  Given a stored incident with public_id=AHE-2026-042
  And it has 3 audit_events: INCIDENT_CREATED, STATUS_CHANGED, ATTACHMENT_ADDED
  When GET /api/incidents/AHE-2026-042
  Then response is HTTP 200 with full incident payload
  And payload includes all form fields (sections A–J)
  And payload includes array "audit_timeline" with entries sorted DESC by created_at
  And each timeline entry includes: event_type, actor_id (admin UUID), actor_ip, timestamp, payload (JSON)
  
Scenario: Audit timeline is immutable and read-only
  Given the audit timeline for an incident
  When an admin attempts PATCH /api/incidents/AHE-2026-042/audit/some-event-id
  Then response is HTTP 403 Forbidden
@PRD-009 @backend
```

---

### C. Admin Review & Triage

#### PRD-010 — Admin changes incident status; status change is audit-logged
The system MUST expose `PATCH /api/incidents/{public_id}` (JWT required) accepting a new status (one of: SUBMITTED, IN_REVIEW, PENDING_INFO, ESCALATED_UODO, CLOSED_NO_BREACH, CLOSED_RESOLVED, ARCHIVED). Every status change MUST create an immutable audit_event entry with type=STATUS_CHANGED, including old → new status in payload.

*Source: schema-formularza.md §A (ReportStatus enum) + benchmarks.md "RSA Archer" (workflow)*

```gherkin
Scenario: Admin escalates an incident to UODO
  Given an incident with status=IN_REVIEW
  When PATCH /api/incidents/AHE-2026-042 with { "status": "ESCALATED_UODO" }
  Then response is HTTP 200
  And incident.status is updated to ESCALATED_UODO
  And one audit_event is created with:
    - event_type=STATUS_CHANGED
    - payload={ "old_status": "IN_REVIEW", "new_status": "ESCALATED_UODO" }
    - actor_id=<admin UUID>
    - created_at=<now>
@PRD-010 @backend
```

---

#### PRD-011 — Admin adds internal notes; notes are audit-logged
The system MUST allow admins to append brief internal notes to an incident (max 2000 characters) via `POST /api/incidents/{public_id}/notes`. Each note is immutable and creates an audit_event entry of type=NOTE_ADDED with the note text in payload. Notes are NOT visible to the reporter.

*Source: benchmarks.md "RSA Archer" + "OneTrust IM" (internal commentary)*

```gherkin
Scenario: Admin records investigation decision
  Given an incident under review
  When POST /api/incidents/AHE-2026-042/notes with { "text": "Confirmed breach. 250 customers affected." }
  Then response is HTTP 201
  And a note is appended to the incident's notes array
  And one audit_event of type=NOTE_ADDED is created with the text in payload
  And subsequent GET /api/incidents/AHE-2026-042 includes notes in admin view
  And notes are never returned in any reporter-facing API
@PRD-011 @backend
```

---

### D. Risk Assessment & Classification

#### PRD-012 — System computes ENISA risk score on demand
The system MUST expose a helper endpoint `POST /api/incidents/{public_id}/compute-risk` (JWT required, advisory only) that accepts the incident's data-breach attributes (encrypted, pseudonymised, children involved, data sensitivity, person count) and returns a severity score using the ENISA 9/2022 formula (DPC × EI × CB), with risk level classification (LOW < 2, MEDIUM 2–3, HIGH 3–4, VERY_HIGH > 4). The endpoint is **advisory only** — the final risk_level stored in the incident is set by the admin via `PATCH /api/incidents/{public_id}`.

*Source: regulacje.md §6 (EDPB 9/2022) + schema-formularza.md §G (RiskLevel enum); benchmarks.md "ICO Self-Assessment Tool" + architektura-szkic.md "Side-panel kalkulator ENISA"*

```gherkin
Scenario: System suggests risk level based on incident attributes
  Given an incident with:
    - affected_persons_count=5000
    - special_categories_art9=TRUE
    - children_involved=TRUE
    - data_encrypted=FALSE
  When POST /api/incidents/AHE-2026-042/compute-risk
  Then response is HTTP 200 with { "risk_level": "HIGH", "score": 3.5, "factors": {...} }
  And response includes explanation of DPC/EI/CB values
  And this is purely informational — does not update incident.risk_level yet
  
Scenario: Admin reviews suggestion and sets final risk
  Given the computed risk suggestion
  When the admin reviews the breakdown
  And calls PATCH /api/incidents/AHE-2026-042 with { "risk_level": "HIGH" }
  Then the incident.risk_level is persisted
  And an audit_event of type=RISK_LEVEL_SET is created
@PRD-012 @backend
```

---

### E. Attachments

#### PRD-013 — Admin uploads supporting documents; validated and stored securely
The system MUST expose `POST /api/incidents/{public_id}/attachments` (JWT required) accepting file upload (multipart/form-data). Allowed types: PDF, PNG, JPG, JPEG, TXT, LOG, CSV, DOCX, XLSX. Max 5 files per incident; max 10 MB total per incident. Files MUST be validated for MIME type via python-magic; stored with UUID filenames (no path traversal); stored outside the web root. Filename is obfuscated; original filename is logged in the database for reference.

*Source: schema-formularza.md §I + architektura-szkic.md §4 "File Upload"; OWASP A04*

```gherkin
Scenario: Admin uploads forensic logs
  Given an incident AHE-2026-042
  When POST /api/incidents/AHE-2026-042/attachments with file="incident.log" (5 MB, text/plain)
  Then response is HTTP 201
  And the file is stored at /data/attachments/<incident-id>/<uuid>.log (no original name in path)
  And the database records: filename_original="incident.log", filename_stored="<uuid>", mime_type="text/plain", size_bytes=5242880
  And one audit_event of type=ATTACHMENT_ADDED is created
  
Scenario: Invalid file type is rejected
  Given an incident AHE-2026-042
  When POST /api/incidents/AHE-2026-042/attachments with file="exploit.exe" (application/x-msdownload)
  Then response is HTTP 400 Bad Request
  And error message is "File type not allowed. Allowed types: PDF, PNG, JPG, TXT, LOG, CSV, DOCX, XLSX"
@PRD-013 @backend
```

---

### F. Export & Reporting

#### PRD-014 — Admin exports internal register as CSV
The system MUST expose `GET /api/incidents/export.csv` (JWT required, admin-only) returning a CSV file with one row per incident. Columns: public_id, status, report_type, report_date, incident_occurred_date, reporter_email (or "[anonymous]"), affected_persons_count, breach_type, risk_level, supervisory_authority_notified. Reporter IP MUST be anonymised (replaced with "[ANONYMIZED]") for incidents > 72 hours old.

*Source: schema-formularza.md §A + architektura-szkic.md Tydzień 4 + RODO Art. 33 ust. 5 (internal register)*

```gherkin
Scenario: Admin exports register as CSV
  Given 10 incidents, 3 of them > 72h old
  When GET /api/incidents/export.csv
  Then response is HTTP 200 with Content-Type: text/csv
  And CSV header matches: public_id,status,report_type,report_date,...
  And for incidents > 72h, reporter_email shows "[anonymous]"
  And for incidents <= 72h, reporter_email shows actual address
  And one audit_event of type=EXPORT_CSV is created with timestamp
@PRD-014 @backend
```

---

#### PRD-015 — Admin exports single incident as PDF draft for UODO
The system MUST expose `GET /api/incidents/{public_id}/export-uodo-draft.pdf` (JWT required, admin-only) returning a PDF document pre-filled with all incident data mapped to UODO ZSI form fields (Art. 33 ust. 3 lit. a–d), ready for review and submission to UODO's e-service. The PDF MUST include timestamp and footer noting "Draft prepared by [app name] on [date]".

*Source: regulacje.md §5 + schema-formularza.md §3 (mapping) + benchmarks.md "Nisza projektu" (punto 5)*

```gherkin
Scenario: Admin generates UODO draft
  Given a complete incident AHE-2026-042 with all sections filled
  When GET /api/incidents/AHE-2026-042/export-uodo-draft.pdf
  Then response is HTTP 200 with Content-Type: application/pdf
  And PDF includes heading "UODO ZSI Draft — AHE-2026-042"
  And PDF sections map to UODO form sections: Dane administratora, Charakter naruszenia, Kategorie danych, Ocena ryzyka, Działania naprawcze
  And PDF footer shows "Generated by Naruszeń app on 2026-05-10 14:22 UTC"
  And one audit_event of type=EXPORT_UODO_DRAFT is created
@PRD-015 @backend
```

---

### G. Compliance & Data Protection

#### PRD-016 — Reporter IP is anonymised after 72 hours
The system MUST store the reporter's IP address (IPv4/IPv6) upon incident submission. After 72 hours from `created_at`, the IP MUST be irreversibly anonymised (truncated to subnet, e.g. `192.168.1.0/24` instead of `192.168.1.42`) via a scheduled job running daily at 00:00 UTC. Anonymisation is logged to the audit trail.

*Source: regulacje.md §2 (72h deadline context) + RODO Art. 5 (data minimisation) + architektura-szkic.md Tydzień 4 (anonimizacja IP)*

```gherkin
Scenario: Reporter IP is stored at submission
  Given a reporter submits from IP 203.0.113.42
  When the incident is created (incident.created_at = "2026-05-10 10:00 UTC")
  Then reporter_ip is stored as "203.0.113.42" in the database
  
Scenario: IP is anonymised after 72 hours
  Given an incident with reporter_ip="203.0.113.42" created at "2026-05-07 10:00 UTC"
  And current time is "2026-05-10 10:01 UTC" (72h + 1 min past creation)
  When the scheduled anonymisation job runs (or admin manually triggers POST /api/admin/anonymise-old-ips)
  Then reporter_ip is updated to "203.0.113.0/24" (subnet anonymised)
  And one audit_event of type=IP_ANONYMISED is created
  
Scenario: Anonymised IP is used in exports
  Given an incident > 72h with anonymised IP
  When GET /api/incidents/{id} (admin view)
  Then response includes reporter_ip="203.0.113.0/24"
@PRD-016 @backend
```

---

#### PRD-017 — Rate limiting on public form: 10 req/min per IP
The system MUST rate-limit the public `POST /api/incidents` endpoint to prevent form flooding. Limit: **10 requests per minute per source IP address**. When exceeded, return HTTP 429 Too Many Requests with Retry-After header. Rate limit status is NOT logged to the audit trail (to avoid audit spam).

*Source: architektura-szkic.md §4 OWASP A07 (DoS/Flooding) + PRD sketch "Rate limiting on the public form"; benchmarks.md anti-pattern #2 (barier cognitive load)*

```gherkin
Scenario: Reporter submits multiple incidents within rate limit
  Given a reporter's IP 203.0.113.42
  When they submit 10 valid incidents within 60 seconds
  Then all 10 POST requests return HTTP 201 (accepted)
  And 10 incidents are created
  
Scenario: Rate limit is enforced
  Given a reporter has submitted 10 incidents in the last 60 seconds
  When they submit an 11th incident
  Then response is HTTP 429 Too Many Requests
  And response includes header Retry-After: 58 (or similar)
  And error message is "Rate limit exceeded. Max 10 requests per minute. Please try again later."
@PRD-017 @backend
```

---

#### PRD-018 — Rate limiting on `/api/auth/login`: 5 req/min per IP
The system MUST rate-limit the admin login endpoint `POST /api/auth/login` to prevent brute-force attacks. Limit: **5 requests per minute per source IP address**. When exceeded, return HTTP 429.

*Source: architektura-szkic.md §4 OWASP A07 (Broken Auth)*

```gherkin
Scenario: Admin login attempts are rate-limited
  Given IP 203.0.113.99
  When they submit 5 login attempts within 60 seconds (even with wrong password)
  Then the first 5 return HTTP 200/401 (responses vary)
  And the 6th attempt returns HTTP 429 Too Many Requests
@PRD-018 @backend
```

---

### H. Audit Logging & Compliance

#### PRD-019 — All admin actions are written to immutable audit log
The system MUST record every admin action (login, list view, status change, note added, attachment uploaded, export, risk score set) as an immutable `audit_event` row. Each event MUST include: event_type (string enum), actor_id (admin UUID or NULL for system jobs), actor_ip (IPv4/IPv6 or NULL), incident_id (UUID or NULL if cross-incident), timestamp (UTC), and payload (JSON with details). Audit events MUST be written in the same database transaction as the action.

*Source: regulacje.md §4 (Art. 33 ust. 5 — dokumentacja) + architektura-szkic.md §3 audit_event table + conventions.md "Cross-cutting concerns are decorators"*

```gherkin
Scenario: Admin login creates audit event
  Given admin dpo@example.com logging in from IP 203.0.113.42
  When POST /api/auth/login succeeds
  Then one audit_event is created with:
    - event_type=ADMIN_LOGIN_SUCCESS
    - actor_id=<admin UUID>
    - actor_ip=203.0.113.42
    - incident_id=NULL
    - payload={ "email": "dpo@example.com" }
    - created_at=<now>

Scenario: Status change creates audit event
  Given an incident under status=IN_REVIEW
  When PATCH /api/incidents/AHE-2026-042 with status=ESCALATED_UODO
  Then one audit_event is created with:
    - event_type=STATUS_CHANGED
    - actor_id=<admin UUID>
    - incident_id=<incident UUID>
    - payload={ "old_status": "IN_REVIEW", "new_status": "ESCALATED_UODO", "incident_public_id": "AHE-2026-042" }
@PRD-019 @backend
```

---

#### PRD-020 — Audit log is read-only and immutable
The system MUST expose audit events only through read-only endpoints: `GET /api/incidents/{id}/audit` (admin-only) and `GET /api/admin/audit-log` (admin-only, filtered list). No endpoint exists for DELETE, UPDATE, or direct INSERT to `audit_event` table. Audit tables MUST use database constraints (NOT NULL, indexes on incident_id/created_at) to ensure integrity.

*Source: RODO Art. 32 (security) + architektura-szkic.md "Audit log: Tabela read-only"*

```gherkin
Scenario: Audit events cannot be edited
  Given an audit_event with id=<uuid>
  When an admin attempts PATCH /api/audit-events/<uuid> with any data
  Then response is HTTP 404 Not Found (endpoint does not exist)
  
Scenario: Audit log is readable but immutable
  Given 50 audit_events for incident AHE-2026-042
  When GET /api/incidents/AHE-2026-042/audit
  Then response is HTTP 200 with array of audit_events
  And no DELETE, PATCH, PUT endpoint is available for individual events
@PRD-020 @backend
```

---

### I. Security & HTTPS

#### PRD-021 — TLS enforced in production; security headers applied
The system MUST enforce HTTPS in production (`NARUSZENIA_ENV=production`). All HTTP responses MUST include security headers: HSTS (max-age=31536000), X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Content-Security-Policy: script-src 'self', Referrer-Policy: no-referrer. In development (`NARUSZENIA_ENV=development`), these headers are optional (relaxed).

*Source: architektura-szkic.md §4 "A05 Security Misconfiguration"; conventions.md §Configuration access*

```gherkin
Scenario: Production responses include security headers
  Given NARUSZENIA_ENV=production
  When a request is made to any endpoint (e.g. GET /api/incidents)
  Then response includes headers:
    - Strict-Transport-Security: max-age=31536000; includeSubDomains
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - Content-Security-Policy: script-src 'self'
    - Referrer-Policy: no-referrer
@PRD-021 @backend
```

---

#### PRD-022 — Public form enforces GDPR data consent and declaration checkboxes
The system MUST include two mandatory checkboxes in the form (Section J): (1) explicit GDPR consent for the reporter's data processing (full legal text displayed), and (2) declaration of truthfulness. Both MUST be checked before submission is allowed. The form MUST NOT submit if either is unchecked; frontend validation provides UX feedback; backend validation is authoritative.

*Source: schema-formularza.md §J (Zgody i oświadczenia) + RODO Art. 6 ust. 1 lit. a*

```gherkin
Scenario: Reporter must accept data consent
  Given the public form on the last step (Section J)
  When the reporter has checked declaration_truthfulness but NOT consent_data_processing
  Then the Submit button is disabled (visually)
  And clicking it shows error "You must agree to data processing"
  
Scenario: Backend validates consent on submission
  Given a POST /api/incidents with consent_data_processing=FALSE
  When the request reaches the backend
  Then response is HTTP 400 Bad Request with message "consent_data_processing must be true"
@PRD-022 @frontend @backend
```

---

#### PRD-023 — Internal breach register (Art. 33 ust. 5) includes all required documentation elements
The system MUST store and expose (admin-only) a complete audit trail per Art. 33 ust. 5 RODO, including: (1) circumstances (date, time, place, cause), (2) impact (categories of data, person count), (3) affected persons (categories and count), (4) remedial actions taken, (5) decision rationale (why notify/not notify UODO), (6) UODO reference number (if submitted). This data is persisted across all incident fields + audit_events and is exportable as CSV.

*Source: regulacje.md §4 (Art. 33 ust. 5) + schema-formularza.md (comprehensive field set)*

```gherkin
Scenario: Register documents breach circumstances
  Given an incident with:
    - incident_occurred_date=2026-05-10
    - incident_location_system=Customer database server
    - breach_cause=MALICIOUS_EXTERNAL
    - incident_description=<detailed narrative>
  When GET /api/incidents/AHE-2026-042
  Then response includes all these fields
  And the audit timeline shows when each detail was recorded
  
Scenario: Register documents decision and UODO reference
  Given an incident with supervisory_authority_notified=TRUE and supervisory_notification_date=2026-05-11
  When admin notes the UODO reference number via POST /api/incidents/AHE-2026-042/notes with text="UODO ref: DI/TI/2026/42"
  Then the note is stored and exportable
  And the incident status=ESCALATED_UODO is recorded with audit timestamp
@PRD-023 @backend
```

---

#### PRD-024 — WCAG 2.1 AA accessibility on public form
The system MUST comply with WCAG 2.1 Level AA on the public form (`/report`). Minimum contrast ratio 4.5:1; all form controls labelled; keyboard navigation supported; focus indicator visible; error messages linked to fields via `aria-describedby`; file upload constraints documented.

*Source: schema-formularza.md §4 "Dostępność (WCAG 2.1 AA)" + conventions.md (frontend)*

```gherkin
Scenario: Form is keyboard-navigable
  Given the public form at /report
  When a user navigates using Tab key only (no mouse)
  Then all interactive elements (inputs, buttons) receive focus in logical order
  And focus indicator is visible (outline or highlight)
  
Scenario: Form has proper labels
  Given any text input field
  Then it has a visible <label> or aria-label
  And error messages are linked via aria-describedby
  
Scenario: Contrast meets AA minimum
  Given the form at /report
  When contrast is measured between text and background
  Then ratio is >= 4.5:1 for normal text
  And ratio is >= 3:1 for large text (18pt+)
@PRD-024 @frontend
```

---

#### PRD-025 — Incident data retention policy
The system MUST implement a data retention policy: incidents and audit events are kept for **12 months** from incident creation. After 12 months, incidents and their associated audit_events and attachments are automatically deleted via a daily scheduled job. Deletion is logged to an immutable archival table (for compliance audits). No manual UI delete option exists.

*Source: RODO Art. 5 ust. 1 lit. e (storage limitation) + conventions.md "Configuration access" (retention in settings)*

```gherkin
Scenario: Incident is retained for 12 months
  Given an incident created on 2025-05-10
  And current date is 2026-05-09 (11 months 30 days)
  When querying the database
  Then the incident still exists
  
Scenario: Incident is deleted after 12 months
  Given an incident created on 2025-05-10
  And current date is 2026-05-11 (12 months 1 day)
  When the daily retention job runs
  Then the incident is deleted
  And all its attachments and audit_events are deleted
  And one entry is added to archival_deletion_log with incident_id, deletion_date, retention_period=12_months
@PRD-025 @backend
```

---

### J. Conditional Validation & Auth Hardening

The PRDs below are **conditional validation rules** discovered during slice authoring. They reflect non-obvious form-schema invariants from `schema-formularza.md` §4 and auth-side guarantees from `architektura-szkic.md` §4. Each is testable in isolation by the relevant slice's BDD layer.

#### PRD-026 — Logout immediately revokes the refresh token
The system MUST revoke the admin's refresh token at the moment of logout. A revoked refresh token MUST NOT yield a new access token even if presented within its 7-day TTL. The revocation is persisted in `refresh_token` table (`revoked_at` set), and a subsequent refresh attempt returns HTTP 401.

*Source: architektura-szkic.md §4 "A07 Broken Auth"; benchmarks.md anti-pattern #1 (no replay window)*

```gherkin
Scenario: Logout revokes refresh token
  Given an active admin session with valid refresh token T
  When admin POST /api/auth/logout
  Then HTTP 204 is returned
  And the refresh cookie is cleared on the client
  And T is marked revoked_at=NOW() in refresh_token table
  And subsequent POST /api/auth/refresh with T returns HTTP 401
@PRD-026 @backend
```

---

#### PRD-027 — Refresh tokens stored only in httpOnly SameSite=Strict cookie
The system MUST set the refresh token exclusively as `Set-Cookie: refresh_token=<token>; HttpOnly; SameSite=Strict; Secure; Path=/api/auth`. The token MUST NOT be returned in JSON, accessible to JavaScript, or visible in localStorage/sessionStorage.

*Source: architektura-szkic.md §4 "A07 Broken Auth" + OWASP Auth Cheat Sheet*

```gherkin
Scenario: Login response sets httpOnly cookie only
  Given valid admin credentials
  When POST /api/auth/login succeeds
  Then response Set-Cookie header includes "HttpOnly", "SameSite=Strict", "Secure", "Path=/api/auth"
  And the JSON body contains access_token but NOT refresh_token
  And document.cookie in the browser cannot read refresh_token
@PRD-027 @backend
```

---

#### PRD-028 — Login timing-attack resistance
The login endpoint MUST return identical HTTP status, body shape, and timing (within statistical noise) regardless of whether the supplied email is unknown or the password is wrong. Internally this means the bcrypt verify is always performed (against a dummy hash if no user is found) so failure paths do not differ in latency.

*Source: architektura-szkic.md §4 "A04 Insecure Design"; benchmarks.md "anti-pattern: brak walidacji semantycznej"*

```gherkin
Scenario: Wrong password produces same response as unknown email
  Given an admin "alice@example.com" exists
  When POST /api/auth/login with wrong password for alice@example.com
  And POST /api/auth/login with any password for unknown@example.com
  Then both responses are HTTP 401 with body {"detail": "invalid_credentials"}
  And both responses have similar p99 latency (within 10ms)
@PRD-028 @backend
```

---

#### PRD-029 — Late submission requires delay justification
When the gap between `incident_detected_date` and `report_date` exceeds 72 hours, the form MUST require the reporter to fill `notification_delay_reason` (20–1000 chars). Backend validation rejects submissions that miss this field with HTTP 422 + field-level error. This codifies Art. 33 ust. 1 RODO ("uzasadnienie opóźnienia").

*Source: regulacje.md §2 (72h + uzasadnienie opóźnienia) + schema-formularza.md §D*

```gherkin
Scenario: Late submission without justification is rejected
  Given a form with incident_detected_date 4 days before report_date
  And notification_delay_reason is empty
  When POST /api/incidents
  Then response is HTTP 422
  And the error body locates "notification_delay_reason" as the failing field

Scenario: Late submission with justification succeeds
  Given the same form but notification_delay_reason="Forensic analysis took 4 days"
  When POST /api/incidents
  Then response is HTTP 201 with public_id
@PRD-029 @backend
```

---

#### PRD-030 — `breach_cause=OTHER` requires `breach_cause_detail`
When `breach_cause` enum is `OTHER`, the form MUST require `breach_cause_detail` (1–1000 chars). Other enum values MUST allow `breach_cause_detail` to be empty.

*Source: schema-formularza.md §E + §4 "Logika warunkowa"*

```gherkin
Scenario: OTHER cause without detail is rejected
  Given breach_cause=OTHER and breach_cause_detail=""
  When POST /api/incidents
  Then response is HTTP 422
  And error locates "breach_cause_detail"

Scenario: OTHER cause with detail accepted
  Given breach_cause=OTHER and breach_cause_detail="State-actor APT discovered post-mortem"
  When POST /api/incidents
  Then response is HTTP 201
@PRD-030 @backend
```

---

#### PRD-031 — `subjects_notified=FALSE` requires `subjects_notification_reason`
When `subjects_notified` is FALSE, the form MUST require `subjects_notification_reason` documenting the legal basis (e.g. "data was encrypted; no risk to subjects"). When TRUE, the field is optional.

*Source: regulacje.md §3 (Art. 34 ust. 3 wyjątki) + schema-formularza.md §G*

```gherkin
Scenario: subjects_notified=False without reason is rejected
  Given subjects_notified=FALSE and subjects_notification_reason=""
  When POST /api/incidents
  Then response is HTTP 422
  And error locates "subjects_notification_reason"
@PRD-031 @backend
```

---

#### PRD-032 — Identified mode requires reporter contact fields
When `reporter_anonymous=FALSE`, the form MUST require `reporter_first_name`, `reporter_last_name`, `reporter_email`, and `reporter_role`. When TRUE, these fields MUST be ignored even if supplied (stored as NULL in DB).

*Source: schema-formularza.md §B + §4*

```gherkin
Scenario: Identified mode without name is rejected
  Given reporter_anonymous=FALSE and reporter_last_name=""
  When POST /api/incidents
  Then response is HTTP 422
  And error locates "reporter_last_name"

Scenario: Anonymous mode strips identifying fields
  Given reporter_anonymous=TRUE and reporter_email="leaked@example.com"
  When POST /api/incidents
  Then response is HTTP 201
  And the persisted incident has reporter_email=NULL
@PRD-032 @backend
```

---

#### PRD-033 — `supervisory_authority_notified=TRUE` requires `supervisory_notification_date`
When the admin marks an incident as escalated to UODO (`supervisory_authority_notified=TRUE`), the system MUST require `supervisory_notification_date` (ISO date, ≤ today). When FALSE, the date is optional.

*Source: schema-formularza.md §H*

```gherkin
Scenario: Escalation without date is rejected
  Given an admin marks supervisory_authority_notified=TRUE without supervisory_notification_date
  When PATCH /api/incidents/AHE-2026-042
  Then response is HTTP 422
  And error locates "supervisory_notification_date"
@PRD-033 @backend
```

---

#### PRD-034 — DPO contact required when organisation has a DPO
The form MUST conditionally require contact fields based on `org_has_dpo`: when TRUE, `dpo_name` and `dpo_email` are required; when FALSE, `controller_contact_name` and `controller_contact_email` are required. Exactly one of the two contact blocks MUST be filled.

*Source: schema-formularza.md §C + Art. 33 ust. 3 lit. b*

```gherkin
Scenario: DPO mode requires DPO contact
  Given org_has_dpo=TRUE and dpo_email=""
  When POST /api/incidents
  Then response is HTTP 422
  And error locates "dpo_email"

Scenario: No-DPO mode requires controller contact
  Given org_has_dpo=FALSE and controller_contact_email=""
  When POST /api/incidents
  Then response is HTTP 422
  And error locates "controller_contact_email"
@PRD-034 @backend
```

---

### K. Lifecycle & Anonymisation

#### PRD-035 — Reporter IP is anonymised by nulling after 72 hours
The system MUST irreversibly anonymise reporter IP addresses (both `audit_event.actor_ip` and `incident.reporter_ip`) by setting them to NULL 72 hours after the respective event or incident creation. This is enforced by a daily scheduled job (`anonymise_old_ips`). Once set to NULL, the IP remains NULL in perpetuity and is unrecoverable. This satisfies RODO Art. 4(5) definition of anonymisation (irreversible).

*Source: regulacje.md §2 (72h deadline context) + RODO Art. 5 ust. 1 (data minimisation) + architektura-szkic.md §4 (A09 Security Logging) + design.md PRD-GAP-AL-04 (IP anonymisation strategy)*

```gherkin
Scenario: Reporter IP is stored at submission
  Given a reporter submits from IP 203.0.113.42
  When the incident is created with actor_ip = "203.0.113.42"
  Then the audit_event row has actor_ip = "203.0.113.42" in the database
  And the incident row has reporter_ip = "203.0.113.42" in the database
  
Scenario: IP is set to NULL after 72 hours
  Given an audit_event with actor_ip = "203.0.113.42" created at "2026-05-07 10:00 UTC"
  And an incident with reporter_ip = "203.0.113.42" created at "2026-05-07 10:00 UTC"
  And current time is "2026-05-10 10:01 UTC" (exactly 72 hours 1 minute later)
  When the scheduled anonymisation job runs
  Then audit_event.actor_ip is set to NULL
  And incident.reporter_ip is set to NULL
  And one audit_event of type=IP_ANONYMISED is created with payload count of affected rows
  
Scenario: Anonymised IP remains NULL in exports
  Given an incident > 72h with anonymised IP (NULL)
  When admin exports via GET /api/incidents/export.csv
  Then the CSV row for that incident shows reporter_ip as empty (NULL exported as blank)
  And admin viewing the detail via GET /api/incidents/{id} sees reporter_ip as NULL
@PRD-035 @backend
```

---

#### PRD-036 — Admin can soft-hide attachments from view while preserving audit trail
The system MUST allow an admin to hide an attachment from the standard list view (`GET /api/incidents/{public_id}/attachments`) without permanently deleting it. Hidden attachments remain in the database and the audit trail, making them recoverable for compliance audits. Hiding is performed via `PATCH /api/incidents/{public_id}/attachments/{attachment_id}` with body `{"is_hidden": true}`. Both hiding and un-hiding operations are audit-logged with type `ATTACHMENT_HIDDEN` or `ATTACHMENT_UNHIDDEN`.

*Source: schema-formularza.md §I (attachment field block) + docs/research/architektura-szkic.md §4 (File Upload; data retention) + PRD-025 (12-month retention; deletion must be logged) + design.md PRD-GAP-AT-01 (attachment lifecycle)*

```gherkin
Scenario: Admin hides an attachment from the list
  Given an incident AHE-2026-042 with 2 attachments
  When PATCH /api/incidents/AHE-2026-042/attachments/{id} with {"is_hidden": true}
  Then response is HTTP 200
  And attachment.is_hidden is set to TRUE in the database
  And subsequent GET /api/incidents/AHE-2026-042/attachments returns only 1 attachment (the hidden one excluded)
  And one audit_event of type=ATTACHMENT_HIDDEN is created with the attachment metadata in payload
  
Scenario: Admin can unhide an attachment
  Given a hidden attachment in incident AHE-2026-042
  When PATCH /api/incidents/AHE-2026-042/attachments/{id} with {"is_hidden": false}
  Then response is HTTP 200
  And attachment.is_hidden is set to FALSE
  And the attachment appears in the list again
  And one audit_event of type=ATTACHMENT_UNHIDDEN is created
  
Scenario: Hidden attachments are still deleted by retention job
  Given a hidden attachment created > 12 months ago
  And the daily retention job (enforce_retention) runs
  When the 12-month threshold is exceeded
  Then the hidden attachment row is deleted from the database
  And one archival_deletion_log entry records the deletion with retention_period=12_months
  And an audit_event of type=ARCHIVAL_DELETION is written
@PRD-036 @backend
```

---

## Non-Functional Requirements

### NFR-001 — API Performance
Response time (p95) for read endpoints (`GET /api/incidents`, `GET /api/incidents/{id}`, `GET /api/incidents/{id}/audit`) MUST be < 200 ms under load (100 RPS, 100 concurrent incidents). Measured via load testing (e.g. k6, Artillery). Excludes PDF/CSV generation endpoints (async acceptable).

*Source: architektura-szkic.md§1.2 "Uzasadnienie FastAPI"*

---

### NFR-002 — Frontend Performance & Accessibility Score
The public form (`/report`) and admin dashboard (`/admin/`) MUST achieve a Google Lighthouse score ≥ 90 across performance, accessibility, best practices, and SEO. Measured via CI on every push.

*Source: architektura-szkic.md Tydzień 6*

---

### NFR-003 — WCAG 2.1 AA Compliance
All user-facing pages MUST be WCAG 2.1 Level AA compliant (contrast, keyboard nav, labels, error association, focus visible). Tested via automated (axe-core) + manual (NVDA screen reader) checks.

*Source: schema-formularza.md §4*

---

### NFR-004 — Primary Language: Polish
All user-facing text, form labels, error messages, and helptext MUST be in Polish. English is acceptable for code comments, API documentation, and technical logs only.

*Source: CLAUDE.md and conventions.md*

---

## Out of Scope (v1)

- Multi-tenant deployment (single-organisation per instance).
- ePUAP or Profil Zaufany integration for direct UODO submission (manual export only).
- Advanced SLA/workflow engines (task assignment, escalation chains).
- SOC 2 / ISO 27001 evidence collection (Vanta-style continuous monitoring).
- SIEM/SOAR integration for automated incident detection.
- Public breach notification to affected persons (notify-the-reporter only).
- Blockchain/tamper-proof log (audit table suffices for v1).
- Multi-language support beyond Polish.

---

## Traceability Matrix

| PRD-### | Title | Source | Side | Slice (planned) |
|---|---|---|---|---|
| PRD-001 | Public form HTTP endpoint | schema-formularza.md §1; architektura-szkic.md | frontend, backend | incident-intake |
| PRD-002 | Anonymous vs. identified submission | schema-formularza.md §B | frontend, backend | incident-intake |
| PRD-003 | Art. 33 ust. 3 elements captured | regulacje.md §2; schema-formularza.md §3 | backend | incident-intake |
| PRD-004 | Staged submission (preliminary/complete/supplementary) | regulacje.md §2; schema-formularza.md §A; benchmarks.md | frontend, backend | incident-intake |
| PRD-005 | Public ID generation and return | schema-formularza.md §1A; benchmarks.md | frontend, backend | incident-intake |
| PRD-006 | Reporter email confirmation | schema-formularza.md §B; benchmarks.md | backend | incident-intake |
| PRD-007 | Admin login (bcrypt + JWT) | architektura-szkic.md §4 | backend | auth |
| PRD-008 | Admin list incidents with filters | benchmarks.md; architektura-szkic.md | backend | admin-review |
| PRD-009 | Admin views detail + audit timeline | architektura-szkic.md; benchmarks.md | backend | admin-review |
| PRD-010 | Status change audit-logged | schema-formularza.md §A; benchmarks.md | backend | admin-review |
| PRD-011 | Admin internal notes | benchmarks.md | backend | admin-review |
| PRD-012 | ENISA risk score computation | regulacje.md §6; schema-formularza.md §G; benchmarks.md | backend | risk-assessment |
| PRD-013 | Admin attachment upload (validated, secure) | schema-formularza.md §I; architektura-szkic.md | backend | attachments |
| PRD-014 | Export register as CSV | schema-formularza.md; architektura-szkic.md | backend | export |
| PRD-015 | Export UODO draft as PDF | regulacje.md §5; schema-formularza.md §3; benchmarks.md | backend | export |
| PRD-016 | Reporter IP anonymised after 72h | regulacje.md §2; RODO Art. 5; architektura-szkic.md | backend | kernel |
| PRD-017 | Rate limit on POST /api/incidents (10/min) | architektura-szkic.md §4; OWASP | backend | incident-intake |
| PRD-018 | Rate limit on POST /api/auth/login (5/min) | architektura-szkic.md §4 | backend | auth |
| PRD-019 | Audit log immutable (all admin actions) | regulacje.md §4; architektura-szkic.md | backend | audit-log |
| PRD-020 | Audit log read-only endpoints | RODO Art. 32; architektura-szkic.md | backend | audit-log |
| PRD-021 | Security headers (HSTS, CSP, X-Frame-Options) | architektura-szkic.md §4; OWASP | backend | kernel |
| PRD-022 | GDPR consent + declaration checkboxes | schema-formularza.md §J; RODO Art. 6 | frontend, backend | incident-intake |
| PRD-023 | Internal breach register (Art. 33 ust. 5) | regulacje.md §4; schema-formularza.md | backend | kernel, admin-review |
| PRD-024 | WCAG 2.1 AA accessibility | schema-formularza.md §4 | frontend | incident-intake, admin-review |
| PRD-025 | Data retention policy (12 months) | RODO Art. 5; conventions.md | backend | kernel |
| PRD-035 | Reporter IP anonymised by nulling after 72h | regulacje.md §2; RODO Art. 5; architektura-szkic.md §4 | backend | audit-log |
| PRD-036 | Admin soft-hides attachments (not delete) | schema-formularza.md §I; architektura-szkic.md §4; PRD-025 | backend | attachments |

---

## Notes for Implementation

1. **OpenSpec Alignment:** Each PRD maps to one or more OpenSpec changes. The change's `specs.md` shall include Gherkin scenarios tagged with the corresponding `@PRD-###` ID(s).

2. **Acceptance Test Coverage:** Every PRD MUST have at least one passing acceptance test. The CI script `scripts/check_acceptance_coverage.py` will fail if a PRD is orphaned (no test) or if a test references a non-existent PRD.

3. **Research Binding:** Each PRD cites at least one research document (`docs/research/`). OpenSpec proposals that reference a PRD MUST cite the same research source or justify deviations.

4. **Slices vs. Kernel:** Most PRDs map to a slice (incident-intake, auth, admin-review, etc.); some span the kernel (security headers, config, audit foundation). The kernel houses cross-cutting concerns; slices handle domain logic.

5. **Language:** PRD bodies and Gherkin scenarios are in **English** (matching codebase conventions). Form UI and user-facing messaging are **Polish**.

6. **Polish Organisation Context:** The app is built for Polish organisations subject to GDPR + UODO supervision. Art. 33 deadline is 72 hours; UODO submission is via `biznes.gov.pl` e-service. This context is embedded in the PRD throughout.

---

**Last updated:** 2026-05-10  
**Version:** 1.1 — Live  
**Status:** All 36 PRDs defined (including PRD-035, PRD-036); acceptance tests in progress.
