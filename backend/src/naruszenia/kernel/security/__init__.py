"""Composable security primitives: bcrypt for passwords, JWT for tokens.

These are utility *functions* and *frozen dataclasses* — not base classes.
Each slice receives only the helpers it needs via composition.
"""

from naruszenia.kernel.security.passwords import hash_password, verify_password
from naruszenia.kernel.security.tokens import (
    JwtConfig,
    JwtIssuer,
    decode_token,
)

__all__ = [
    "JwtConfig",
    "JwtIssuer",
    "decode_token",
    "hash_password",
    "verify_password",
]
