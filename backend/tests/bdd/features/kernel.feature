Feature: Kernel foundation primitives
  Executable scenarios for kernel modules: PublicId, bcrypt, JWT decode,
  AuditLog adapter, RateLimiter, and Settings. Tags reference docs/prd.md
  PRD-### where applicable, or @KERNEL where the scenario covers pure
  infrastructure with no traceable PRD entry.

  @KERNEL
  Scenario: PublicId factory generates AHE-YYYY-NNN deterministically per year sequence
    Given the year is 2026 and the last sequence number is 0
    When I call next_public_id with year 2026 and last_seq 0
    Then the result equals "AHE-2026-001"
    When I call next_public_id with year 2026 and last_seq 41
    Then the result equals "AHE-2026-042"
    When I call next_public_id with year 2027 and last_seq 0
    Then the result equals "AHE-2027-001"

  @KERNEL
  Scenario: PublicId factory rejects invalid sequence inputs
    When I call next_public_id with year 2026 and last_seq -1 expecting ValueError
    Then a ValueError is raised
    When I call next_public_id with year 2026 and last_seq 999 expecting ValueError
    Then a ValueError is raised
    When I call next_public_id with year 1999 and last_seq 0 expecting ValueError
    Then a ValueError is raised

  @PRD-007
  Scenario: bcrypt hash and verify roundtrip succeeds for a correct password
    Given a plain-text password "S3cr3t!Pass"
    When I hash the password with cost 12
    Then the returned hash starts with "$2b$"
    And verify_password with the same plain text returns True
    And verify_password with the wrong plain text "WrongPass" returns False

  @PRD-007
  Scenario: JWT access token issue and decode roundtrip preserves claims
    Given a JwtConfig with secret "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" and access_ttl_minutes 15
    When I issue an access token with subject "user-uuid-123" and role "admin"
    Then decode_access returns sub "user-uuid-123" and role "admin"
    And the AccessClaims exp is in the future

  @PRD-007
  Scenario: Expired JWT access token is rejected by decode_access
    Given a JwtConfig with secret "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" and access_ttl_minutes -1
    When I issue an access token with subject "user-uuid-123" and role "admin"
    And I decode the token with decode_access expecting ExpiredSignatureError
    Then ExpiredSignatureError is raised

  @PRD-007
  Scenario: Access token rejected by decode_refresh and refresh rejected by decode_access
    Given a JwtConfig with secret "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" and access_ttl_minutes 15
    When I issue an access token with subject "user-uuid-123" and role "admin"
    And I decode the access token with decode_refresh expecting PyJWTError
    Then a PyJWTError subclass is raised
    When I issue a refresh token with subject "user-uuid-123"
    And I decode the refresh token with decode_access expecting PyJWTError
    Then a PyJWTError subclass is raised

  @PRD-019
  Scenario: AuditLog adapter writes exactly one audit_event row per append call
    Given a SqlalchemyAuditLog bound to a mocked async session
    And an AuditEntry with event_type INCIDENT_CREATED
    When I call audit_log.append with the entry
    Then the session executed exactly one statement

  @PRD-019
  Scenario: AuditLog adapter raises on database error instead of swallowing it
    Given a SqlalchemyAuditLog bound to a broken mocked session that raises SQLAlchemyError
    And an AuditEntry with event_type INCIDENT_CREATED
    When I call audit_log.append expecting SQLAlchemyError
    Then SQLAlchemyError propagates to the caller

  @PRD-017 @PRD-018
  Scenario: RateLimiter allows requests below the configured threshold
    Given a fake in-memory rate limiter with limit "3/minute"
    When 3 requests arrive from "192.168.1.1" within one minute
    Then all 3 is_rate_limited calls return False

  @PRD-017 @PRD-018
  Scenario: RateLimiter rejects the request that exceeds the configured threshold
    Given a fake in-memory rate limiter with limit "3/minute"
    When 4 requests arrive from "10.0.0.1" within one minute
    Then the 4th is_rate_limited call returns True

  @KERNEL
  Scenario: Settings loads values from environment and ignores unknown keys
    Given environment variables NARUSZENIA_ENV "production" and JWT_SECRET "my-secret" and an unknown key
    When I instantiate Settings
    Then settings.naruszenia_env equals production
    And settings.jwt_secret equals "my-secret"
    And no validation error was raised

  @KERNEL
  Scenario: Settings uses safe defaults when environment variables are not set
    Given a clean environment with no NARUSZENIA_ENV variable
    When I instantiate Settings
    Then settings.naruszenia_env equals development
    And settings.intake_rate_limit_per_minute equals 10
    And settings.login_rate_limit_per_minute equals 5
    And settings.is_production is False
