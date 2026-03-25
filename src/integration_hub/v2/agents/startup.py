"""Agent card registration on LiteLLM at startup.

Pushes workflow stages to PostgreSQL and registers each static agent via
``POST /v1/agents``. Retries with bounded exponential backoff if LiteLLM
is still starting.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import httpx

from integration_hub.v2.reasoning.workflow import ALL_WORKFLOW_STAGES, DEFAULT_STAGE
from integration_hub.v2.registry.stages import set_valid_stages

from .definitions import ALL_AGENTS, AgentCard

if TYPE_CHECKING:
    import asyncpg

_log = logging.getLogger(__name__)

_DEFAULT_MAX_RETRIES = 5
_DEFAULT_BASE_DELAY = 0.5
_DEFAULT_MAX_DELAY = 10.0

_LITELLM_AGENTS_PATH = "/v1/agents"


class _RegistrationIncomplete(Exception):
    """Raised when one or more agent registrations received a non-success response."""


def _agent_payload(agent: AgentCard) -> dict[str, object]:
    """Build litellm-compatible ``POST /v1/agents`` payload from an agent card."""
    return {
        "agent_name": agent.name,
        "agent_card_params": {
            "name": agent.name,
            "description": agent.description,
            "version": "1.0",
        },
        "metadata": {
            "stages": list(agent.stages),
            "system": agent.system,
            "categories": list(agent.categories),
        },
    }


def _litellm_headers(api_key: str | None) -> dict[str, str]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _agent_post_succeeded(resp: httpx.Response) -> bool:
    if resp.is_success:
        return True
    text = resp.text.lower()
    return bool(
        resp.status_code in (400, 500) and ("unique constraint" in text or "already exists" in text)
    )


async def _register_all(
    client: httpx.AsyncClient,
    litellm_base: str,
    pool: asyncpg.Pool,
    litellm_api_key: str | None,
) -> None:
    """Push workflow stages to the DB and register every agent card (single attempt).

    Raises:
        _RegistrationIncomplete: When any agent registration is rejected.
    """
    await set_valid_stages(list(ALL_WORKFLOW_STAGES), pool)
    _log.info("Pushed workflow stages to database (default_stage=%s)", DEFAULT_STAGE)

    headers = _litellm_headers(litellm_api_key)
    url = f"{litellm_base.rstrip('/')}{_LITELLM_AGENTS_PATH}"
    failed: list[str] = []
    for agent in ALL_AGENTS:
        resp = await client.post(url, json=_agent_payload(agent), headers=headers)
        if _agent_post_succeeded(resp):
            _log.info("Registered agent '%s' on litellm", agent.name)
        else:
            failed.append(agent.name)
            _log.warning(
                "Failed to register agent '%s': %s %s",
                agent.name,
                resp.status_code,
                resp.text[:200],
            )
    if failed:
        raise _RegistrationIncomplete(f"Agents not registered: {', '.join(failed)}")


async def register_agents_on_marketplace(
    litellm_base: str,
    pool: asyncpg.Pool,
    *,
    litellm_api_key: str | None = None,
    max_retries: int = _DEFAULT_MAX_RETRIES,
    base_delay: float = _DEFAULT_BASE_DELAY,
    max_delay: float = _DEFAULT_MAX_DELAY,
) -> None:
    """POST each agent card to LiteLLM and persist workflow stages in PostgreSQL.

    Retries with exponential backoff when LiteLLM is unreachable or returns errors.

    Args:
        litellm_base: LiteLLM proxy base URL.
        pool: asyncpg pool for ``workflow_stages`` persistence.
        litellm_api_key: Optional master key for LiteLLM management API.
        max_retries: Maximum attempts before giving up.
        base_delay: Initial delay in seconds between retries.
        max_delay: Upper bound on the delay between retries.
    """
    delay = base_delay

    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient() as client:
                await _register_all(client, litellm_base, pool, litellm_api_key)
            return
        except (httpx.HTTPError, _RegistrationIncomplete) as exc:
            _log.warning(
                "Agent registration incomplete (attempt %d/%d): %s",
                attempt,
                max_retries,
                exc,
            )
        if attempt < max_retries:
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_delay)

    _log.error("Gave up registering agents on LiteLLM after %d attempts", max_retries)
