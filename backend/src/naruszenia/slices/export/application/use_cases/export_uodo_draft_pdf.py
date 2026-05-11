"""``ExportUodoDraftPdf`` use-case factory.

The factory closes over the driven collaborators (reader, renderer,
audit log, clock) plus two display strings (``app_name``,
``controller_name``) sourced from kernel ``Settings`` by the
composition root. It returns an async callable that:

1. Reads one incident snapshot by public id; raises
   :class:`IncidentNotFound` when absent.
2. Projects the snapshot to the five UODO ZSI sections (pure function).
3. Constructs a :class:`UodoDraftDocument` and asks the
   :class:`PdfRenderer` to render it.
4. Appends one ``EXPORT_PDF`` audit entry carrying the incident's
   public id in the payload.
5. Returns the PDF bytes.

The audit append happens *after* the renderer produces bytes — a
rendering failure raises before the audit write and therefore leaves no
record of a partially-successful export.
"""

from __future__ import annotations

from naruszenia.kernel.observability.audit_event import AuditEntry, AuditEventType
from naruszenia.kernel.shared_kernel.types import UserId
from naruszenia.slices.export.application.ports.driven import (
    AuditLog,
    Clock,
    IncidentReader,
    PdfRenderer,
)
from naruszenia.slices.export.application.ports.driving import ExportUodoDraftPdf
from naruszenia.slices.export.domain.exceptions import IncidentNotFound
from naruszenia.slices.export.domain.uodo_projection import build_sections
from naruszenia.slices.export.domain.value_objects import UodoDraftDocument

__all__ = ["make_export_uodo_draft_pdf"]


def make_export_uodo_draft_pdf(
    *,
    incidents: IncidentReader,
    renderer: PdfRenderer,
    audit_log: AuditLog,
    clock: Clock,
    app_name: str,
    controller_name: str,
) -> ExportUodoDraftPdf:
    """Build the :class:`ExportUodoDraftPdf` driving callable.

    Args:
        incidents: Driven port resolving ``public_id`` to
            :class:`IncidentSnapshot`.
        renderer: Driven PDF renderer (WeasyPrint adapter in production).
        audit_log: Kernel audit-log port.
        clock: Driven clock returning UTC ``Timestamp`` values.
        app_name: Display name of the app (rendered in the PDF footer).
        controller_name: Display name of the data controller (rendered
            in the "Dane administratora" section).

    Returns:
        A callable conforming to :class:`ExportUodoDraftPdf`.
    """

    async def export(public_id: str, actor_id: UserId, actor_ip: str) -> bytes:
        """Run the UODO-draft use case and return the rendered PDF bytes."""
        snapshot = await incidents.read(public_id)
        if snapshot is None:
            raise IncidentNotFound(f"No incident with public_id {public_id!r}")

        sections = build_sections(snapshot, controller_name=controller_name)
        document = UodoDraftDocument(
            public_id=snapshot.public_id,
            app_name=app_name,
            controller_name=controller_name,
            generated_at=clock.now(),
            sections=sections,
        )
        pdf_bytes = await renderer.render(document)

        await audit_log.append(
            AuditEntry(
                event_type=AuditEventType.EXPORT_PDF,
                incident_id=None,
                actor_id=actor_id,
                actor_ip=actor_ip,
                payload={
                    "incident_public_id": snapshot.public_id,
                    "generated_at": document.generated_at.isoformat(),
                },
            )
        )

        return pdf_bytes

    return export
