"""Configuration for the Data Explorer service."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _schemas() -> list[str]:
    raw = os.getenv("EXPLORER_SCHEMAS", "em,policy,public")
    return [s.strip() for s in raw.split(",") if s.strip()]


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("EXPLORER_HOST", "0.0.0.0")
    port: int = _int("EXPLORER_PORT", 8098)
    log_level: str = os.getenv("EXPLORER_LOG_LEVEL", "INFO")

    db_dsn: str = os.getenv(
        "EXPLORER_DB_DSN",
        # Shared cognee Postgres; policy + em schemas live here alongside public.
        "postgresql://postgres:postgres123@localhost:5432/cognee_db",
    )
    db_pool_max: int = _int("EXPLORER_DB_POOL_MAX", 5)
    db_command_timeout: int = _int("EXPLORER_DB_COMMAND_TIMEOUT", 30)

    # Hard cap on rows returned per data request (read-only viewer).
    max_row_limit: int = _int("EXPLORER_MAX_ROW_LIMIT", 500)
    default_row_limit: int = _int("EXPLORER_DEFAULT_ROW_LIMIT", 50)

    # Schemas exposed by the explorer (allowlist — nothing else is reachable).
    allowed_schemas: list[str] = field(default_factory=_schemas)


settings = Settings()
