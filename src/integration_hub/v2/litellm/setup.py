"""MCP server self-registration on the cloud-deployed litellm proxy."""

from __future__ import annotations

import asyncio
import logging
import os
from typing import TYPE_CHECKING

import httpx

from integration_hub.v2.litellm.mcp_server import HUB_MCP_SERVER_NAME

if TYPE_CHECKING:
    from integration_hub.v2.config import IntegrationHubConfig

_log = logging.getLogger(__name__)


def init_litellm_router(config: IntegrationHubConfig) -> None:
    """No-op — model routing is handled by the cloud-deployed LiteLLM proxy."""
    _log.info("Skipping local litellm Router init (using cloud LiteLLM proxy)")


_MCP_MAX_RETRIES = 10
_MCP_BASE_DELAY = 2.0
_MCP_MAX_DELAY = 30.0


async def register_mcp_on_litellm(
    litellm_base: str,
    auth_header: str | None,
    self_base: str,
    *,
    max_retries: int = _MCP_MAX_RETRIES,
    base_delay: float = _MCP_BASE_DELAY,
    max_delay: float = _MCP_MAX_DELAY,
) -> bool:
    """Register the hub's MCP server on litellm's MCP registry.

    Retries with exponential backoff because litellm may still be starting.
    """
    container_host = os.environ.get("HUB_CONTAINER_HOST", "host.containers.internal")
    hub_port = self_base.rsplit(":", 1)[-1].split("/")[0] if ":" in self_base else "8787"
    payload = {
        "server_name": HUB_MCP_SERVER_NAME,
        "url": f"http://{container_host}:{hub_port}/v2/mcp/",
        "transport": "http",
        "auth_type": "none",
        "mcp_info": {"allow_all_keys": True},
    }
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if auth_header:
        headers["Authorization"] = auth_header

    server_name = payload["server_name"]
    delay = base_delay
    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient() as client:
                list_resp = await client.get(
                    f"{litellm_base}/v1/mcp/server",
                    headers=headers,
                    timeout=10.0,
                )
                if list_resp.status_code < 400:
                    for srv in list_resp.json():
                        if srv.get("server_name") == server_name:
                            sid = srv.get("server_id")
                            if sid:
                                await client.delete(
                                    f"{litellm_base}/v1/mcp/server/{sid}",
                                    headers=headers,
                                    timeout=10.0,
                                )
                resp = await client.post(
                    f"{litellm_base}/v1/mcp/server",
                    json=payload,
                    headers=headers,
                    timeout=30.0,
                )
            if resp.status_code < 400:
                _log.info("Registered MCP server on litellm at %s", litellm_base)
                return True
            _log.warning(
                "litellm MCP registration failed (attempt %d/%d): %d %s",
                attempt,
                max_retries,
                resp.status_code,
                resp.text[:200],
            )
        except httpx.HTTPError as exc:
            _log.warning(
                "litellm unreachable for MCP registration (attempt %d/%d): %s",
                attempt,
                max_retries,
                exc,
            )
        if attempt < max_retries:
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_delay)

    _log.error("Gave up registering MCP server on litellm after %d attempts", max_retries)
    return False
