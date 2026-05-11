"""Domain exceptions for incident_intake.

Translated to HTTP 422 by the driving HTTP adapter. All inherit from
``IncidentValidationError`` (an :class:`Exception` subclass — allowed by the
inheritance allowlist).

Every subclass carries two attributes the HTTP layer reads to build the
FastAPI ``{"detail":[{"loc":[...],"msg":"...","type":"..."}]}`` envelope:

``loc``
    A ``tuple[str, ...]`` pointing at the offending field; always begins
    with ``"body"`` so the frontend's ``parseValidationError`` strips that
    segment as it does for native FastAPI 422 responses.

``code``
    A short, English, machine-readable identifier surfaced as the
    envelope's ``type`` discriminator.

The exception's ``str(exc)`` (passed as the constructor argument) is the
Polish, user-facing message rendered to the reporter.
"""

from __future__ import annotations

__all__ = [
    "AnonymousReporterContactProvided",
    "BreachCauseDetailMissing",
    "ControllerContactRequired",
    "DelayJustificationMissing",
    "DpoContactRequired",
    "IdentifiedReporterFieldsMissing",
    "IncidentValidationError",
    "SubjectsNotificationReasonMissing",
    "SupervisoryDateFuture",
    "SupervisoryDateRequired",
]


class IncidentValidationError(Exception):
    """Base exception for cross-field business rule violations.

    Caught by the driving HTTP adapter and converted to a FastAPI 422
    envelope ``{"detail":[{"loc": exc.loc, "msg": str(exc), "type": exc.code}]}``.
    Subclasses MUST declare ``loc`` (tuple beginning with ``"body"``) and
    ``code`` (English, machine-readable) class attributes.
    """

    loc: tuple[str, ...] = ("body",)
    code: str = "incident_validation_error"


class DelayJustificationMissing(IncidentValidationError):
    """Raised when ``report_date - incident_detected_date > 72h`` and no reason given.

    Implements the Art. 33 ust. 1 RODO requirement that late submissions
    must include the reason for delay.
    """

    loc = ("body", "notification_delay_reason")
    code = "notification_delay_required"


class BreachCauseDetailMissing(IncidentValidationError):
    """Raised when ``breach_cause = OTHER`` but ``breach_cause_detail`` is empty."""

    loc = ("body", "breach_cause_detail")
    code = "breach_cause_detail_required"


class AnonymousReporterContactProvided(IncidentValidationError):
    """Raised when an anonymous submission carries identifying fields."""

    loc = ("body", "reporter_anonymous")
    code = "anonymous_contact_forbidden"


class SubjectsNotificationReasonMissing(IncidentValidationError):
    """Raised when ``subjects_notified=False`` and no justification is given."""

    loc = ("body", "subjects_notification_reason")
    code = "subjects_notification_reason_required"


class IdentifiedReporterFieldsMissing(IncidentValidationError):
    """Raised when ``reporter_anonymous=False`` lacks first/last name, email, or role."""

    loc = ("body", "reporter_email")
    code = "identified_reporter_fields_required"


class SupervisoryDateRequired(IncidentValidationError):
    """Raised when ``supervisory_authority_notified=True`` but date is null.

    Server-side enforcement of PRD-033 — mirrors the frontend Zod check so a
    direct API caller cannot persist a contradictory state.
    """

    loc = ("body", "supervisory_notification_date")
    code = "supervisory_date_required"


class SupervisoryDateFuture(IncidentValidationError):
    """Raised when ``supervisory_authority_notified=True`` AND the date is in the future.

    PRD-033 server-side enforcement.
    """

    loc = ("body", "supervisory_notification_date")
    code = "supervisory_date_future"


class DpoContactRequired(IncidentValidationError):
    """Raised when ``org_has_dpo=True`` but DPO contact fields are missing.

    PRD-034 server-side enforcement of the DPO-vs-controller mutual
    exclusion. ``loc`` points at ``dpo_email`` (the first required field
    the frontend Zod schema also flags).
    """

    loc = ("body", "dpo_email")
    code = "dpo_contact_required"


class ControllerContactRequired(IncidentValidationError):
    """Raised when ``org_has_dpo=False`` but controller contact fields are missing.

    PRD-034 server-side enforcement of the DPO-vs-controller mutual exclusion.
    """

    loc = ("body", "controller_contact_email")
    code = "controller_contact_required"
