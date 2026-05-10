"""SQLAlchemy table mappings for the auth slice.

Both tables register against the shared kernel ``metadata``. The admin
table is named ``"user"`` (a Postgres reserved word, quoted automatically by
SQLAlchemy) because the kernel's :data:`audit_event` table FK targets
``user.id``. The Python class is ``AdminUser`` for clarity even though the
SQL identifier is ``user``.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Table,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID

from naruszenia.kernel.persistence.base_metadata import metadata

__all__ = ["admin_user_table", "refresh_token_table"]


admin_user_table: Table = Table(
    "user",
    metadata,
    Column(
        "id",
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
    ),
    Column("email", Text(), nullable=False, unique=True),
    Column("password_hash", Text(), nullable=False),
    Column("is_active", Boolean(), nullable=False, server_default="true"),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Column("last_login_at", DateTime(timezone=True), nullable=True),
    Index("idx_user_email", "email", unique=True),
)
"""Admin user table.

Named ``"user"`` to align with the kernel ``audit_event.actor_id`` FK target.
``is_active`` allows the operator to disable an account without deleting it
(audit-trail integrity per Art. 33 (5) RODO).
"""


refresh_token_table: Table = Table(
    "refresh_token",
    metadata,
    Column("id", Text(), primary_key=True),
    Column(
        "user_id",
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
    Index("idx_refresh_token_user_id", "user_id"),
)
"""Refresh-token registry — soft-delete via ``revoked_at``.

Primary key is the SHA-256 hex digest of the refresh JWT itself; this lets
the auth use cases compute the lookup key without storing or extracting a
``jti`` claim from the JWT.
"""
