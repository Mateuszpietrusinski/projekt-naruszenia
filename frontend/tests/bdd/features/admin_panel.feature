Feature: Admin panel — login, dashboard, detail, PATCH, audit timeline
  As a Data Protection Officer
  I want to triage and update breach incidents from a web console
  So that the controller meets GDPR Art. 33 / 34 obligations.

  @PRD-007 @PRD-026 @PRD-027 @frontend
  Scenario: Admin logs in and lands on the dashboard
    Given the admin opens "/admin/login"
    And valid credentials "dpo@example.com" / "Sup3rS3cret!" are registered with slice-auth
    When the admin fills the email and password fields
    And the admin clicks "Zaloguj"
    Then the POST /api/auth/login request is sent with credentials: "include"
    And the access_token is stored in AuthContext in memory only
    And localStorage.length equals 0
    And document.cookie does NOT contain "refresh_token" (HttpOnly is honoured)

  @PRD-007 @frontend
  Scenario: Wrong password keeps the admin on the login page with an error
    Given the admin opens "/admin/login"
    When the admin submits the form with "dpo@example.com" and "wrong"
    And POST /api/auth/login responds 401 invalid_credentials
    Then the form remains visible
    And an inline error reads "Nieprawidłowy email lub hasło"

  @PRD-008 @frontend
  Scenario: Dashboard renders 5 incidents with default filters
    Given an authenticated admin
    And GET /api/incidents returns 5 items with mixed statuses
    When the admin opens "/admin"
    Then the table renders 5 rows
    And each row shows public_id, a coloured StatusBadge, a RiskLevelPill, report_date, and org_name

  @PRD-008 @frontend
  Scenario: Anonymous reporter renders localised placeholder
    Given an incident with reporter_anonymous=true and reporter_email=null
    When the row renders on "/admin"
    Then the reporter_email cell shows "[anonimowy]"
    And the cell carries aria-label="Zgłoszenie anonimowe"

  @PRD-009 @PRD-023 @frontend
  Scenario: Detail page renders all sections for AHE-2026-042
    Given an authenticated admin
    And GET /api/incidents/AHE-2026-042 returns a fully populated detail with 3 audit_events
    When the admin opens "/admin/incidents/AHE-2026-042"
    Then the header shows public_id "AHE-2026-042", a StatusBadge, and a RiskLevelPill
    And the AuditTimeline lists 3 entries
    And the AuditTimeline has no edit, PATCH, or delete affordances

  @PRD-010 @PRD-019 @frontend
  Scenario: Admin escalates an incident to UODO and the timeline updates
    Given an authenticated admin on "/admin/incidents/AHE-2026-042"
    And the incident is currently status=IN_REVIEW
    When the admin selects status "ESCALATED_UODO" and submits the form
    And PATCH /api/incidents/AHE-2026-042 returns 200 with the new state
    Then the header StatusBadge re-renders as ESCALATED_UODO

  @PRD-011 @PRD-019 @frontend
  Scenario: Admin adds an internal note
    Given an authenticated admin on "/admin/incidents/AHE-2026-011"
    When the admin types "Potwierdzone naruszenie." into the note textarea
    And submits the PATCH form
    And PATCH /api/incidents/AHE-2026-011 returns 200
    Then the AuditTimeline gains a NOTE_ADDED entry whose payload preview shows "Potwierdzone naruszenie."

  @PRD-010 @P1.4 @frontend
  Scenario: Two admins edit the same incident — second one sees a conflict picker
    Given an authenticated admin on "/admin/incidents/AHE-2026-042" with ETag "1"
    When PATCH /api/incidents/AHE-2026-042 returns 409 with current_version=2, current_state={"status":"IN_REVIEW"}, submitted_state={"status":"ESCALATED_UODO"}
    Then the IncidentPatchForm renders a conflict resolver
    And the conflict row "status" shows server="IN_REVIEW" and mine="ESCALATED_UODO"
    And the row exposes radios "Zachowaj serwerową wartość" and "Użyj mojej"

  @PRD-010 @P1.4 @frontend
  Scenario: Choosing "mine" re-submits with If-Match using the new version
    Given a conflict surface on "/admin/incidents/AHE-2026-042" with current_version=2
    When the admin selects "Użyj mojej" for the status row and submits the conflict resolver
    Then a new PATCH is sent with If-Match: "2"
    And the body composed for the retry equals {"status":"ESCALATED_UODO"}

  @PRD-006 @P1.10 @frontend
  Scenario: A request in flight during logout cannot resurrect the session
    Given the apiFetch logout latch is set to true
    When a GET /api/incidents call resolves with 401 token_expired
    Then no POST /api/auth/refresh is issued by apiFetch
    And the inflight request resolves to an unauthorized error
    And the redirect-to-login event is emitted at least once

  @PRD-006 @P1.10 @frontend
  Scenario: Latch is released after logout so a fresh login can write a new token
    Given the apiFetch logout latch is set to false
    When apiFetch is called against an endpoint returning 200 with an access_token
    Then setAccessToken receives the new token without latch interference

  @PRD-013 @P1.6 @frontend
  Scenario: Timeline renders ATTACHMENT_DOWNLOADED rows (first-class + legacy fallback)
    Given an authenticated admin on "/admin/incidents/AHE-2026-077" with one first-class ATTACHMENT_DOWNLOADED row and one legacy INCIDENT_UPDATED row whose payload.kind="ATTACHMENT_DOWNLOADED"
    Then both rows render the "Pobrano plik" label
    And both rows show the original filename payload
