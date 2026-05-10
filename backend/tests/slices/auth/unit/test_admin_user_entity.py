"""Unit tests for the ``AdminUser`` domain entity."""

from __future__ import annotations

import uuid
from dataclasses import FrozenInstanceError

import pytest

from naruszenia.kernel.shared_kernel.types import Email, UserId
from naruszenia.slices.auth.domain.entities import AdminUser


def test_admin_user_is_immutable() -> None:
    user = AdminUser(
        id=UserId(uuid.uuid4()),
        email=Email("alice@example.com"),
        password_hash="$2b$12$abcdefgh",
        is_active=True,
        last_login_at=None,
    )
    with pytest.raises(FrozenInstanceError):
        user.is_active = False  # type: ignore[misc]


def test_admin_user_fields_accessible() -> None:
    uid = UserId(uuid.uuid4())
    user = AdminUser(
        id=uid,
        email=Email("alice@example.com"),
        password_hash="$2b$12$abcdefgh",
        is_active=True,
        last_login_at=None,
    )
    assert user.id == uid
    assert str(user.email) == "alice@example.com"
    assert user.is_active is True
    assert user.last_login_at is None
