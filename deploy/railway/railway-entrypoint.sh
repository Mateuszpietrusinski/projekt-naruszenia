#!/usr/bin/env bash
# Container start: apply migrations (Postgres is reachable at runtime over the
# Railway private network, not at build time), then run caddy + uvicorn.
set -euo pipefail

echo "[entrypoint] Running migrations (alembic upgrade head)..."
alembic upgrade head

echo "[entrypoint] Starting supervisord (caddy + uvicorn)..."
exec supervisord -c /etc/supervisord.conf
