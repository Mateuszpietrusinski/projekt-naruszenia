Feature: Public breach-report form
  As an external reporter
  I want to file a GDPR Art. 33 breach report at /report
  So that the controller's DPO can triage it.

  @PRD-001 @frontend
  Scenario: Visitor reaches /report without a login prompt
    Given the visitor opens the breach-report form
    Then the document contains a heading "Formularz zgłoszenia"
    And no login form is rendered
    And the form contains at least 30 labelled inputs

  @PRD-002 @frontend
  Scenario: Anonymous toggle hides identifying fields
    Given the visitor opens the breach-report form
    When the visitor sets reporter_anonymous to ON
    Then the inputs reporter_first_name, reporter_last_name, reporter_email and reporter_role are not in the DOM

  @PRD-002 @PRD-032 @frontend
  Scenario: Identified toggle reveals required identity fields
    Given the visitor opens the breach-report form
    When the visitor sets reporter_anonymous to OFF
    Then the inputs reporter_first_name, reporter_last_name, reporter_email and reporter_role are visible
    And each of those four inputs carries aria-required="true"

  @PRD-004 @frontend
  Scenario: Report type select renders three staged options
    Given the visitor opens the breach-report form
    Then the report_type select contains options PRELIMINARY, COMPLETE and SUPPLEMENTARY
    And the initial selected option is COMPLETE

  @PRD-005 @frontend
  Scenario: Successful submission renders public_id prominently
    Given the visitor opens the breach-report form
    And the backend will return 201 with public_id "AHE-2026-042"
    When the visitor submits a fully valid form
    Then the confirmation view is rendered
    And the text "AHE-2026-042" is visible inside a code element labelled "numer zgłoszenia"
    And a button labelled "Skopiuj numer zgłoszenia" is present

  @PRD-022 @frontend
  Scenario: Submit button is disabled until both Section J checkboxes are checked
    Given the visitor opens the breach-report form
    Then the submit button is rendered with the disabled attribute
    And the submit button does not have aria-disabled attribute

  @PRD-024 @frontend
  Scenario: Every input has a programmatic label
    Given the visitor opens the breach-report form
    Then every input has an associated label or aria-label
    And every fieldset contains a legend element
