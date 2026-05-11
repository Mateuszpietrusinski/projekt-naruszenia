# syntax=docker/dockerfile:1.7
#
# Multi-stage Dockerfile for the naruszenia backend.
#
# Stage `builder` resolves Python dependencies with uv into a frozen
# `.venv/` directory that is then copied verbatim into the runtime stage.
# Splitting the stages keeps the runtime image free of build toolchains
# (gcc, headers, uv cache) while still pinning every package to the
# checked-in uv.lock.
#
# Native libraries WeasyPrint binds to (pango, cairo, gdk-pixbuf, gobject)
# AND python-magic (libmagic1) are installed in the runtime stage. The
# Linux .so names differ from the macOS .dylib names — this Dockerfile is
# the source of truth for the Linux dep set.

# ---------- Stage 1: builder ------------------------------------------------
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv

# uv is copied verbatim from its official image — the canonical Docker
# install pattern from the uv docs. Version-pinned to keep builds
# reproducible; bump it deliberately when uv ships a new release.
COPY --from=ghcr.io/astral-sh/uv:0.5.4 /uv /uvx /usr/local/bin/

WORKDIR /app

# Build context is the repo root (see docker-compose.yml). The README
# lives one dir above `backend/` and `pyproject.toml` references it via
# `readme = "../README.md"`, so we mirror that two-level layout inside
# the builder stage: `pyproject.toml` and `uv.lock` live at /app/, and
# /README.md sits at the parent of /app — exactly what uv expects.
COPY README.md /README.md
COPY backend/pyproject.toml backend/uv.lock ./

# `--frozen` errors out if the lock would need to change — exactly what
# CI/Docker builds want.
RUN uv sync --frozen --no-install-project --no-dev

# Now bring in the source and install the project itself into the venv.
COPY backend/src ./src
COPY backend/alembic.ini ./alembic.ini
COPY backend/alembic ./alembic
COPY backend/scripts ./scripts

RUN uv sync --frozen --no-dev

# ---------- Stage 2: runtime ------------------------------------------------
FROM python:3.12-slim AS runtime

# WeasyPrint needs the Pango / Cairo / gdk-pixbuf stack to render PDFs.
# python-magic needs libmagic1 for MIME sniffing in slice-attachments.
# fonts-dejavu + fonts-liberation cover Latin + Polish glyphs in the
# UODO PDF template; without them WeasyPrint falls back to a glyphless
# substitution font and renders empty rectangles.
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libcairo2 \
        libgdk-pixbuf-2.0-0 \
        libffi8 \
        libmagic1 \
        shared-mime-info \
        fonts-dejavu \
        fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:${PATH}" \
    PYTHONPATH="/app/src" \
    NARUSZENIA_ENV=development

WORKDIR /app

# Copy the resolved virtualenv + source from the builder stage. Using
# COPY --from keeps the final image free of uv / gcc / pip caches.
COPY --from=builder /app/.venv ./.venv
COPY --from=builder /app/src ./src
COPY --from=builder /app/alembic.ini ./alembic.ini
COPY --from=builder /app/alembic ./alembic
COPY --from=builder /app/scripts ./scripts

# Entrypoint runs `alembic upgrade head` before exec'ing the supplied
# command, so `docker compose up` brings up a schema-current backend on
# a fresh database without manual steps.
COPY backend/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["uvicorn", "naruszenia.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
