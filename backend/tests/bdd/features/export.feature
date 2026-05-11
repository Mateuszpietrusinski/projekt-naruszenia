Feature: CSV register dump and UODO ZSI PDF draft export
  Translation of openspec/changes/slice-export/specs/export.md. Each scenario
  exercises the export router via FastAPI's TestClient with fake driven
  adapters; the audit log is in-memory.

  @PRD-014 @backend
  Scenario: Admin exports the full register as CSV
    Given 3 stored incidents for export
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/export.csv
    Then the export response status code is 200
    And the export response header "content-type" starts with "text/csv"
    And the export response header "content-disposition" contains "attachment"
    And the export response header "content-disposition" contains "incident-register-"
    And the first export response line is the CSV header
    And the export response body contains 4 lines
    And exactly one audit_event of type "EXPORT_CSV" is written
    And the audit_event payload includes "row_count" equal to 3
    And the audit_event actor_id equals "11111111-1111-1111-1111-111111111111"
    And the audit_event actor_ip equals "10.0.0.1"

  @PRD-014 @backend
  Scenario: Anonymous reports mask the reporter email in the CSV
    Given a stored anonymous incident "AHE-2026-002" with null reporter_email
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/export.csv
    Then the export response status code is 200
    And the CSV row for "AHE-2026-002" has reporter_email equal to "[anonymous]"

  @PRD-014 @backend
  Scenario: CSV export without Authorization header is rejected
    Given 5 stored incidents for export
    And no Authorization header is present
    When the request is sent to GET /api/incidents/export.csv
    Then the export response status code is 401
    And no audit_event of type "EXPORT_CSV" is written

  @PRD-014 @backend
  Scenario: Export of an empty register returns only the header row
    Given the incident register is empty
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/export.csv
    Then the export response status code is 200
    And the export response body contains 1 line
    And exactly one audit_event of type "EXPORT_CSV" is written
    And the audit_event payload includes "row_count" equal to 0

  @PRD-014 @backend
  Scenario: Multi-valued breach_type is rendered as a semicolon-joined string
    Given a stored incident "AHE-2026-077" with multi-value breach_type
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/export.csv
    Then the CSV row for "AHE-2026-077" has breach_type equal to "CONFIDENTIALITY;INTEGRITY"

  @PRD-015 @backend
  Scenario: Admin generates the UODO ZSI PDF draft for one incident
    Given a stored incident "AHE-2026-042" with all sections filled
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
    Then the export response status code is 200
    And the export response header "content-type" equals "application/pdf"
    And the export response header "content-disposition" contains "attachment"
    And the export response header "content-disposition" contains "uodo-draft-AHE-2026-042.pdf"
    And the export response body bytes start with "%PDF"
    And exactly one audit_event of type "EXPORT_PDF" is written
    And the audit_event payload includes "incident_public_id" equal to "AHE-2026-042"
    And the audit_event actor_id equals "11111111-1111-1111-1111-111111111111"

  @PRD-015 @backend
  Scenario: The PDF renderer is called with the five mandated UODO ZSI sections
    Given a stored incident "AHE-2026-042" with all sections filled
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
    Then the PdfRenderer received a document with sections "dane_administratora,charakter_naruszenia,kategorie_danych,ocena_ryzyka,dzialania_naprawcze"
    And the rendered document public_id equals "AHE-2026-042"
    And the rendered document generated_at equals the frozen clock value

  @PRD-015 @backend
  Scenario: PDF request for an unknown incident returns 404
    Given no incident exists with public_id "AHE-2026-999"
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/AHE-2026-999/export-uodo-draft.pdf
    Then the export response status code is 404
    And the export response body contains "Incident not found"
    And no audit_event of type "EXPORT_PDF" is written

  @PRD-015 @backend
  Scenario: PDF export without Authorization header is rejected
    Given a stored incident "AHE-2026-042" with all sections filled
    And no Authorization header is present
    When the request is sent to GET /api/incidents/AHE-2026-042/export-uodo-draft.pdf
    Then the export response status code is 401
    And no audit_event of type "EXPORT_PDF" is written

  @PRD-015 @backend
  Scenario: PDF generated_at value flows through the document into the rendered template
    Given a stored incident "AHE-2026-042" with all sections filled
    And the system clock is frozen at "2026-05-11T14:22:00+00:00"
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/AHE-2026-042/export-uodo-draft.pdf
    Then the rendered document generated_at equals "2026-05-11T14:22:00+00:00"
    And the rendered template contains the substring "2026-05-11T14:22:00"
    And the rendered template contains the substring "Generated by"

  @PRD-014 @backend
  Scenario: Each CSV export writes its own audit event
    Given 1 stored incident for export
    And an authenticated admin with id "11111111-1111-1111-1111-111111111111" and IP "10.0.0.1"
    When the admin GETs /api/incidents/export.csv twice
    Then both export responses have status 200
    And exactly 2 audit_events of type "EXPORT_CSV" are written
    And every EXPORT_CSV audit_event payload has row_count equal to 1
