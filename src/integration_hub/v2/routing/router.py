"""Dynamic agent routing via LLM inference.

Given a set of stage-filtered agents from the internal registry, the router
selects the best one for the user's latest message using a fast routing model
call via the Asset Marketplace's ``/v1/messages`` endpoint (Anthropic format).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import httpx

from integration_hub.v2.agents.registry import get_agents_for_stage
from integration_hub.v2.tools.providers import get_all_provider_skills

if TYPE_CHECKING:
    from integration_hub.v2.reasoning.workflow import WorkflowStage

_log = logging.getLogger(__name__)

_ROUTING_MAX_TOKENS = 32
_ROUTING_TIMEOUT = httpx.Timeout(30.0)

ROUTING_PROMPT_TEMPLATE = (
    "You are a routing supervisor. Your job is to select the single best agent "
    "to handle the user's latest message.\n\n"
    "Available agents:\n{agent_list}\n\n"
    "User's latest message:\n{user_message}\n\n"
    "Reply with ONLY the agent name. Do not explain."
)


def _extract_latest_user_message(messages: list[dict[str, object]]) -> str:
    """Walk messages in reverse to find the latest user text."""
    for msg in reversed(messages):
        if msg.get("role") != "user":
            continue
        content = msg.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    text = block.get("text")
                    if isinstance(text, str):
                        parts.append(text)
            if parts:
                return "\n".join(parts)
    return ""


def _format_agent_list(agents: list[dict[str, object]]) -> str:
    """Format agents as a bullet list of ``name: description`` entries."""
    lines: list[str] = []
    for agent in agents:
        name = agent.get("name", "unknown")
        description = agent.get("description", "")
        lines.append(f"- {name}: {description}")
    return "\n".join(lines)


async def select_agent(
    agents: list[dict[str, object]],
    messages: list[dict[str, object]],
    routing_model: str,
    marketplace_base: str,
    marketplace_api_key: str,
) -> dict[str, object]:
    """Select the best agent for the current turn via a fast LLM routing call.

    The call is made to the Asset Marketplace's ``/v1/messages`` endpoint in
    Anthropic message format.  When only one agent is available, returns it
    immediately without an LLM call.  Falls back to the first agent when the
    routing model returns an unrecognized name.

    Args:
        agents: Stage-filtered agent definitions (must be non-empty).
        messages: Anthropic-format conversation history.
        routing_model: Model alias for the routing call (e.g. ``"fast"``).
        marketplace_base: Asset Marketplace base URL.
        marketplace_api_key: ``LITELLM_MASTER_KEY`` for Marketplace auth.

    Returns:
        The selected agent dict.
    """
    if len(agents) == 1:
        return agents[0]

    agent_names = {str(a.get("name", "")): a for a in agents}
    user_message = _extract_latest_user_message(messages)
    prompt = ROUTING_PROMPT_TEMPLATE.format(
        agent_list=_format_agent_list(agents),
        user_message=user_message or "(no user message)",
    )

    try:
        headers = {"content-type": "application/json"}
        if marketplace_api_key:
            headers["Authorization"] = f"Bearer {marketplace_api_key}"
        async with httpx.AsyncClient(timeout=_ROUTING_TIMEOUT) as client:
            resp = await client.post(
                f"{marketplace_base}/v1/messages",
                headers=headers,
                json={
                    "model": routing_model,
                    "max_tokens": _ROUTING_MAX_TOKENS,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        _log.exception("Routing model call failed; falling back to first agent")
        return agents[0]

    content = data.get("content")
    selected_name = ""
    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, dict):
            selected_name = str(first.get("text", "")).strip()

    if selected_name in agent_names:
        return agent_names[selected_name]

    for name, agent in agent_names.items():
        if name.lower() == selected_name.lower():
            return agent

    return agents[0]


def _collect_skills_for_agent(agent_categories: tuple[str, ...]) -> list[str]:
    """Collect skill descriptions whose category matches the agent's categories."""
    cats = set(agent_categories)
    out: list[str] = []
    for skill in get_all_provider_skills():
        if skill["category"] not in cats:
            continue
        desc = skill["description"]
        if desc.strip():
            out.append(desc)
    return out


def apply_agent_to_payload(
    payload: dict[str, object],
    agent: dict[str, object],
) -> None:
    """Mutate *payload* in place: inject agent system + skills, filter tools.

    The agent's ``system`` is prepended to any existing system text.  Matching
    skills from the provider registry are appended after the agent persona but
    before the existing system text.  Tools are filtered to only those whose
    ``_meta.categories`` overlaps with the agent's categories.  Tools without
    ``_meta.categories`` are kept (they are category-agnostic).

    Args:
        payload: Anthropic-format request body (mutated in place).
        agent: Selected agent dict with ``name``, ``categories``, and optional ``system``.
    """
    raw_categories = agent.get("categories", ())
    agent_categories = tuple(raw_categories) if isinstance(raw_categories, (list, tuple)) else ()
    agent_system = agent.get("system")

    system_parts: list[str] = []
    if isinstance(agent_system, str) and agent_system.strip():
        system_parts.append(agent_system.strip())

    skills = _collect_skills_for_agent(agent_categories)
    system_parts.extend(skills)

    existing = payload.get("system")
    if isinstance(existing, str) and existing.strip():
        system_parts.append(existing.strip())

    if system_parts:
        payload["system"] = "\n\n".join(system_parts)

    raw_tools = payload.get("tools")
    if not isinstance(raw_tools, list):
        return

    agent_cat_set = set(agent_categories)
    filtered: list[object] = []
    removed: list[tuple[str, list[str]]] = []
    for tool in raw_tools:
        if not isinstance(tool, dict):
            filtered.append(tool)
            continue

        name = tool.get("name", "?")

        # Accept either `_meta` (frontend) or `meta` (gateway/proxy) keys.
        meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else tool.get("meta")
        if not isinstance(meta, dict):
            filtered.append(tool)
            continue

        tool_categories = meta.get("categories")
        if not isinstance(tool_categories, list):
            filtered.append(tool)
            continue

        if agent_cat_set & set(tool_categories):
            filtered.append(tool)
        else:
            removed.append((str(name), list(tool_categories)))

    agent_name = agent.get("name", "?")
    kept = sorted(str(t.get("name", "?")) for t in filtered if isinstance(t, dict))
    _log.info(
        "[category-filter] agent=%s categories=%s | %d/%d tools kept: %s",
        agent_name,
        sorted(agent_cat_set),
        len(filtered),
        len(raw_tools),
        kept,
    )
    if removed:
        for name, cats in removed:
            _log.debug(
                "[category-filter] REMOVED %s — tool_categories=%s not in agent_categories=%s",
                name,
                cats,
                sorted(agent_cat_set),
            )

    payload["tools"] = filtered


def strip_routing_metadata(payload: dict[str, object]) -> None:
    """Remove per-tool ``_meta`` before forwarding upstream.

    Args:
        payload: Anthropic-format request body (mutated in place).
    """
    raw_tools = payload.get("tools")
    if not isinstance(raw_tools, list):
        return

    cleaned: list[object] = []
    for tool in raw_tools:
        if not isinstance(tool, dict):
            cleaned.append(tool)
            continue

        # Strip both `_meta` and `meta` keys before forwarding upstream.
        if "_meta" in tool or "meta" in tool:
            cleaned.append({k: v for k, v in tool.items() if k not in ("_meta", "meta")})
        else:
            cleaned.append(tool)
    payload["tools"] = cleaned


async def apply_dynamic_routing(
    payload: dict[str, object],
    routing_model: str,
    stage: WorkflowStage,
    marketplace_base: str,
    marketplace_api_key: str,
) -> None:
    """Select the best agent from the internal registry, apply it, and strip metadata.

    Agents are loaded from the Hub's agent registry, filtered by *stage*.
    Matching skills from the provider registry are merged into the selected
    agent's system prompt.  The routing LLM call goes through the Asset
    Marketplace's ``/v1/messages`` endpoint.

    Args:
        payload: Anthropic-format request body (mutated in place).
        routing_model: Model alias for the routing LLM call (e.g. ``"fast"``).
        stage: Current workflow stage (used to filter agents from the registry).
        marketplace_base: Asset Marketplace base URL.
        marketplace_api_key: ``LITELLM_MASTER_KEY`` for Marketplace auth.
    """
    agents = get_agents_for_stage(stage)

    if agents:
        messages_list = payload.get("messages")
        msgs = messages_list if isinstance(messages_list, list) else []
        agent = await select_agent(
            agents, msgs, routing_model, marketplace_base, marketplace_api_key
        )
        apply_agent_to_payload(payload, agent)

    strip_routing_metadata(payload)
