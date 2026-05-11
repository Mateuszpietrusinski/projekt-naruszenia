Feature: App composition — six capabilities wired into one FastAPI deployable
  End-to-end checks that the composed app answers HTTP requests with the
  whole stack mounted. Per-slice scenarios already pass in their own BDDs;
  this layer asserts the assembled monolith works through the FastAPI app.

  @PRD-021 @backend
  Scenario: Composed app serves /health with security headers
    Given the composed FastAPI app
    When GET /health
    Then the response is HTTP 200
    And the response body contains status "ok"
    And the response includes header "x-content-type-options" with value "nosniff"
    And the response includes header "x-frame-options" with value "DENY"

  @backend
  Scenario: Composed app exposes the public incident-intake endpoint
    Given the composed FastAPI app
    When POST /api/incidents with no body
    Then the response is HTTP 422

  @backend
  Scenario: Composed app exposes the admin auth endpoints
    Given the composed FastAPI app
    When POST /api/auth/login with no body
    Then the response is HTTP 422

  @backend
  Scenario: Composed app requires admin auth for protected endpoints
    Given the composed FastAPI app
    When GET /api/incidents without Authorization header
    Then the response is HTTP 401
