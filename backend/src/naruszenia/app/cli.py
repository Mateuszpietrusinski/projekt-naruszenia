"""CLI entry point for the naruszenia backend.

Commands:
    seed-admin EMAIL PASSWORD   Create or update one admin user.

Run with::

    uv run naruszenia seed-admin alice@example.com 'Sup3rS3cret!'

Uses :mod:`argparse` (stdlib) so no third-party CLI dep is required.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from datetime import UTC, datetime

from sqlalchemy import select

from naruszenia.kernel.identity.config import get_settings
from naruszenia.kernel.persistence import create_engine, create_session_factory
from naruszenia.kernel.security.passwords import hash_password
from naruszenia.slices.auth.adapters.driven.models import admin_user_table

__all__ = ["main", "seed_admin"]


async def seed_admin(*, email: str, password: str) -> str:
    """Create or update one admin user.

    Returns the action taken (``"created"`` or ``"updated"``) so callers can
    surface it. The password is bcrypt-hashed via the kernel
    :func:`hash_password` helper. Reads only the standard ``Settings`` load
    path; no extra env vars.
    """
    settings = get_settings()
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    hashed = hash_password(password)
    try:
        async with factory() as session:
            existing = (
                await session.execute(
                    select(admin_user_table.c.id).where(admin_user_table.c.email == email)
                )
            ).first()
            if existing is None:
                await session.execute(
                    admin_user_table.insert().values(
                        id=uuid.uuid4(),
                        email=email,
                        password_hash=hashed,
                        is_active=True,
                        created_at=datetime.now(tz=UTC),
                    )
                )
                action = "created"
            else:
                await session.execute(
                    admin_user_table.update()
                    .where(admin_user_table.c.id == existing[0])
                    .values(password_hash=hashed, is_active=True)
                )
                action = "updated"
            await session.commit()
        return action
    finally:
        await engine.dispose()


def _build_parser() -> argparse.ArgumentParser:
    """Build the top-level argparse parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="naruszenia",
        description="naruszenia backend management CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    seed = sub.add_parser("seed-admin", help="Create or update one admin user.")
    seed.add_argument("email", help="Admin email address.")
    seed.add_argument("password", help="Plain-text password (will be bcrypt-hashed).")
    return parser


def main() -> int:
    """Run the CLI; return the process exit code."""
    parser = _build_parser()
    args = parser.parse_args()
    if args.command == "seed-admin":
        action = asyncio.run(seed_admin(email=args.email, password=args.password))
        sys.stdout.write(f"admin {args.email}: {action}\n")
        return 0
    parser.print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
