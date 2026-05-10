"""SQLAlchemy-backed :class:`AttachmentRepository`.

Composed (not inherited) — wraps an :class:`AsyncSession` and translates
domain calls into parametrised SQL. Every read is scoped to
``(attachment_id, incident_id)`` so cross-incident IDOR returns ``None``,
which the HTTP adapter then maps to ``404``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from naruszenia.kernel.shared_kernel.types import (
    AttachmentId,
    IncidentId,
    Timestamp,
    UserId,
)
from naruszenia.slices.attachments.adapters.driven.models import attachment_table
from naruszenia.slices.attachments.domain.entities import Attachment

__all__ = ["SqlalchemyAttachmentRepository"]


def _row_to_entity(row: dict[str, object]) -> Attachment:
    """Build an :class:`Attachment` from a single result-row mapping."""
    return Attachment(
        id=cast(AttachmentId, row["id"]),
        incident_id=cast(IncidentId, row["incident_id"]),
        filename_original=cast(str, row["filename_original"]),
        filename_stored=cast(str, row["filename_stored"]),
        mime_type=cast(str, row["mime_type"]),
        size_bytes=cast(int, row["size_bytes"]),
        uploaded_by=cast(UserId | None, row["uploaded_by"]),
        uploaded_at=cast(Timestamp, row["uploaded_at"]),
        is_hidden=cast(bool, row["is_hidden"]),
    )


@dataclass(frozen=True)
class SqlalchemyAttachmentRepository:
    """Persists and reads attachment rows against the async session.

    Constructed per-request by the composition root. Does not commit; the
    caller owns the surrounding transaction so the audit-event write and
    the attachment row land atomically.
    """

    session: AsyncSession

    async def save(self, attachment: Attachment) -> None:
        """Insert one new attachment row."""
        await self.session.execute(
            attachment_table.insert().values(
                id=attachment.id,
                incident_id=attachment.incident_id,
                filename_original=attachment.filename_original,
                filename_stored=attachment.filename_stored,
                mime_type=attachment.mime_type,
                size_bytes=attachment.size_bytes,
                uploaded_by=attachment.uploaded_by,
                uploaded_at=attachment.uploaded_at,
                is_hidden=attachment.is_hidden,
            )
        )

    async def list_by_incident(
        self,
        incident_id: IncidentId,
        *,
        include_hidden: bool = False,
    ) -> list[Attachment]:
        """Return attachments for ``incident_id`` ordered by upload time."""
        stmt = select(attachment_table).where(
            attachment_table.c.incident_id == incident_id
        )
        if not include_hidden:
            stmt = stmt.where(attachment_table.c.is_hidden.is_(False))
        stmt = stmt.order_by(attachment_table.c.uploaded_at.asc())
        rows = (await self.session.execute(stmt)).mappings().all()
        return [_row_to_entity(dict(r)) for r in rows]

    async def get(
        self, attachment_id: AttachmentId, incident_id: IncidentId
    ) -> Attachment | None:
        """Return the attachment iff it belongs to ``incident_id``; else ``None``."""
        stmt = select(attachment_table).where(
            attachment_table.c.id == attachment_id,
            attachment_table.c.incident_id == incident_id,
        )
        row = (await self.session.execute(stmt)).mappings().first()
        if row is None:
            return None
        return _row_to_entity(dict(row))

    async def count_by_incident(self, incident_id: IncidentId) -> int:
        """Return the total attachment count for ``incident_id`` (incl. hidden)."""
        stmt = select(func.count()).select_from(attachment_table).where(
            attachment_table.c.incident_id == incident_id
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def update_hidden(
        self,
        attachment_id: AttachmentId,
        incident_id: IncidentId,
        is_hidden: bool,
    ) -> Attachment | None:
        """Flip ``is_hidden`` on a scoped row and return the updated entity.

        Uses a single UPDATE…RETURNING * for atomicity; if no row matches
        the ``(attachment_id, incident_id)`` pair, returns ``None``.
        """
        stmt = (
            update(attachment_table)
            .where(
                attachment_table.c.id == attachment_id,
                attachment_table.c.incident_id == incident_id,
            )
            .values(is_hidden=is_hidden)
            .returning(*attachment_table.c)
        )
        row = (await self.session.execute(stmt)).mappings().first()
        if row is None:
            return None
        return _row_to_entity(dict(row))
