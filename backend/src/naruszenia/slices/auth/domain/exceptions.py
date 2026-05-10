"""Domain exceptions for the auth slice."""

from __future__ import annotations


class InvalidCredentialsError(Exception):
    """Raised when the email is unknown OR the password does not match.

    A single exception type covers both cases on purpose — the HTTP adapter
    returns one response (status, body, timing) regardless of which condition
    triggered the failure. This prevents email-enumeration by timing or by
    distinguishing error bodies (PRD-028, timing-attack resistance).
    """


class AccountInactiveError(Exception):
    """Raised when the admin exists but ``is_active`` is False.

    Checked AFTER the password verification so that an attacker who hits a
    disabled account cannot distinguish it from a non-existent account via
    response timing.
    """


class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is expired, revoked, malformed, or missing."""
