# Proposal: slice-auth

## Research citations

This change implements the admin authentication gateway described in:

- `docs/research/regulacje.md §2` — Art. 33 RODO: only the data controller (administrator danych) and the designated DPO/IOD are authorised to receive, review and act on breach reports. The admin auth slice is the technical enforcement point for that restriction.
- `docs/research/regulacje.md §4` — Art. 33 (5) RODO: the internal breach register must be accessible exclusively to the data controller and their delegated IOD — access by anyone else would itself constitute a data breach.
- `docs/research/schema-formularza.md §1B "ReporterRole"` — the `ReporterRole` enum (`EMPLOYEE`, `MANAGER`, `IT_STAFF`, `DPO`, `EXTERNAL_USER`, `CONTRACTOR`, `CUSTOMER`, `OTHER`) classifies the people who *submit* reports. An admin is **not** a reporter. The admin is the IOD / portal owner who reviews reports. These are distinct identities at different trust levels; conflating them into one role model would violate Art. 5 (1)(f) RODO (integrity and confidentiality).
- `docs/research/benchmarks.md §5a` — OneTrust Incident Manager operates with roles: Reporter / Privacy Manager (IOD) / IT-Security / Legal / Manager. RSA Archer similarly separates the submitter from the reviewer. `docs/research/benchmarks.md "Trzy najlepsze inspiracje" §3` recommends the RSA Archer / OneTrust three-role model (Reporter / IOD / Manager) as an inspiration. For v1 of this project we collapse IOD + Manager into a single `admin` role — there is one portal owner / DPO who both reviews and decides. A two-level admin hierarchy (IOD + supervisor) is deferred to v2.
- `docs/research/architektura-szkic.md §2` — specifies: "Access token: memory; refresh token: httpOnly SameSite=Strict" and "bcrypt verify → INSERT audit_event → { access_token, refresh_token }". §4 maps `A07 Broken Auth` to "JWT 15 min; refresh httpOnly SameSite=Strict; slowapi 5 req/min na /auth/login".

## Why

Under GDPR Art. 33 / 34, breach reports contain highly sensitive personal data about the affected data subjects, the nature of the breach, and the organisation's security posture. Unrestricted access to this information would itself constitute a personal-data breach. The admin auth slice is the single gate that ensures only the authorised IOD / portal owner can read, triage and act on submitted reports.

Without this slice, every other admin endpoint (`slice-admin-review`, `slice-export`, `slice-audit-log`, `slice-attachments`) has no authentication and authorisation layer to depend on.

## What

Three HTTP endpoints for the admin authentication lifecycle:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `POST` | `/api/auth/login` | none | Verify credentials, issue access + refresh tokens |
| `POST` | `/api/auth/refresh` | refresh cookie | Issue new access token from valid refresh token |
| `POST` | `/api/auth/logout` | refresh cookie | Revoke refresh token, clear cookie |

### Domain model

**`AdminUser`** (frozen dataclass): the identity of the portal administrator. Fields: `id: UserId`, `email: Email`, `password_hash: str`, `is_active: bool`, `last_login_at: Timestamp | None`.

**`LoginResult`** (frozen dataclass — use case output, not domain entity): `access_token: str`, `refresh_token: str`, `expires_in: int` (seconds until access token expiry).

**`Credentials`** (Pydantic `BaseModel` — HTTP boundary only, not domain): `email: str`, `password: str`.

### Driven ports (Protocols)

- `AdminUserRepository` — `find_by_email(email: Email) -> AdminUser | None`, `update_last_login(user_id: UserId, at: Timestamp) -> None`
- `RefreshTokenStore` — `add(token_id: str, user_id: UserId, expires_at: Timestamp) -> None`, `is_active(token_id: str) -> bool`, `revoke(token_id: str) -> None`
- `AuditLog` — `record(event: AuditEvent) -> None` (reuses `kernel.observability.AuditLog` Protocol)

### In scope

- Login: bcrypt verify via `kernel.security.passwords.verify_password`, JWT issue via `kernel.security.tokens.JwtIssuer`. On success: write `LOGIN_SUCCESS` audit event, update `last_login_at`, return `LoginResult`, set httpOnly `SameSite=Strict` refresh cookie.
- Refresh: decode refresh JWT via `kernel.security.tokens.decode_refresh`, check `RefreshTokenStore.is_active`, issue new access token. Refresh cookie is **not** rotated on refresh (stateless refresh — rotation is a v2 consideration noted in the decision log).
- Logout: revoke refresh token in `RefreshTokenStore`, clear cookie, write `LOGOUT` audit event. Idempotent — if the cookie is absent or the token is already revoked, return `204` without error.
- Rate limiting: `POST /api/auth/login` is decorated with the kernel `RateLimiter` at 5 requests / 60 seconds / IP, implementing `docs/prd.md PRD-018`.
- Audit events: `LOGIN_SUCCESS`, `LOGIN_FAILURE`, `LOGOUT` — written in the same database session as the business operation.
- Token expiry: access token TTL = 15 minutes (`Settings.jwt_access_token_ttl_minutes`); refresh token TTL = 7 days (`Settings.jwt_refresh_token_ttl_days`). Both values come from `kernel.identity.config.Settings` via `composition.py` — the slice never reads `os.environ`.

### Out of scope

- **Admin registration UI.** Admins are seeded at deployment time via `seed/seed_data.py`. There is no self-registration endpoint. Adding new admins requires a database seed script run by the operator.
- **Password reset.** Out of scope for v1. The operator resets passwords by re-running the seed script or a management CLI command. Consider for v2 with a secure out-of-band token flow.
- **MFA (Multi-Factor Authentication).** Out of scope for v1. v2 should add TOTP-based second factor (RFC 6238) — noted explicitly in the decision log inside `design.md`.
- **Account lockout after N failed attempts.** Out of scope for v1. Rate limiting at the IP level (PRD-018) is the primary defence against credential stuffing. Progressive lockout (with exponential backoff and unlock-by-email flow) is a v2 consideration.
- **Refresh token rotation.** Not implemented in v1. Each refresh call issues a new access token but keeps the same refresh token in the cookie. Rotation (invalidating the old refresh token on each use) is a v2 hardening measure.

## PRD requirements covered

| PRD ID | Requirement |
|---|---|
| `PRD-007` | Admin authenticates via email + password (bcrypt; JWT access + refresh). |
| `PRD-018` | Rate limiting on `/api/auth/login`: 5 req/min per IP. |
| `PRD-019` | All admin actions are written to an immutable audit log. (Covered for auth events: `LOGIN_SUCCESS`, `LOGIN_FAILURE`, `LOGOUT`.) |

## PRD gaps to file

The following requirements are implied by this slice but have no existing PRD entry — they should be filed as new PRD items before the change is archived:

| Gap | Suggested PRD ID | Proposed body |
|---|---|---|
| Refresh token revocability — logout must invalidate the refresh token immediately, so that a stolen cookie cannot be replayed after logout. | `PRD-022` | "Admin logout revokes the refresh token immediately; a revoked token cannot be used to obtain a new access token." |
| httpOnly SameSite=Strict cookie for refresh token — CSRF protection requirement. | `PRD-023` | "Refresh tokens are stored exclusively in an httpOnly, SameSite=Strict cookie; they are never accessible to JavaScript." |
| Timing-attack resistance on login — identical response time and status for unknown email vs wrong password. | `PRD-024` | "The login endpoint returns HTTP 401 with identical body and timing regardless of whether the email is unknown or the password is wrong, preventing user-enumeration attacks." |

## Affected files

**New files:**

```
backend/src/naruszenia/slices/auth/
    __init__.py
    domain/
        __init__.py
        entities.py          # AdminUser frozen dataclass
        value_objects.py     # LoginResult frozen dataclass
        exceptions.py        # InvalidCredentialsError, AccountInactiveError, TokenError
        events.py            # AuthAuditEventType StrEnum (LOGIN_SUCCESS, LOGIN_FAILURE, LOGOUT)
    application/
        __init__.py
        ports/
            __init__.py
            driving.py       # Login, RefreshAccessToken, Logout Protocols
            driven.py        # AdminUserRepository, RefreshTokenStore Protocols
        use_cases/
            __init__.py
            login.py         # make_login factory
            refresh.py       # make_refresh_access_token factory
            logout.py        # make_logout factory
    adapters/
        __init__.py
        driving/
            __init__.py
            http_auth.py     # FastAPI router: POST /api/auth/{login,refresh,logout}
        driven/
            __init__.py
            sqlalchemy_admin_user_repository.py
            sqlalchemy_refresh_token_store.py

backend/tests/slices/auth/
    __init__.py
    unit/
        __init__.py
        test_login_use_case.py
        test_refresh_use_case.py
        test_logout_use_case.py
        test_admin_user_entity.py
    integration/
        __init__.py
        test_sqlalchemy_admin_user_repository.py
        test_sqlalchemy_refresh_token_store.py
    acceptance/
        __init__.py
        test_auth_acceptance.py
    bdd/
        __init__.py

backend/tests/bdd/features/auth.feature
backend/tests/bdd/steps/auth_steps.py
backend/tests/bdd/test_auth_bdd.py
```

**Modified files:**

```
backend/alembic/versions/<timestamp>_add_auth_tables.py   # admin_user + refresh_token tables
```

**Not touched:**

- `backend/src/naruszenia/app/composition.py` — wiring deferred to `app-composition` change.
- Any other slice or kernel file.
- `backend/src/naruszenia/kernel/security/tokens.py` — consumed as-is; `decode_access` / `decode_refresh` typed helpers are added by `kernel-foundation`.
- `backend/src/naruszenia/kernel/observability/audit_event.py` — consumed as-is.
