"""Runtime configuration for Integration Hub.

Consolidates settings previously spread across three services:
asset-marketplace, enterprise-memory, and integration-hub.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from os import getenv
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

if TYPE_CHECKING:
    from collections.abc import Callable

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8787
DEFAULT_TIMEOUT_SECONDS = 120.0
DEFAULT_PLACEHOLDER_MODEL = "integration-hub"
DEFAULT_UPSTREAM_MODEL = "default"
DEFAULT_ROUTING_MODEL = "fast"
DEFAULT_LITELLM_BASE = "http://localhost:4001"
DEFAULT_LITELLM_CONFIG_PATH = "litellm_config.yaml"
DEFAULT_DATABASE_URL = "postgresql://localhost:5432/integration_hub"
DEFAULT_LITELLM_DATABASE_URL = "postgresql://localhost:5432/litellm"
_TRAILING_V1_SEGMENT = "/v1"

ENV_HOST = "INTEGRATION_HUB_HOST"
ENV_PORT = "INTEGRATION_HUB_PORT"
ENV_HUB_API_KEY = "INTEGRATION_HUB_API_KEY"
ENV_TIMEOUT_SECONDS = "INTEGRATION_HUB_TIMEOUT_SECONDS"
ENV_PLACEHOLDER_MODEL = "INTEGRATION_HUB_PLACEHOLDER_MODEL"
ENV_UPSTREAM_MODEL = "INTEGRATION_HUB_UPSTREAM_MODEL"
ENV_ROUTING_MODEL = "INTEGRATION_HUB_ROUTING_MODEL"
ENV_LITELLM_BASE = "LITELLM_BASE"
ENV_LITELLM_MASTER_KEY = "LITELLM_MASTER_KEY"
ENV_LITELLM_CONFIG_PATH = "LITELLM_CONFIG_PATH"
ENV_ANTHROPIC_API_KEY = "ANTHROPIC_API_KEY"
ENV_DATABASE_URL = "DATABASE_URL"
ENV_LITELLM_DATABASE_URL = "LITELLM_DATABASE_URL"
ENV_SELF_BASE = "INTEGRATION_HUB_SELF_BASE"
ENV_X_API_KEYS = "X_API_KEYS"


def normalize_base_url(url: str) -> str:
    """Strip trailing slashes and a trailing ``/v1`` segment."""
    base = url.rstrip("/")
    if base.lower().endswith(_TRAILING_V1_SEGMENT):
        return base[: -len(_TRAILING_V1_SEGMENT)].rstrip("/")
    return base


@dataclass(frozen=True)
class IntegrationHubConfig:
    """Unified environment-driven settings for the Integration Hub."""

    host: str
    port: int
    hub_api_key: str | None
    timeout_seconds: float

    placeholder_model: str
    upstream_model: str
    routing_model: str

    litellm_base: str
    """Base URL for the litellm proxy process (e.g. ``http://localhost:4001``)."""

    litellm_master_key: str | None
    """Master key for litellm management API authentication."""

    litellm_config_path: str
    """Path to the litellm YAML config file."""

    anthropic_api_key: str | None

    database_url: str
    """PostgreSQL connection URL for Integration Hub (asyncpg)."""

    litellm_database_url: str
    """PostgreSQL connection URL for LiteLLM Proxy (Prisma)."""

    self_base: str
    """Public base URL of this service (for MCP registration on litellm)."""

    x_api_keys: tuple[str, ...] = ()
    """Comma-separated valid API keys loaded from ``X_API_KEYS`` env var."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "host", self.host.strip() or DEFAULT_HOST)
        object.__setattr__(self, "hub_api_key", _normalize_optional(self.hub_api_key))
        if not isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            object.__setattr__(self, "timeout_seconds", DEFAULT_TIMEOUT_SECONDS)
        object.__setattr__(
            self,
            "placeholder_model",
            _normalize_non_empty(self.placeholder_model, default=DEFAULT_PLACEHOLDER_MODEL),
        )
        object.__setattr__(
            self,
            "upstream_model",
            _normalize_non_empty(self.upstream_model, default=DEFAULT_UPSTREAM_MODEL),
        )
        object.__setattr__(
            self,
            "routing_model",
            _normalize_non_empty(self.routing_model, default=DEFAULT_ROUTING_MODEL),
        )
        object.__setattr__(
            self,
            "litellm_base",
            _normalize_non_empty(
                self.litellm_base, default=DEFAULT_LITELLM_BASE, normalizer=normalize_base_url
            ),
        )
        object.__setattr__(self, "litellm_master_key", _normalize_optional(self.litellm_master_key))
        object.__setattr__(self, "anthropic_api_key", _normalize_optional(self.anthropic_api_key))
        object.__setattr__(
            self,
            "database_url",
            _normalize_non_empty(self.database_url, default=DEFAULT_DATABASE_URL),
        )
        object.__setattr__(
            self,
            "litellm_database_url",
            _normalize_non_empty(self.litellm_database_url, default=DEFAULT_LITELLM_DATABASE_URL),
        )
        if not self.self_base.strip():
            object.__setattr__(self, "self_base", f"http://{self.host}:{self.port}")
        else:
            object.__setattr__(self, "self_base", self.self_base.strip().rstrip("/"))

    @property
    def litellm_auth_header(self) -> str | None:
        """Return a ``Bearer`` header value for litellm, or ``None``."""
        return f"Bearer {self.litellm_master_key}" if self.litellm_master_key else None

    @property
    def litellm_config(self) -> dict[str, object]:
        """Load and return the parsed litellm YAML config."""
        path = Path(self.litellm_config_path)
        if not path.is_file():
            return {}
        with path.open() as f:
            data = yaml.safe_load(f)
        return data if isinstance(data, dict) else {}

    @property
    def anthropic_api_base(self) -> str:
        """Upstream API base for Anthropic-compatible calls (same as litellm_base)."""
        return self.litellm_base

    @property
    def marketplace_base(self) -> str:
        """Alias kept for code that still references marketplace_base (points to litellm)."""
        return self.litellm_base

    @property
    def marketplace_api_key(self) -> str | None:
        """Alias kept for code that still references marketplace_api_key."""
        return self.litellm_master_key


def load_config() -> IntegrationHubConfig:
    """Load ``IntegrationHubConfig`` from environment variables."""
    port_raw = getenv(ENV_PORT, str(DEFAULT_PORT)).strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = DEFAULT_PORT

    return IntegrationHubConfig(
        host=getenv(ENV_HOST, DEFAULT_HOST),
        port=port,
        hub_api_key=getenv(ENV_HUB_API_KEY),
        timeout_seconds=_parse_timeout(getenv(ENV_TIMEOUT_SECONDS)),
        placeholder_model=getenv(ENV_PLACEHOLDER_MODEL, DEFAULT_PLACEHOLDER_MODEL),
        upstream_model=getenv(ENV_UPSTREAM_MODEL, DEFAULT_UPSTREAM_MODEL),
        routing_model=getenv(ENV_ROUTING_MODEL, DEFAULT_ROUTING_MODEL),
        litellm_base=getenv(ENV_LITELLM_BASE, DEFAULT_LITELLM_BASE),
        litellm_master_key=getenv(ENV_LITELLM_MASTER_KEY),
        litellm_config_path=getenv(ENV_LITELLM_CONFIG_PATH, DEFAULT_LITELLM_CONFIG_PATH),
        anthropic_api_key=getenv(ENV_ANTHROPIC_API_KEY),
        database_url=getenv(ENV_DATABASE_URL, DEFAULT_DATABASE_URL),
        litellm_database_url=getenv(ENV_LITELLM_DATABASE_URL, DEFAULT_LITELLM_DATABASE_URL),
        self_base=getenv(ENV_SELF_BASE, ""),
        x_api_keys=tuple(
            k.strip() for k in getenv(ENV_X_API_KEYS, "").split(",") if k.strip()
        ),
    )


def _parse_timeout(raw_timeout: str | None) -> float:
    if raw_timeout is None:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        value = float(raw_timeout)
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS
    if not isfinite(value) or value <= 0:
        return DEFAULT_TIMEOUT_SECONDS
    return value


def _normalize_optional(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_non_empty(
    value: str,
    *,
    default: str,
    normalizer: Callable[[str], str] | None = None,
) -> str:
    candidate = value.strip() or default
    if normalizer is not None:
        candidate = normalizer(candidate)
    return candidate
