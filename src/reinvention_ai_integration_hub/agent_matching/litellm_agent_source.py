"""
LiteLLM A2A Agent Source
========================

Fetches agents from the LiteLLM A2A agent store (GET /v1/agents) and
adapts each card into the internal ``AgentRegistry`` shape so the existing
``SingleShotAgentMatcher`` prompt-builder, validation logic, and fallback
path can be used without modification.

Activated when the env var ``AGENT_SOURCE=litellm_a2a`` (default).
Fallback to the local IH registry: ``AGENT_SOURCE=registry``.

LiteLLM /v1/agents response shapes handled:
  - OpenAI-list:  {"object": "list", "data": [{...}, ...]}
  - Flat array:   [{...}, ...]
  - Single card:  {...}

Each card is expected to follow the A2A AgentCard structure, but the adapter
gracefully handles missing fields.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

import httpx

from models.agent_registry import AgentProvider, AgentRegistry, AgentType

logger = logging.getLogger(__name__)

# ── Field-name aliases used by different LiteLLM / A2A versions ──────────────
_ID_KEYS = ("agentId", "agent_id", "id")
_NAME_KEYS = ("name", "agent_name", "agentName", "display_name")
_DESC_KEYS = ("description", "desc")
_IN_KEYS = ("defaultInputModes", "supported_input_modes", "inputModes")
_OUT_KEYS = ("defaultOutputModes", "supported_output_modes", "outputModes")

# Provider label → AgentProvider enum value
_PROVIDER_MAP: Dict[str, str] = {
    "amazon": AgentProvider.AWS_BEDROCK,
    "aws": AgentProvider.AWS_BEDROCK,
    "bedrock": AgentProvider.AWS_BEDROCK,
    "microsoft": AgentProvider.AZURE_AI_FOUNDRY,
    "azure": AgentProvider.AZURE_AI_FOUNDRY,
    "google": AgentProvider.VERTEX_AI,
    "vertex": AgentProvider.VERTEX_AI,
    "langgraph": AgentProvider.LANGGRAPH,
    "langchain": AgentProvider.LANGGRAPH,
    "crewai": AgentProvider.CREWAI,
}


def _first(d: Dict[str, Any], keys) -> Any:
    """Return the first value found for any key in *keys*, or None."""
    for k in keys:
        v = d.get(k)
        if v is not None:
            return v
    return None


def _adapt_a2a_card(card: Dict[str, Any]) -> Optional[AgentRegistry]:
    """
    Convert a raw A2A agent card dict into an ``AgentRegistry`` instance.

    Returns None if the card is missing the mandatory ``agent_id`` field so
    invalid entries are silently skipped.
    
    Handles LiteLLM's nested structure where the A2A card data is in
    ``agent_card_params`` while agent_id/agent_name are at the top level.
    """
    agent_id = _first(card, _ID_KEYS)
    if not agent_id:
        logger.warning("[LiteLLMAgentSource] Skipping card with no agent_id: %s", card)
        return None

    # LiteLLM nests the actual A2A card in 'agent_card_params'
    # Extract that if present, otherwise use card as-is
    a2a_card = card.get("agent_card_params", card)
    
    # agent_name can be at top level or in the nested card
    agent_name = _first(card, _NAME_KEYS) or _first(a2a_card, _NAME_KEYS) or str(agent_id)
    description = _first(a2a_card, _DESC_KEYS)

    # ── Skills ────────────────────────────────────────────────────────────────
    raw_skills: List[Dict[str, Any]] = a2a_card.get("skills", []) or []
    skills: List[Dict[str, Any]] = []
    for s in raw_skills:
        if isinstance(s, dict):
            skills.append(
                {
                    "id": s.get("id") or s.get("name") or "unknown",
                    "name": s.get("name") or s.get("id") or "unknown",
                    "description": s.get("description"),
                }
            )

    # ── Input / output modes ──────────────────────────────────────────────────
    input_modes: List[str] = _first(a2a_card, _IN_KEYS) or ["text"]
    output_modes: List[str] = _first(a2a_card, _OUT_KEYS) or ["text"]
    # Normalise single strings to list
    if isinstance(input_modes, str):
        input_modes = [input_modes]
    if isinstance(output_modes, str):
        output_modes = [output_modes]

    # ── Provider ──────────────────────────────────────────────────────────────
    raw_provider = ""
    provider_field = a2a_card.get("provider")
    if isinstance(provider_field, dict):
        raw_provider = provider_field.get("organization", "") or ""
    elif isinstance(provider_field, str):
        raw_provider = provider_field

    provider = AgentProvider.UNIVERSAL_PROVIDER
    for kw, val in _PROVIDER_MAP.items():
        if kw in raw_provider.lower():
            provider = val
            break

    # ── URL ───────────────────────────────────────────────────────────────────
    url = a2a_card.get("url") or None

    logger.debug(
        "[LiteLLMAgentSource] Adapted agent %s: name=%s, skills=%d, description=%s",
        agent_id,
        agent_name,
        len(skills),
        description[:50] + "..." if description and len(description) > 50 else description,
    )

    return AgentRegistry(
        agent_id=str(agent_id),
        agent_name=str(agent_name),
        agent_type=AgentType.A2A,
        provider=provider,
        description=description,
        skills=skills or None,
        supported_input_modes=input_modes,
        supported_output_modes=output_modes,
        url=url,
        is_active=True,
        # Preserve the raw card for downstream reference
        agent_card=card,
        # Populate runtime.http_config.base_url so the executor can reach
        # this agent via the A2A SDK without a DB lookup.
        runtime={"http_config": {"base_url": url}} if url else None,
    )


class LiteLLMAgentSource:
    """
    Fetches agents from the LiteLLM A2A store and returns them as
    ``List[AgentRegistry]`` so they can drop straight into
    ``SingleShotAgentMatcher`` without any other code changes.

    Usage::

        source = LiteLLMAgentSource(
            proxy_url="https://my-litellm.example.com",
            api_key="sk-...",
        )
        agents = await source.get_all_agents()

    If the LiteLLM endpoint returns 0 agents or the request fails, an empty
    list is returned and the matcher's existing ``if not agents`` guard will
    raise ``SingleShotAgentMatcherError("No active agents available")``.
    """

    def __init__(
        self,
        proxy_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 10.0,
    ) -> None:
        self._proxy_url = (
            proxy_url or os.getenv("LITELLM_PROXY_URL", "")
        ).rstrip("/")
        self._api_key = api_key or os.getenv("LITELLM_PROXY_API_KEY", "")
        self._timeout = timeout

    async def get_all_agents(self, active_only: bool = True) -> List[AgentRegistry]:
        """
        Fetch all agents from ``GET {proxy_url}/v1/agents``.

        ``active_only`` is accepted for interface compatibility with
        ``AgentRegistryService`` but ignored — LiteLLM only returns active agents.
        """
        if not self._proxy_url:
            logger.warning(
                "[LiteLLMAgentSource] LITELLM_PROXY_URL not set — returning empty agent list."
            )
            return []

        url = f"{self._proxy_url}/v1/agents"
        headers: Dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(url, headers=headers)
                resp.raise_for_status()
                body = resp.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "[LiteLLMAgentSource] GET /v1/agents returned %s — returning empty agent list. "
                "Details: %s",
                exc.response.status_code,
                exc.response.text[:400],
            )
            return []
        except Exception as exc:
            logger.warning(
                "[LiteLLMAgentSource] Failed to fetch agents from LiteLLM: %s — "
                "returning empty agent list.",
                exc,
            )
            return []

        # ── Normalise response shape ──────────────────────────────────────────
        raw_cards: List[Any] = []
        if isinstance(body, dict):
            raw_cards = body.get("data", []) or body.get("agents", [])
            # Single-card response wrapped in a dict
            if not raw_cards and body.get("agentId") or body.get("agent_id") or body.get("id"):
                raw_cards = [body]
        elif isinstance(body, list):
            raw_cards = body

        agents: List[AgentRegistry] = []
        for card in raw_cards:
            if not isinstance(card, dict):
                continue
            adapted = _adapt_a2a_card(card)
            if adapted is not None:
                agents.append(adapted)

        logger.info(
            "[LiteLLMAgentSource] Fetched %d agent(s) from LiteLLM A2A (%s)",
            len(agents),
            url,
        )
        return agents
