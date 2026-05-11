"""Idempotently upsert a single admin user for local development.

Reads the kernel settings, hashes the supplied password with bcrypt (cost
identical to the production auth flow), and writes one row to the ``user``
table. Re-running with the same email updates the password hash in place.

Usage::

    cd backend
    uv run python scripts/seed_admin.py --email dpo@example.com --password 'Sup3rS3cret!'

The script is a thin developer convenience — slices and the kernel never
import from it. It intentionally lives outside ``src/`` so production
builds do not ship it.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from naruszenia.kernel.identity.config import Settings, get_settings
from naruszenia.kernel.persistence.engine import create_engine
from naruszenia.kernel.security.passwords import hash_password


async def upsert_admin(engine: AsyncEngine, email: str, password: str) -> tuple[str, bool]:
    """Insert or update an admin user, returning ``(id, was_created)``."""
    password_hash = hash_password(password)
    now = datetime.now(UTC)
    async with engine.begin() as conn:
        existing = await conn.execute(
            text('SELECT id FROM "user" WHERE email = :email'),
            {"email": email},
        )
        row = existing.first()
        if row is not None:
            await conn.execute(
                text(
                    'UPDATE "user" SET password_hash = :hash, is_active = TRUE WHERE email = :email'
                ),
                {"hash": password_hash, "email": email},
            )
            return (str(row[0]), False)
        user_id = uuid.uuid4()
        await conn.execute(
            text(
                'INSERT INTO "user" '
                "(id, email, password_hash, is_active, created_at) "
                "VALUES (:id, :email, :hash, TRUE, :now)"
            ),
            {"id": user_id, "email": email, "hash": password_hash, "now": now},
        )
        return (str(user_id), True)


async def main(email: str, password: str) -> int:
    """Wire settings + engine and run the upsert."""
    settings: Settings = get_settings()
    engine = create_engine(settings)
    try:
        user_id, created = await upsert_admin(engine, email, password)
    finally:
        await engine.dispose()
    verb = "created" if created else "updated password for"
    print(f"OK: {verb} admin id={user_id} email={email}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed a local-dev admin user.")
    parser.add_argument("--email", required=True, help="admin email address")
    parser.add_argument(
        "--password", required=True, help="plaintext password (≥8 chars recommended)"
    )
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args.email, args.password)))
