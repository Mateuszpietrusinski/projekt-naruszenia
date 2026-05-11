## ADDED Requirements

### Requirement: POST /api/auth/login is rate-limited per PRD-018

The login endpoint SHALL be decorated with the project's slowapi limiter at a per-IP rate of 5 requests per minute in production and 50 requests per minute in development (to avoid impeding manual testing). The limiter SHALL be wired in `app.state` in BOTH development and production composition, not only production. A request that exceeds the limit SHALL receive HTTP 429 with a `Retry-After` header (integer seconds) AND a JSON body `{"detail":"rate_limited"}`.

#### Scenario: Sixth login attempt within one minute is throttled in production

- **WHEN** five `POST /api/auth/login` requests arrive from the same client IP within a 60-second window
- **AND** a sixth request from the same IP arrives within the same window
- **THEN** the sixth response is HTTP 429
- **AND** the response carries a `Retry-After` header whose value is a positive integer
- **AND** the response body is `{"detail":"rate_limited"}`
- **AND** the request reaches neither the password verifier nor the audit log (no `ADMIN_LOGIN_FAILURE` event is written for the throttled attempt)

#### Scenario: Limiter is wired in development too

- **WHEN** the FastAPI app starts with `NARUSZENIA_ENV=development`
- **THEN** `app.state.limiter` is a registered `slowapi.Limiter` instance
- **AND** the login route carries the `@limiter.limit("50/minute")` decorator

#### Scenario: Different IPs do not share the bucket

- **WHEN** client A exhausts its 5/min budget
- **AND** client B (different IP) submits a first login attempt within the same window
- **THEN** client B's request reaches the password verifier and returns its real status (200, 401, or 422 — not 429)
