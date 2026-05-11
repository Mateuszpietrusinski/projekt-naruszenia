## ADDED Requirements

### Requirement: Admin incident-detail renders enum values as Polish short labels

`<IncidentSections>` SHALL translate every backend enum value into a short Polish label before display. Affected fields: `report_type`, `reporter_role`, `breach_type` (array), `breach_cause`, `incident_detection_source`, `affected_persons_categories` (array), `data_categories` (array), `consequences` (array). The raw `SCREAMING_SNAKE_CASE` identifiers SHALL NOT appear in the rendered DOM for these fields under any normal flow. When the backend returns a value the dictionary does not recognise, the UI SHALL fall back to the raw string AND log one `console.warn` per unknown value per session (development builds only).

#### Scenario: breach_type CONFIDENTIALITY renders as Polish short label

`@PRD-009 @frontend`

- **WHEN** the detail page receives a payload with `breach_type=["CONFIDENTIALITY"]`
- **THEN** the rendered "Typ naruszenia" cell contains the substring "Naruszenie poufności"
- **AND** the rendered DOM does NOT contain the substring "CONFIDENTIALITY" for that cell

#### Scenario: Array of breach_type values renders as comma-separated Polish labels

`@PRD-009 @frontend`

- **WHEN** the detail page receives `breach_type=["CONFIDENTIALITY", "AVAILABILITY"]`
- **THEN** the rendered cell value is `"Naruszenie poufności, Naruszenie dostępności"`
- **AND** the order of the labels matches the order of the input array

#### Scenario: report_type and breach_cause render as Polish short labels

`@PRD-009 @frontend`

- **WHEN** the detail page receives `report_type="PRELIMINARY"` AND `breach_cause="HUMAN_ERROR"`
- **THEN** the "Typ zgłoszenia" cell contains "Wstępne" (or equivalent short Polish phrase)
- **AND** the "Przyczyna" cell contains "Błąd ludzki" (or equivalent short Polish phrase)
- **AND** neither cell contains the substring `"PRELIMINARY"` or `"HUMAN_ERROR"` in the rendered DOM

#### Scenario: Unknown enum value falls back to the raw string with a dev console warning

`@PRD-009 @frontend`

- **WHEN** the detail page receives `breach_cause="UNKNOWN_FUTURE_VALUE"` (a value the dictionary does not recognise)
- **THEN** the rendered "Przyczyna" cell contains the literal string `"UNKNOWN_FUTURE_VALUE"`
- **AND** in a development build the browser console contains exactly one `console.warn` mentioning `"UNKNOWN_FUTURE_VALUE"`
- **AND** the page does not crash and other sections render normally

#### Scenario: null or missing enum value renders as the standard placeholder

`@PRD-009 @frontend`

- **WHEN** the detail page receives `breach_cause=null`
- **THEN** the "Przyczyna" cell renders the same em-dash placeholder used elsewhere for null fields
- **AND** no console warning is emitted (null is an expected, supported state)
