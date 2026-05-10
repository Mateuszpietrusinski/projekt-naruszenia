"""bcrypt-based password hashing.

Two pure functions. No class. No state. Compose into auth use cases.
"""

from __future__ import annotations

import bcrypt


def hash_password(plain: str, *, cost: int = 12) -> str:
    """Return a bcrypt hash of ``plain`` at the given cost factor."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=cost)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Return True iff ``plain`` matches ``hashed``."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
