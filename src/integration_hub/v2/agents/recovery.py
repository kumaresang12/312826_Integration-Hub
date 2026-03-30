"""Recover runtime-created agents from LiteLLM on startup.

Agents created via the ``create_agent`` tool are persisted in litellm's
PostgreSQL store.  This module fetches them and appends any that are not
already in the static seed set (``ALL_AGENTS``) to the in-memory
registry so they are available for routing immediately after a Hub
restart.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from .definitions import ALL_AGENTS, AgentCard
from .registry import get_agent_by_name, register_agent

_log = logging.getLogger(__name__)

_SEED_NAMES: frozenset[str] = frozenset(a.name for a in ALL_AGENTS)

_HTTP_TIMEOUT_SEC = 30.0

_LITELLM_AGENTS_PATH = "/v1/agents"


def _litellm_headers(api_key: str | None) -> dict[str, str]:
    headers: dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _agent_card_from_litellm(raw: dict[str, Any]) -> AgentCard | None:
    """Convert a raw litellm agent record to an ``AgentCard``.

    Returns ``None`` if the record is missing required fields.
    """
    card = raw.get("agent_card_params") or {}
    meta = raw.get("metadata") or {}

    name = card.get("name") or raw.get("agent_name") or raw.get("name")
    if not isinstance(name, str) or not name:
        return None

    description = card.get("description", "")
    if not isinstance(description, str):
        description = ""

    raw_stages = meta.get("stages", [])
    stages = (
        tuple(s for s in raw_stages if isinstance(s, str)) if isinstance(raw_stages, list) else ()
    )
    if not stages:
        return None

    system = meta.get("system", "")
    if not isinstance(system, str):
        system = ""

    raw_categories = meta.get("categories", [])
    categories = (
        tuple(c for c in raw_categories if isinstance(c, str))
        if isinstance(raw_categories, list)
        else ()
    )

    return AgentCard(
        name=name,
        description=description,
        stages=stages,
        system=system,
        categories=categories,
        is_routing=False,
    )


async def recover_runtime_agents(
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> int:
    """Fetch agents from LiteLLM and register any not in the seed set.

    Args:
        litellm_base: LiteLLM proxy base URL.
        litellm_api_key: Optional master key for management API auth.

    Returns:
        Number of runtime agents recovered and added to the registry.
    """
    url = f"{litellm_base.rstrip('/')}{_LITELLM_AGENTS_PATH}"
    headers = _litellm_headers(litellm_api_key)
    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT_SEC) as client:
            resp = await client.get(url, headers=headers)
    except httpx.HTTPError:
        _log.warning("Failed to fetch agents from LiteLLM for recovery")
        return 0

    if resp.status_code >= 400:
        _log.warning(
            "LiteLLM agents query failed during recovery: %d %s",
            resp.status_code,
            resp.text[:200],
        )
        return 0

    raw = resp.json()
    items: list[dict[str, Any]] = raw if isinstance(raw, list) else raw.get("data", [])

    recovered = 0
    for item in items:
        if not isinstance(item, dict):
            continue

        agent_card = _agent_card_from_litellm(item)
        if agent_card is None:
            continue

        if agent_card.name in _SEED_NAMES:
            continue

        if get_agent_by_name(agent_card.name) is not None:
            continue

        register_agent(agent_card)
        recovered += 1
        _log.info("Recovered runtime agent '%s' from LiteLLM", agent_card.name)

    if recovered:
        _log.info("Recovered %d runtime agent(s) from LiteLLM", recovered)
    else:
        _log.info("No runtime agents to recover from LiteLLM")

    return recovered
