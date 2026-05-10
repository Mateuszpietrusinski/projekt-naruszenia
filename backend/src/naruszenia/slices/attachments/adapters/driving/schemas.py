"""Pydantic request/response schemas for the HTTP layer.

Each model sets ``extra="forbid"`` to defeat mass-assignment attacks.
The router never accepts free-form JSON.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "AttachmentMetadataResponse",
    "HideAttachmentRequest",
]


class AttachmentMetadataResponse(BaseModel):
    """JSON projection of one attachment for list + upload + hide replies."""

    model_config = ConfigDict(extra="forbid")

    id: UUID = Field(description="Stable attachment id (UUIDv4).")
    filename_original: str = Field(description="Filename as supplied by the client.")
    mime_type: str = Field(description="Detected MIME from python-magic.")
    size_bytes: int = Field(description="Size in bytes of the stored payload.")
    uploaded_by: UUID | None = Field(
        default=None,
        description="Admin user id; None when that admin has been deleted.",
    )
    uploaded_at: datetime = Field(description="UTC timestamp of upload.")
    is_hidden: bool = Field(
        default=False, description="Soft-hide flag (PRD-036)."
    )


class HideAttachmentRequest(BaseModel):
    """Body for ``PATCH /api/incidents/{public_id}/attachments/{attachment_id}``.

    Single boolean field — flipping ``is_hidden`` is the only operation
    the PATCH endpoint currently exposes. Future fields (filename rename,
    tags) would justify a richer schema, but v1 stays narrow.
    """

    model_config = ConfigDict(extra="forbid")

    is_hidden: bool = Field(
        description="Desired hidden state; True hides, False unhides."
    )
