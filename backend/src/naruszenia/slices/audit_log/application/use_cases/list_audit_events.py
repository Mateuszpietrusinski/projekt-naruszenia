"""Use case: ``ListAuditEvents``.

Validates the inbound ``AuditFilter`` and delegates to the driven
``AuditEventReader``. Pure orchestration — no SQL, no HTTP.
"""

from __future__ import annotations

from naruszenia.slices.audit_log.application.ports.driven import AuditEventReader
from naruszenia.slices.audit_log.application.ports.driving import ListAuditEvents
from naruszenia.slices.audit_log.domain.exceptions import AuditFilterValidationError
from naruszenia.slices.audit_log.domain.projections import AuditEventView
from naruszenia.slices.audit_log.domain.value_objects import AuditFilter

__all__ = ["make_list_audit_events"]


def make_list_audit_events(*, reader: AuditEventReader) -> ListAuditEvents:
    """Build the ``ListAuditEvents`` callable from a driven ``AuditEventReader``.

    The returned coroutine validates the filter, then runs ``reader.list``
    and ``reader.count`` and returns the pair. Validation raises
    :class:`AuditFilterValidationError` for inconsistent parameters; the HTTP
    adapter maps that to HTTP 422.
    """

    async def _run(*, filter: AuditFilter) -> tuple[list[AuditEventView], int]:
        """Validate, fetch the page, fetch the total."""
        _validate_filter(filter)
        events = await reader.list(filter)
        total = await reader.count(filter)
        return events, total

    return _run


def _validate_filter(filter: AuditFilter) -> None:
    """Reject filter shapes that cannot produce a meaningful result.

    Raises:
        AuditFilterValidationError: if ``date_from`` is later than
            ``date_to`` or any pagination value is negative.
    """
    if (
        filter.date_from is not None
        and filter.date_to is not None
        and filter.date_from > filter.date_to
    ):
        raise AuditFilterValidationError(
            "date_from must be earlier than or equal to date_to",
        )
    if filter.limit is not None and filter.limit < 0:
        raise AuditFilterValidationError("limit must be >= 0")
    if filter.offset is not None and filter.offset < 0:
        raise AuditFilterValidationError("offset must be >= 0")
