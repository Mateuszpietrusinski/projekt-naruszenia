## ADDED Requirements

### Requirement: CSV export escapes cells starting with formula-prefix characters

The CSV register builder SHALL prefix any cell value whose first character is one of `=`, `+`, `-`, `@`, `\t`, `\r` with a single `'` (apostrophe) before emission. This follows OWASP "CSV Injection" mitigation guidance and prevents arbitrary formula evaluation when the file is opened in Microsoft Excel, LibreOffice Calc, or Google Sheets. The escape SHALL apply uniformly to every column, not only to admin-typed free-text fields, because future schema additions can introduce new free-text columns and a column-by-column allowlist is easy to forget.

#### Scenario: An admin note starting with = is escaped on export

- **WHEN** an incident has `internal_note = "=cmd|'/c calc'!A1"`
- **AND** the admin requests `GET /api/incidents/export.csv`
- **THEN** the response is HTTP 200 with `Content-Type: text/csv`
- **AND** the corresponding cell in the CSV body is exactly `"'=cmd|'/c calc'!A1"` (apostrophe prefix preserved through CSV quoting)
- **AND** opening the file in Excel renders the cell as text starting with `=`, NOT as a formula

#### Scenario: Cells with safe leading characters are not modified

- **WHEN** an incident has `org_name = "ACME Sp. z o.o."`
- **THEN** the CSV cell is exactly `"ACME Sp. z o.o."` with no apostrophe prefix

#### Scenario: ISO date-like cells starting with a digit are not modified

- **WHEN** the row's `report_date` formats to `"2026-05-11T10:00:00+00:00"`
- **THEN** the CSV cell is unchanged (the leading character is a digit, not a formula-prefix character)

---

### Requirement: Export endpoints are rate-limited per authenticated session

`GET /api/incidents/export.csv` AND `GET /api/incidents/{public_id}/export-uodo-draft.pdf` SHALL be decorated with the project's slowapi limiter at 30 requests per minute per client IP in production (300/minute in development). A request that exceeds the limit SHALL receive HTTP 429 with `Retry-After` header and `{"detail":"rate_limited"}` body, AND SHALL NOT trigger the underlying export use case (no `EXPORT_*` audit event written for the throttled attempt).

#### Scenario: 31 CSV exports in one minute — 31st is throttled

- **WHEN** an authenticated admin issues 30 `GET /api/incidents/export.csv` requests within a 60-second window
- **AND** the 31st request from the same client IP arrives within the same window
- **THEN** the 31st response is HTTP 429
- **AND** the response carries a `Retry-After` header
- **AND** the body is `{"detail":"rate_limited"}`
- **AND** no `EXPORT_REGISTER_CSV` audit event is written for the 31st attempt

#### Scenario: PDF export shares the same per-IP bucket

- **WHEN** an admin has exhausted the 30/minute budget via CSV exports
- **AND** a 31st request arrives at the PDF endpoint within the same window
- **THEN** the PDF request also receives HTTP 429 (the bucket is per-IP, not per-endpoint)
