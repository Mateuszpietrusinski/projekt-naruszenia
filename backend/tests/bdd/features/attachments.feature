Feature: Attachments — admin upload, MIME validation, soft-hide, audit fan-out
  Translation of openspec/specs/attachments/spec.md (legacy
  ``## Scenario NN —`` grammar) into executable pytest-bdd scenarios.
  Each scenario tags PRD-013 (upload + validate + download) or
  PRD-036 (soft-hide / un-hide audit fan-out).

  @PRD-013 @backend
  Scenario: Admin uploads a valid PDF and the attachment is created with one audit event
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    When the admin POSTs a 1024-byte file "evidence.pdf" with content-type "application/pdf"
    Then the attachment response status code is 201
    And the attachment response body field "filename_original" equals "evidence.pdf"
    And the attachment response body field "mime_type" equals "application/pdf"
    And exactly 1 attachment row exists for that incident
    And exactly one attachment audit_event of type "ATTACHMENT_UPLOADED" is written

  @PRD-013 @backend
  Scenario: A file whose magic bytes do not match the claimed MIME is rejected with 415
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "text/html"
    And the upload constraints allow 5 files per incident at 10 MB each
    When the admin POSTs a 1024-byte file "document.pdf" with content-type "application/pdf"
    Then the attachment response status code is 415
    And no attachment row exists for that incident
    And no attachment audit_event is written

  @PRD-013 @backend
  Scenario: A file exceeding the per-file size cap is rejected with 413
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    When the admin POSTs a 12000000-byte file "huge.pdf" with content-type "application/pdf"
    Then the attachment response status code is 413
    And no attachment row exists for that incident
    And no attachment audit_event is written

  @PRD-013 @backend
  Scenario: A public_id containing path traversal markers is rejected at the HTTP layer
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    When the admin POSTs an upload with traversal public_id "..foo-passwd"
    Then the attachment response status code is 400
    And no attachment row exists for that incident
    And no attachment audit_event is written

  @PRD-013 @backend
  Scenario: The 6th attachment on an incident already holding 5 is rejected with 409
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    And the incident already has 5 attachments
    When the admin POSTs a 1024-byte file "extra.pdf" with content-type "application/pdf"
    Then the attachment response status code is 409
    And the attachment response body contains "maximum number of attachments reached"
    And no attachment audit_event is written

  @PRD-013 @backend
  Scenario: Downloading an existing attachment streams the bytes and writes ATTACHMENT_DOWNLOADED
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    And the admin uploads a 256-byte file "report.pdf" with content-type "application/pdf"
    When the admin downloads the just-uploaded attachment
    Then the attachment response status code is 200
    And the attachment response header "content-type" equals "application/pdf"
    And the attachment response header "content-disposition" contains "report.pdf"
    And exactly one attachment audit_event of type "ATTACHMENT_DOWNLOADED" is written

  @PRD-013 @PRD-020 @backend
  Scenario: ATTACHMENT_DOWNLOADED event_type is first-class (no payload.kind indirection)
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    And the admin uploads a 256-byte file "report.pdf" with content-type "application/pdf"
    When the admin downloads the just-uploaded attachment
    Then the attachment response status code is 200
    And the appended download audit_event has event_type "ATTACHMENT_DOWNLOADED"
    And the appended download audit_event payload has key "attachment_id"
    And the appended download audit_event payload has key "original_filename"
    And the appended download audit_event payload does not have key "kind"

  @PRD-036 @backend
  Scenario: Admin hides an attachment and one audit row is written
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    And the admin uploads a 256-byte file "evidence.pdf" with content-type "application/pdf"
    When the admin PATCHes the attachment with is_hidden true
    Then the attachment response status code is 200
    And the attachment response body field "is_hidden" equals true
    And exactly one attachment audit_event of type "ATTACHMENT_HIDDEN" is written

  @PRD-036 @backend
  Scenario: Admin un-hides a previously hidden attachment and one audit row is written
    Given a stored incident "AHE-2026-042"
    And an authenticated admin uploads to that incident
    And the MIME detector returns "application/pdf"
    And the upload constraints allow 5 files per incident at 10 MB each
    And the admin uploads a 256-byte file "evidence.pdf" with content-type "application/pdf"
    And the admin has hidden the attachment
    When the admin PATCHes the attachment with is_hidden false
    Then the attachment response status code is 200
    And the attachment response body field "is_hidden" equals false
    And exactly one attachment audit_event of type "ATTACHMENT_UNHIDDEN" is written
