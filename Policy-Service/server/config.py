"""Configuration for the Common Policy Engine."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("POLICY_HOST", "0.0.0.0")
    port: int = _int("POLICY_PORT", 8096)
    log_level: str = os.getenv("POLICY_LOG_LEVEL", "INFO")

    db_dsn: str = os.getenv(
        "POLICY_DB_DSN",
        "postgresql://postgres:postgres123@localhost:5432/cognee_db",
    )
    db_schema: str = os.getenv("POLICY_DB_SCHEMA", "policy")
    db_pool_max: int = _int("POLICY_DB_POOL_MAX", 10)
    db_command_timeout: int = _int("POLICY_DB_COMMAND_TIMEOUT", 30)

    seed_on_startup: bool = os.getenv("POLICY_SEED_ON_STARTUP", "true").lower() == "true"


settings = Settings()
