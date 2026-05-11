Feature: Admin authentication
  Login, refresh, and logout endpoints for the portal administrator.
  Tags translate to pytest marks for traceability. Implementation in
  tests/bdd/test_auth_bdd.py.

  @PRD-007 @PRD-019 @PRD-027 @backend
  Scenario: Successful admin login
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    When the client posts login with email "alice@example.com" and password "Sup3rS3cret!"
    Then the response status is 200
    And the response body contains a non-empty access_token
    And the response body has expires_in approximately 900
    And the response sets an HttpOnly SameSite=Strict Secure cookie named refresh_token on path /api/auth
    And the admin's last_login_at is updated
    And one audit_event of type ADMIN_LOGIN is recorded for the admin

  @PRD-007 @PRD-019 @PRD-028 @backend
  Scenario: Login with wrong password
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    When the client posts login with email "alice@example.com" and password "wrong"
    Then the response status is 401
    And the response body equals {"detail":"invalid_credentials"}
    And no Set-Cookie header is returned
    And the admin's last_login_at is NOT updated
    And one audit_event of type ADMIN_LOGIN_FAILED is recorded

  @PRD-007 @PRD-028 @backend
  Scenario: Unknown email returns the same shape as wrong password
    Given no admin exists for email "nobody@example.com"
    When the client posts login with email "nobody@example.com" and password "anything"
    Then the response status is 401
    And the response body equals {"detail":"invalid_credentials"}
    And one audit_event of type ADMIN_LOGIN_FAILED is recorded with actor_id null

  @PRD-007 @backend
  Scenario: Inactive account is forbidden
    Given an admin "bob@example.com" with password "Sup3rS3cret!" and is_active FALSE
    When the client posts login with email "bob@example.com" and password "Sup3rS3cret!"
    Then the response status is 403
    And the response body equals {"detail":"account_inactive"}
    And no tokens are issued

  @PRD-007 @backend
  Scenario: Refresh yields a new access token
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    And the client has logged in and captured the refresh cookie
    When the client posts refresh with the captured cookie
    Then the response status is 200
    And the response body contains a non-empty access_token
    And the refresh cookie is unchanged

  @PRD-007 @PRD-019 @backend
  Scenario: Expired refresh token is rejected
    Given a refresh token that is already expired
    When the client posts refresh with that token as the cookie
    Then the response status is 401
    And the response body equals {"detail":"invalid_refresh_token"}
    And one audit_event of type ADMIN_LOGIN_FAILED is recorded for the failed refresh

  @PRD-007 @PRD-026 @backend
  Scenario: Revoked refresh token is rejected even if not expired
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    And the client has logged in and captured the refresh cookie
    And the captured refresh token has been revoked via logout
    When the client posts refresh with the captured cookie
    Then the response status is 401
    And the response body equals {"detail":"invalid_refresh_token"}

  @PRD-007 @PRD-019 @PRD-026 @backend
  Scenario: Logout revokes the refresh token and clears the cookie
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    And the client has logged in and captured the refresh cookie
    When the client posts logout with the captured cookie
    Then the response status is 204
    And the response clears the refresh_token cookie
    And the captured refresh token is no longer active in the store
    And one audit_event of type ADMIN_LOGOUT is recorded
    And a subsequent refresh with the same cookie returns 401

  @PRD-007 @backend
  Scenario: Logout without cookie is a no-op
    Given a fresh client with no cookies
    When the client posts logout without any cookie
    Then the response status is 204
    And no audit_event is recorded

  @PRD-018 @backend
  Scenario: Sixth login attempt within 60 seconds is rate-limited
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    And the rate limit for login is 5 per minute
    And 5 prior login requests have been issued from the same IP
    When a 6th login request arrives from the same IP
    Then the response status is 429
    And the response includes a Retry-After header

  @PRD-007 @backend
  Scenario: Missing password field is rejected at the boundary
    Given a fresh client with no cookies
    When the client posts login body {"email":"alice@example.com"}
    Then the response status is 422
    And the response body locates the missing field password

  @PRD-007 @backend
  Scenario: Extra fields in login body are forbidden
    Given a fresh client with no cookies
    When the client posts login body {"email":"alice@example.com","password":"x","is_active":true}
    Then the response status is 422
    And the response body locates the forbidden field is_active

  @PRD-007 @backend
  Scenario: Refresh without cookie is unauthenticated
    Given a fresh client with no cookies
    When the client posts refresh without any cookie
    Then the response status is 401
    And the response body equals {"detail":"missing_refresh_token"}

  @PRD-018 @backend
  Scenario: Sixth login attempt within one minute is throttled in production
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    And the auth endpoint is rebuilt with a fake limiter capped at 5
    When the client posts login 5 times from IP "192.0.2.10"
    Then all 5 responses have status 200
    When the client posts login once more from IP "192.0.2.10"
    Then the response status is 429
    And the response body equals {"detail":"rate_limited"}
    And the response includes a Retry-After header

  @PRD-018 @backend
  Scenario: Limiter is wired in development too
    Given the auth endpoint is rebuilt with a fake limiter capped at 5
    Then the auth router carries a per-route rate-limit decorator at 5 per minute

  @PRD-018 @backend
  Scenario: Different IPs do not share the login rate-limit bucket
    Given an admin "alice@example.com" with password "Sup3rS3cret!" and is_active TRUE
    And the auth endpoint is rebuilt with a fake limiter capped at 5
    When the client posts login 5 times from IP "192.0.2.20"
    And the client posts login once from IP "192.0.2.21"
    Then the response status is 200
