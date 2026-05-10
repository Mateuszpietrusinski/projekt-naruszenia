"""``UpdateIncident`` use case — PATCH mutation + audit-event write.

Validates the :class:`AdminNote` invariants (PRD-011 note length, PRD-033
supervisory date), dispatches to the appropriate mutator method(s), and
appends exactly one audit event per mutation. The audit write happens in
the caller's open transaction so an :class:`AuditLog.append` failure rolls
the mutation back atomically.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Protocol, cast

from naruszenia.kernel.observability.audit_event import (
    AuditEntry,
    AuditEventType,
    AuditLog,
)
from naruszenia.kernel.shared_kernel.types import IncidentId, UserId
from naruszenia.slices.admin_review.application.ports.driven import (
    AuditEventReader,
    IncidentMutator,
    IncidentReader,
)
from naruszenia.slices.admin_review.application.ports.driving import UpdateIncident
from naruszenia.slices.admin_review.domain.entities import AdminNote, IncidentDetail
from naruszenia.slices.admin_review.domain.exceptions import (
    IncidentNotFound,
    NoteTextTooLong,
    SupervisoryDateInFuture,
    SupervisoryDateRequired,
)

__all__ = ["make_update_incident"]


_NOTE_TEXT_MAX = 2000


class _ClockProtocol(Protocol):
    """Minimal clock callable returning the current UTC instant."""

    def __call__(self) -> datetime:
        """Return ``datetime.now(tz=UTC)`` or a frozen test instant."""
        ...


def _default_clock() -> datetime:
    """Return the current UTC instant. Injected as the default clock."""
    return datetime.now(tz=UTC)


def _validate_note(note: AdminNote, today: date) -> None:
    """Raise the appropriate domain exception if ``note`` violates invariants."""
    if note.text is not None and len(note.text) > _NOTE_TEXT_MAX:
        raise NoteTextTooLong(f"note text exceeds {_NOTE_TEXT_MAX} chars")
    if note.supervisory_authority_notified is True and note.supervisory_notification_date is None:
        raise SupervisoryDateRequired(
            "supervisory_notification_date is required when "
            "supervisory_authority_notified is True"
        )
    if (
        note.supervisory_notification_date is not None
        and note.supervisory_notification_date > today
    ):
        raise SupervisoryDateInFuture(
            f"supervisory_notification_date {note.supervisory_notification_date} is in the future"
        )


def make_update_incident(
    reader: IncidentReader,
    mutator: IncidentMutator,
    audit_reader: AuditEventReader,
    audit_log: AuditLog,
    clock: _ClockProtocol = _default_clock,
) -> UpdateIncident:
    """Build the :class:`UpdateIncident` callable.

    The returned callable executes one mutation at a time (status / note /
    risk_level / supervisory fields) and writes a single audit event per
    request. Multiple fields in one PATCH map to one combined audit event of
    type ``INCIDENT_UPDATED`` with a payload dict listing every change.
    """

    async def update_incident(
        public_id: str,
        note: object,
        actor: object,
        actor_ip: str | None,
    ) -> IncidentDetail:
        """Validate and apply the PATCH; return the refreshed detail."""
        admin_note = cast(AdminNote, note)
        admin_id = actor  # AdminId; typed as object in the Protocol

        now = clock()
        _validate_note(admin_note, today=now.date())

        existing = await reader.get_by_public_id(public_id)
        if existing is None:
            raise IncidentNotFound(public_id)

        changes: dict[str, object] = {}

        if admin_note.status is not None and admin_note.status is not existing.status:
            await mutator.update_status(existing.report_id, admin_note.status)
            changes["old_status"] = existing.status.value
            changes["new_status"] = admin_note.status.value

        if (
            admin_note.risk_level is not None
            and admin_note.risk_level is not existing.risk_level
        ):
            await mutator.update_risk_level(existing.report_id, admin_note.risk_level)
            changes["old_risk_level"] = existing.risk_level.value
            changes["new_risk_level"] = admin_note.risk_level.value

        if admin_note.supervisory_authority_notified is not None:
            await mutator.update_supervisory_fields(
                existing.report_id,
                admin_note.supervisory_authority_notified,
                admin_note.supervisory_notification_date,
            )
            changes["supervisory_authority_notified"] = (
                admin_note.supervisory_authority_notified
            )
            if admin_note.supervisory_notification_date is not None:
                changes["supervisory_notification_date"] = (
                    admin_note.supervisory_notification_date.isoformat()
                )

        if admin_note.text is not None:
            changes["note"] = admin_note.text

        event_type = _choose_event_type(admin_note)
        actor_uuid = getattr(admin_id, "value", None)

        await audit_log.append(
            AuditEntry(
                event_type=event_type,
                incident_id=cast(IncidentId, existing.report_id),
                actor_id=cast("UserId | None", actor_uuid),
                actor_ip=actor_ip,
                payload=changes or None,
            )
        )

        refreshed = await reader.get_by_public_id(public_id)
        if refreshed is None:  # pragma: no cover — defensive after mutation
            raise IncidentNotFound(public_id)
        timeline = await audit_reader.list_for_incident(refreshed.report_id)
        notes = [
            str(event.payload.get("note", ""))
            for event in timeline
            if event.event_type == "NOTE_ADDED"
        ]
        from dataclasses import replace

        return replace(refreshed, audit_timeline=timeline, notes=notes)

    return update_incident


def _choose_event_type(note: AdminNote) -> AuditEventType:
    """Pick the most-specific audit event type for the given PATCH payload."""
    only_note = (
        note.text is not None
        and note.status is None
        and note.risk_level is None
        and note.supervisory_authority_notified is None
    )
    if only_note:
        return AuditEventType.NOTE_ADDED
    only_status = (
        note.status is not None
        and note.text is None
        and note.risk_level is None
        and note.supervisory_authority_notified is None
    )
    if only_status:
        return AuditEventType.STATUS_CHANGED
    return AuditEventType.INCIDENT_UPDATED
