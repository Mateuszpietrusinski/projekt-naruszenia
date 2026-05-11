#!/usr/bin/env bash
# Container entrypoint.
#
# Runs `alembic upgrade head` to bring the database schema in sync with
# the application code, then exec's into whatever command was supplied
# (defaults to uvicorn — see Dockerfile CMD).
#
# Exec'ing instead of running-and-waiting keeps PID 1 as uvicorn, so
# SIGTERM from `docker stop` reaches the server directly and the
# graceful-shutdown path runs.

set -euo pipefail

echo "[entrypoint] alembic upgrade head"
alembic upgrade head

echo "[entrypoint] exec: $*"
exec "$@"
