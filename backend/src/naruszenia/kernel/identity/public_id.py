"""Format human-readable breach report IDs in ``AHE-YYYY-NNN`` form.

Pure formatter — no I/O, no state. The caller (slice repository) owns sequence
isolation; this module only formats the result.
"""

from __future__ import annotations

from naruszenia.kernel.shared_kernel.types import PublicId

__all__ = ["next_public_id"]

_YEAR_MIN = 2000
_SEQ_MAX = 998


def next_public_id(year: int, last_seq: int) -> PublicId:
    """Return the next ``PublicId`` for the given calendar year.

    ``last_seq`` is the count of incidents already recorded in ``year``
    (zero-based: passing 0 yields ``AHE-YYYY-001``). Sequence isolation is the
    caller's responsibility; this function is a pure formatter.

    Args:
        year: Four-digit calendar year (must be >= 2000).
        last_seq: Count of prior incidents within ``year`` (0..998 inclusive).

    Returns:
        A ``PublicId`` of form ``AHE-{year}-{seq:03d}`` where ``seq = last_seq + 1``.

    Raises:
        ValueError: if ``year < 2000``, ``last_seq < 0``, or ``last_seq >= 999``.
    """
    if year < _YEAR_MIN:
        raise ValueError(f"year must be >= {_YEAR_MIN}, got {year}")
    if last_seq < 0:
        raise ValueError(f"last_seq must be >= 0, got {last_seq}")
    if last_seq > _SEQ_MAX:
        raise ValueError(f"last_seq must be <= {_SEQ_MAX}, got {last_seq}")
    return PublicId(f"AHE-{year}-{last_seq + 1:03d}")
