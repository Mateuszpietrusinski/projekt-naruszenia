"""Pydantic-driven application settings.

This is the ONLY module that may read ``os.environ``. Slices and other kernel
modules receive the values they need via the composition root.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Runtime environment selector."""

    development = "development"
    production = "production"


class Settings(BaseSettings):
    """Application settings, populated from environment variables.

    Loaded once at process start. Pass concrete values into slices via the
    composition root — never call ``get_settings()`` from inside a slice.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    naruszenia_env: Environment = Environment.development

    database_url: str = Field(
        default="postgresql+asyncpg://naruszenia:naruszenia_dev@localhost:5432/naruszenia",
    )

    jwt_secret: SecretStr = Field(default=SecretStr("change-me"))
    jwt_access_token_ttl_minutes: int = 15
    jwt_refresh_token_ttl_days: int = 7

    attachments_dir: Path = Path("./data/attachments")
    max_attachment_size_mb: int = 10

    intake_rate_limit_per_minute: int = 10
    login_rate_limit_per_minute: int = 5
    # chore-quality-pass P1.9 / design.md D6: per-IP rate limit on the CSV
    # register dump and the per-incident UODO PDF endpoints. Dev value is
    # 10x production so manual testing is not impeded; production overrides
    # via env var ``NARUSZENIA_EXPORT_RATE_LIMIT_PER_MINUTE``.
    export_rate_limit_per_minute: int = 300

    # chore-quality-pass P1.4 / design.md D3 deprecation flag. When ``False``
    # (default — one-release deprecation window) the admin-review PATCH
    # endpoint accepts requests without an ``If-Match`` header and emits a
    # ``Deprecation: true`` response header. When ``True`` the endpoint
    # returns HTTP 428 Precondition Required for any PATCH without
    # ``If-Match``.
    enforce_if_match: bool = False

    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    host: str = "0.0.0.0"  # noqa: S104 — dev/container default; production sets explicit value
    port: int = 8000

    @property
    def is_production(self) -> bool:
        """Return True iff the runtime environment is ``production``."""
        return self.naruszenia_env is Environment.production


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide ``Settings`` instance.

    Cached so env parsing runs once. Reset cache in tests via
    ``get_settings.cache_clear()`` after monkeypatching env vars.
    """
    return Settings()
