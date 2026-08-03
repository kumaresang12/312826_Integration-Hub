"""Ask AI configuration loader.

Reads the ``ask_ai`` section of the Context Builder config — the same backing
store used by the Context Builder service:

  * ``MOCK_CONFIG=true``  — reads ``ask_ai`` key from
    ``config/context_builder_config.json`` (local/dev).
  * ``MOCK_CONFIG=false`` — reads the ``ask_ai`` JSONB column from the
    ``ih_context_builder_configs`` Postgres table (production).

The ``${VAR}`` interpolation convention is identical in both modes.

Relevant env vars:
    MOCK_CONFIG                  — true = file, false = DB (default: false)
    CONTEXT_BUILDER_CONFIG_PATH  — overrides path to context_builder_config.json
    ASKAI_CACHE_CONFIG_PATH      — overrides path to askai_cache_config.json
    CONTEXT_BUILDER_TENANT_ID    — tenant to load in DB mode (default: ihtenant1)
    ASKAI_EM_BASE_URL            — Enterprise Memory base URL
    ASKAI_MODEL                  — LLM model (falls back to CHAT_MODEL then "auto")
"""

from __future__ import annotations

import json
import logging
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_ENV_VAR_PATTERN = re.compile(r"\$\{([A-Z0-9_]+)\}")
_MOCK_MODE = os.getenv("MOCK_CONFIG", "false").lower().strip() == "true"
_DEFAULT_TENANT_ID = os.getenv(
    "CONTEXT_BUILDER_TENANT_ID", os.getenv("DEFAULT_TENANT_ID", "ihtenant1")
)

# Applied before interpolation so a bare config works out-of-the-box in dev.
_ENV_DEFAULTS: dict[str, str] = {
    "ASKAI_EM_BASE_URL": "https://dev01.riai-le.accenture.com/riai/enterprise-memory-cognee",
    "ASKAI_MODEL": os.getenv("CHAT_MODEL", "auto"),
    "ASKAI_ROUTER_MODEL": os.getenv("ASKAI_MODEL", os.getenv("CHAT_MODEL", "auto")),
    "ASKAI_EMBEDDING_MODEL": "azure-openai-text-embedding-3-large",
}


def _interpolate_env_vars(raw: str) -> str:
    """Replace ``${VAR_NAME}`` placeholders with environment variable values."""
    unresolved: set[str] = set()

    def _replacer(match: re.Match) -> str:
        var = match.group(1)
        value = os.getenv(var) or _ENV_DEFAULTS.get(var)
        if value is None or value == "":
            unresolved.add(var)
            return match.group(0)
        return value

    interpolated = _ENV_VAR_PATTERN.sub(_replacer, raw)
    if unresolved:
        logger.warning(
            "[ASKAI_CONFIG] %d env var placeholder(s) unresolved: %s",
            len(unresolved),
            sorted(unresolved),
        )
    return interpolated


def _config_file_path() -> Path:
    """Resolve path to context_builder_config.json."""
    override = os.getenv("CONTEXT_BUILDER_CONFIG_PATH")
    if override:
        return Path(override)
    repo_root = Path(__file__).resolve().parent.parent.parent
    return repo_root / "config" / "context_builder_config.json"


def _load_from_file() -> dict[str, Any]:
    """Read ask_ai section from context_builder_config.json (MOCK_CONFIG=true)."""
    path = _config_file_path()
    try:
        raw_text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.error("[ASKAI_CONFIG] config file not found at %s", path)
        raise

    interpolated = _interpolate_env_vars(raw_text)
    full: dict[str, Any] = json.loads(interpolated)
    config = full.get("ask_ai", {})
    if not config:
        logger.warning("[ASKAI_CONFIG] 'ask_ai' section missing from %s", path)
    logger.info("[ASKAI_CONFIG] loaded ask_ai config from file %s", path)
    return config


def _load_from_db(tenant_id: str) -> dict[str, Any]:
    """Read ask_ai column from ih_context_builder_configs (MOCK_CONFIG=false)."""
    from tenantconfig.database import ContextBuilderConfigTable, SessionLocal

    session = SessionLocal()
    try:
        row = (
            session.query(ContextBuilderConfigTable)
            .filter(ContextBuilderConfigTable.tenant_id == tenant_id)
            .one_or_none()
        )
        if row is None or row.ask_ai is None:
            logger.warning(
                "[ASKAI_CONFIG] No ask_ai config in DB for tenant_id=%s — "
                "falling back to file config",
                tenant_id,
            )
            return _load_from_file()

        raw = json.dumps(row.ask_ai)
        interpolated = _interpolate_env_vars(raw)
        config: dict[str, Any] = json.loads(interpolated)
        logger.info(
            "[ASKAI_CONFIG] loaded ask_ai config from DB (tenant_id=%s)", tenant_id
        )
        return config
    except Exception as exc:  # noqa: BLE001
        logger.error(
            "[ASKAI_CONFIG] DB load failed for tenant_id=%s (%r) — "
            "falling back to file config",
            tenant_id,
            exc,
        )
        return _load_from_file()
    finally:
        session.close()


@lru_cache(maxsize=1)
def load_askai_config() -> dict[str, Any]:
    """Load and cache the Ask AI config from the appropriate backing store."""
    if _MOCK_MODE:
        return _load_from_file()
    return _load_from_db(_DEFAULT_TENANT_ID)


def get_em_config() -> dict[str, Any]:
    """Return the Enterprise Memory connection section (base_url, timeout)."""
    return load_askai_config().get("enterprise_memory", {})


def get_em_request_config() -> dict[str, Any]:
    """Return the declarative request descriptor for the EM search call."""
    return load_askai_config().get("request", {})


def get_em_response_config() -> dict[str, Any]:
    """Return the declarative response descriptor for the EM search call."""
    return load_askai_config().get("response", {})


def get_query_router_config() -> dict[str, Any]:
    """Return the query-router (collection/nodeset auto-resolution) config."""
    return load_askai_config().get("query_router", {})


def _cache_config_file_path() -> Path:
    """Resolve path to askai_cache_config.json."""
    override = os.getenv("ASKAI_CACHE_CONFIG_PATH")
    if override:
        return Path(override)
    repo_root = Path(__file__).resolve().parent.parent.parent
    return repo_root / "config" / "askai_cache_config.json"


@lru_cache(maxsize=1)
def load_askai_cache_config() -> dict[str, Any]:
    """Load and cache the Ask AI query-router cache config.

    The cache settings (semantic query cache + collection catalog cache,
    including the embedding model name and similarity threshold) live in a
    dedicated file separate from the Context Builder config.
    """
    path = _cache_config_file_path()
    try:
        raw_text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.warning(
            "[ASKAI_CONFIG] cache config file not found at %s — using defaults", path
        )
        return {}
    interpolated = _interpolate_env_vars(raw_text)
    config: dict[str, Any] = json.loads(interpolated)
    logger.info("[ASKAI_CONFIG] loaded ask_ai cache config from file %s", path)
    return config


def get_askai_cache_config() -> dict[str, Any]:
    """Return the Ask AI cache config (query cache + collection cache)."""
    return load_askai_cache_config()


def get_llm_config() -> dict[str, Any]:
    """Return the LLM answer-generation section of the Ask AI config."""
    return load_askai_config().get("llm", {})
