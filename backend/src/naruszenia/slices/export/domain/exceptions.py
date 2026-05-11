"""Slice-local domain exceptions for the export slice.

Per ``docs/conventions.md`` each slice declares its own exception types
rather than importing from another slice or the kernel. The HTTP
adapter maps these to status codes — never to a generic 500.

Naming exemption: per ``pyproject.toml [tool.ruff.lint.per-file-ignores]``
``**/domain/exceptions.py`` is excluded from ``N818`` so condition-named
classes (``IncidentNotFound`` rather than ``IncidentNotFoundError``) are
allowed.
"""

from __future__ import annotations

__all__ = ["IncidentNotFound"]


class IncidentNotFound(Exception):
    """Raised when an ``incident_public_id`` resolves to no incident row.

    The HTTP adapter maps this to a ``404`` response so an IDOR attempt
    that guesses an invalid public id receives the same status as a
    public id that simply does not exist.
    """
