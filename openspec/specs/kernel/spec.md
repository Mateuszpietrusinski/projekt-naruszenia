---
side: backend
---

# Spec: kernel

Executable BDD scenarios for all kernel-foundation additions. Tags reference
`docs/prd.md` PRD IDs or `@KERNEL` where the scenario covers pure
infrastructure with no traceable PRD entry.

---

## Scenario 1 — PublicId factory: sequential generation within a year

```gherkin
@KERNEL
Scenario: PublicId factory generates AHE-YYYY-NNN deterministically per year sequence
  Given the current year is 2026
  And the last sequence number for 2026 is 0
  When next_public_id is called with year=2026 and last_seq=0
  Then the result is "AHE-2026-001"
  When next_public_id is called with year=2026 and last_seq=41
  Then the result is "AHE-2026-042"
  When next_public_id is called with year=2027 and last_seq=0
  Then the result is "AHE-2027-001"
```

---

## Scenario 2 — PublicId factory: invalid inputs raise ValueError

```gherkin
@KERNEL
Scenario: PublicId factory rejects invalid sequence inputs
  When next_public_id is called with year=2026 and last_seq=-1
  Then a ValueError is raised
  When next_public_id is called with year=2026 and last_seq=999
  Then a ValueError is raised
  When next_public_id is called with year=1999 and last_seq=0
  Then a ValueError is raised
```

---

## Scenario 3 — bcrypt: hash and verify roundtrip

```gherkin
@PRD-007
Scenario: bcrypt hash and verify roundtrip succeeds for a correct password
  Given a plain-text password "S3cr3t!Pass"
  When hash_password is called with cost=12
  Then the returned hash starts with "$2b$"
  And verify_password with the same plain text returns True
  And verify_password with a different plain text "WrongPass" returns False
```

---

## Scenario 4 — JWT: issue and decode access token roundtrip

```gherkin
@PRD-007
Scenario: JWT access token issue and decode roundtrip preserves claims
  Given a JwtConfig with secret "test-secret", access_ttl_minutes=15
  And a JwtIssuer constructed from that config
  When issue_access is called with subject="user-uuid-123" and claims={"role": "admin"}
  Then decode_access succeeds and returns AccessClaims with sub="user-uuid-123" and role="admin"
  And the AccessClaims exp is approximately 15 minutes in the future
```

---

## Scenario 5 — JWT: expired access token raises

```gherkin
@PRD-007
Scenario: Expired JWT access token is rejected by decode_access
  Given a JwtConfig with secret "test-secret" and access_ttl_minutes=-1
  And a JwtIssuer constructed from that config
  When issue_access is called with subject="user-uuid-123"
  And decode_access is called on the resulting token
  Then jwt.ExpiredSignatureError is raised
```

---

## Scenario 6 — JWT: refresh token type enforcement

```gherkin
@PRD-007
Scenario: Access token is rejected by decode_refresh and vice versa
  Given a JwtConfig with secret "test-secret"
  And a JwtIssuer constructed from that config
  When issue_access is called with subject="user-uuid-123"
  And decode_refresh is called on the resulting access token
  Then a jwt.PyJWTError subclass is raised
  When issue_refresh is called with subject="user-uuid-123"
  And decode_access is called on the resulting refresh token
  Then a jwt.PyJWTError subclass is raised
```

---

## Scenario 7 — AuditLog: adapter writes one row per use-case call

```gherkin
@PRD-019
Scenario: AuditLog adapter writes exactly one audit_event row per append call
  Given a SqlalchemyAuditLog bound to an in-memory async session
  And an AuditEntry with event_type=INCIDENT_CREATED and incident_id="some-uuid"
  When audit_log.append is called with the entry
  Then the session contains exactly one pending audit_event row
  And the row's event_type equals "INCIDENT_CREATED"
  And the row's incident_id equals "some-uuid"
```

---

## Scenario 8 — AuditLog: append failure propagates, does not swallow

```gherkin
@PRD-019
Scenario: AuditLog adapter raises on database error instead of swallowing it
  Given a SqlalchemyAuditLog bound to a broken session that raises SQLAlchemyError
  And an AuditEntry with event_type=INCIDENT_CREATED
  When audit_log.append is called
  Then SQLAlchemyError propagates to the caller
  And no commit is attempted
```

---

## Scenario 9 — RateLimiter: requests under limit are allowed

```gherkin
@PRD-017 @PRD-018
Scenario: RateLimiter allows requests below the configured threshold
  Given a RateLimiterConfig with limit="3/minute"
  And a in-memory rate limiter tracking key "192.168.1.1"
  When 3 requests arrive from "192.168.1.1" within one minute
  Then all 3 requests are allowed (is_rate_limited returns False each time)
```

---

## Scenario 10 — RateLimiter: requests beyond limit are rejected

```gherkin
@PRD-017 @PRD-018
Scenario: RateLimiter rejects the (N+1)th request when N per minute is the limit
  Given a RateLimiterConfig with limit="3/minute"
  And a in-memory rate limiter tracking key "10.0.0.1"
  When 4 requests arrive from "10.0.0.1" within one minute
  Then the first 3 are allowed
  And the 4th request causes is_rate_limited to return True
```

---

## Scenario 11 — Settings: reads from .env and ignores unknown keys

```gherkin
@KERNEL
Scenario: Settings loads values from environment and ignores unknown keys
  Given an environment with NARUSZENIA_ENV="production" and JWT_SECRET="my-secret"
  And an unknown variable UNKNOWN_KEY="ignored"
  When Settings is instantiated
  Then settings.naruszenia_env equals Environment.production
  And settings.jwt_secret.get_secret_value() equals "my-secret"
  And instantiation does not raise an error despite UNKNOWN_KEY being present
```

---

## Scenario 12 — Settings: defaults apply when env vars are absent

```gherkin
@KERNEL
Scenario: Settings uses safe defaults when environment variables are not set
  Given a clean environment with no NARUSZENIA_ENV variable
  When Settings is instantiated
  Then settings.naruszenia_env equals Environment.development
  And settings.intake_rate_limit_per_minute equals 10
  And settings.login_rate_limit_per_minute equals 5
  And settings.is_production is False
```
