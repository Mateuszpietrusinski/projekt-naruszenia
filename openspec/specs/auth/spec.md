---
side: backend
slice: auth
covers:
  - PRD-007
  - PRD-018
  - PRD-019
  - PRD-026
  - PRD-027
  - PRD-028
---

# Capability spec — `auth`

Admin authentication: login, refresh, logout. Single role (`admin`). Refresh tokens are revocable
(see `RefreshTokenStore` in design.md). Rate-limit on login at 5 req/min/IP. Login is timing-
attack resistant: `verify_password` always runs, regardless of whether the email is found.

Each scenario is executable via `pytest-bdd` once translated into
`backend/tests/bdd/features/auth.feature` + matching steps. Tags drive
`scripts/check_prd_traceability.py`.

---

## Scenario 1 — Successful admin login

```gherkin
Scenario: Successful admin login
  Given an admin "alice@example.com" with bcrypt password hash for "Sup3rS3cret!"
  And the admin is_active=TRUE
  When POST /api/auth/login with {"email":"alice@example.com","password":"Sup3rS3cret!"}
  Then response is HTTP 200
  And response body contains "access_token" (a non-empty JWT)
  And response body contains "expires_in" (≈ 900 seconds)
  And Set-Cookie header sets refresh_token with HttpOnly, SameSite=Strict, Secure, Path=/api/auth
  And admin.last_login_at is updated to the request timestamp
  And one audit_event of type LOGIN_SUCCESS is written with actor_id=alice.id
@PRD-007 @PRD-019 @PRD-027 @backend
```

## Scenario 2 — Login with wrong password

```gherkin
Scenario: Login with wrong password
  Given an admin "alice@example.com" with bcrypt password hash for "Sup3rS3cret!"
  When POST /api/auth/login with {"email":"alice@example.com","password":"wrong"}
  Then response is HTTP 401
  And response body is {"detail":"invalid_credentials"}
  And no Set-Cookie header is returned
  And admin.last_login_at is NOT updated
  And one audit_event of type LOGIN_FAILURE is written
@PRD-007 @PRD-019 @PRD-028 @backend
```

## Scenario 3 — Login with unknown email (timing-attack resistance)

```gherkin
Scenario: Unknown email returns same shape as wrong password
  Given no admin with email "nobody@example.com" exists
  When POST /api/auth/login with {"email":"nobody@example.com","password":"anything"}
  Then response is HTTP 401
  And response body is {"detail":"invalid_credentials"}
  And the response time is within 10ms of the wrong-password response (Scenario 2)
  And one audit_event of type LOGIN_FAILURE is written (with actor_id=NULL)
@PRD-007 @PRD-028 @backend
```

## Scenario 4 — Login with inactive account

```gherkin
Scenario: Inactive account is forbidden
  Given an admin "bob@example.com" with valid password but is_active=FALSE
  When POST /api/auth/login with valid credentials
  Then response is HTTP 403
  And response body is {"detail":"account_inactive"}
  And no tokens are issued
@PRD-007 @backend
```

## Scenario 5 — Successful token refresh

```gherkin
Scenario: Refresh token yields a new access token
  Given an active admin session with valid refresh token T (not expired, not revoked)
  When POST /api/auth/refresh with refresh_token cookie
  Then response is HTTP 200
  And response body contains a new "access_token"
  And the refresh cookie remains unchanged (no rotation in v1)
@PRD-007 @backend
```

## Scenario 6 — Refresh with expired refresh token

```gherkin
Scenario: Expired refresh token is rejected
  Given a refresh token T whose exp claim is in the past
  When POST /api/auth/refresh with T as cookie
  Then response is HTTP 401
  And response body is {"detail":"invalid_refresh_token"}
  And one audit_event of type REFRESH_FAILURE is written
@PRD-007 @PRD-019 @backend
```

## Scenario 7 — Refresh with revoked token (post-logout replay)

```gherkin
Scenario: Revoked refresh token is rejected even if not expired
  Given a refresh token T issued today
  And T was revoked via prior logout
  When POST /api/auth/refresh with T as cookie
  Then response is HTTP 401
  And response body is {"detail":"invalid_refresh_token"}
  And no new access token is issued
@PRD-007 @PRD-026 @backend
```

## Scenario 8 — Successful logout

```gherkin
Scenario: Logout clears cookie and revokes refresh token
  Given an active admin session with valid refresh token T
  When POST /api/auth/logout with T as cookie
  Then response is HTTP 204
  And Set-Cookie header clears refresh_token (Max-Age=0 or expired)
  And T is marked revoked_at=NOW() in refresh_token table
  And one audit_event of type LOGOUT is written with actor_id=alice.id
  And subsequent POST /api/auth/refresh with T returns HTTP 401
@PRD-007 @PRD-019 @PRD-026 @backend
```

## Scenario 9 — Logout with no refresh cookie (idempotent)

```gherkin
Scenario: Logout without cookie is a no-op success
  Given a request with no refresh_token cookie
  When POST /api/auth/logout
  Then response is HTTP 204
  And no audit_event is written
@PRD-007 @backend
```

## Scenario 10 — Login rate limit enforced

```gherkin
Scenario: Sixth login attempt from same IP within 60 seconds is rate-limited
  Given 5 prior POST /api/auth/login requests from IP 203.0.113.7 within the last 60 seconds
  When a 6th POST /api/auth/login arrives from 203.0.113.7
  Then response is HTTP 429
  And response includes a Retry-After header
  And no audit_event is written for this attempt
@PRD-018 @backend
```

## Scenario 11 — Login body validation: missing password

```gherkin
Scenario: Missing password field is rejected at the boundary
  Given POST /api/auth/login with body {"email":"alice@example.com"}
  When the request is dispatched
  Then response is HTTP 422
  And error body locates "password" as the failing field
  And no audit_event is written
@PRD-007 @backend
```

## Scenario 12 — Login body validation: extra fields forbidden

```gherkin
Scenario: Mass-assignment guard rejects extra fields
  Given POST /api/auth/login with body {"email":"alice@example.com","password":"x","is_active":true}
  When the Pydantic model_config sets extra="forbid"
  Then response is HTTP 422
  And error body locates "is_active" as a forbidden field
@PRD-007 @backend
```

## Scenario 13 — Refresh without cookie

```gherkin
Scenario: Refresh request without cookie is unauthenticated
  Given a request with no refresh_token cookie and no Authorization header
  When POST /api/auth/refresh
  Then response is HTTP 401
  And response body is {"detail":"missing_refresh_token"}
@PRD-007 @backend
```

---

<!-- chore-quality-pass (2026-05-11) -->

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
