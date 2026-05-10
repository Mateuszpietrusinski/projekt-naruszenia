"""Test root conftest.

Keep this file minimal — slice-specific fixtures belong in
``tests/<slice>/conftest.py`` so the dependency graph stays clean.
"""

from __future__ import annotations

import pytest

from naruszenia.kernel.identity.config import Settings, get_settings


@pytest.fixture(autouse=True, scope="session")
def _test_settings() -> Settings:
    """Reset settings cache once per session so tests can monkeypatch env."""
    get_settings.cache_clear()
    return get_settings()
