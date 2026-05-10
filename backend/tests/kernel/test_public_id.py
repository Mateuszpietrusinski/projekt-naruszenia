from __future__ import annotations

import pytest

from naruszenia.kernel.identity.public_id import next_public_id


def test_seq_zero_yields_first_id() -> None:
    assert next_public_id(2026, 0) == "AHE-2026-001"


def test_seq_increments_with_padding() -> None:
    assert next_public_id(2026, 41) == "AHE-2026-042"


def test_year_boundary_changes_prefix() -> None:
    assert next_public_id(2027, 0) == "AHE-2027-001"
    assert next_public_id(2099, 998) == "AHE-2099-999"


def test_negative_seq_raises() -> None:
    with pytest.raises(ValueError, match="last_seq must be >= 0"):
        next_public_id(2026, -1)


def test_seq_overflow_raises() -> None:
    with pytest.raises(ValueError, match="last_seq must be <= 998"):
        next_public_id(2026, 999)
    with pytest.raises(ValueError):
        next_public_id(2026, 1000)


def test_year_below_minimum_raises() -> None:
    with pytest.raises(ValueError, match="year must be >= 2000"):
        next_public_id(1999, 0)
