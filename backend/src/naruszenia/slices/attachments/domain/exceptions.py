"""Slice-local domain exceptions.

Each subclass of ``Exception`` represents a distinct precondition the use
case checks before mutating state. The HTTP adapter maps these to status
codes (404 / 409 / 413 / 415) — never to a generic 500.

Naming exemption: per ``pyproject.toml [tool.ruff.lint.per-file-ignores]``
``**/domain/exceptions.py`` is excluded from ``N818`` so condition-named
classes (``AttachmentNotFound`` rather than ``AttachmentNotFoundError``)
are allowed.
"""

from __future__ import annotations

__all__ = [
    "AttachmentNotFound",
    "FileTooLarge",
    "IncidentNotFound",
    "MimeNotAllowed",
    "TooManyAttachments",
]


class IncidentNotFound(Exception):
    """Raised when ``incident_public_id`` resolves to no incident row."""


class AttachmentNotFound(Exception):
    """Raised when an attachment is missing OR belongs to a different incident.

    Combining the two cases under one exception (IDOR-safe) prevents the
    HTTP adapter from leaking the existence of attachments across
    incidents — both paths return ``404``.
    """


class FileTooLarge(Exception):
    """Raised when an upload exceeds :attr:`UploadConstraints.max_size_bytes`."""


class MimeNotAllowed(Exception):
    """Raised when detected MIME is not in the allow-list or is on the block-list."""


class TooManyAttachments(Exception):
    """Raised when an incident already holds :attr:`max_files_per_incident` items."""
