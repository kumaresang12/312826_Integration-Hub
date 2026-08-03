"""Resolve LiteLLM proxy configuration for Ask AI.

Mirrors ``DocumentRetrievalService._get_litellm_config``: prefer per-tenant
settings (loaded from the tenant config DB) and fall back to environment
variables so the service still works standalone without a tenant record.
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

_DEFAULT_PROXY_URL = "http://litellm-alb-16342650.us-east-1.elb.amazonaws.com"


def resolve_litellm_config(tenant_config: Any | None = None) -> tuple[str, str]:
    """Return ``(litellm_url, litellm_api_key)``.

    Args:
        tenant_config: Optional ``TenantConfig`` with ``litellm_proxy_url`` and
            ``litellm_api_key`` attributes. When provided, it takes precedence.
    """
    if tenant_config is not None:
        url = getattr(tenant_config, "litellm_proxy_url", None)
        if url:
            api_key = getattr(tenant_config, "litellm_api_key", None) or ""
            return url.rstrip("/"), api_key

    url = os.getenv("LITELLM_PROXY_URL", _DEFAULT_PROXY_URL).rstrip("/")
    api_key = os.getenv("MCP_API_KEY") or os.getenv("LITELLM_API_KEY", "")
    return url, api_key


def resolve_model(tenant_config: Any | None = None, configured_model: str | None = None) -> str:
    """Resolve the model name for Ask AI answer generation.

    Precedence: explicit ``configured_model`` (from askai_config.json) →
    ``ASKAI_MODEL`` env → tenant default model → ``CHAT_MODEL`` env → ``"auto"``.
    """
    if configured_model and configured_model.strip():
        return configured_model.strip()

    env_model = os.getenv("ASKAI_MODEL")
    if env_model:
        return env_model

    if tenant_config is not None:
        tenant_model = getattr(tenant_config, "default_model", None) or getattr(
            tenant_config, "model", None
        )
        if tenant_model:
            return tenant_model

    return os.getenv("CHAT_MODEL", "auto")
