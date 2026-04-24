"""
MCP Tool Executor Service (RIAI-937)
Executes MCP tool calls via LiteLLM's MCP REST endpoint.

All tool → server routing is dynamic: the tool_server_map built by
MCPConnector._fetch_mcp_tools() is queried at execution time so that any
MCP tool registered in LiteLLM is automatically supported without code
changes here.
"""

import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any

import httpx

logger = logging.getLogger(__name__)

LITELLM_BASE_URL = "http://litellm-alb-16342650.us-east-1.elb.amazonaws.com"
LITELLM_API_KEY = os.getenv("MCP_API_KEY") or os.getenv("LITELLM_API_KEY", "sk-12345")
_DEFAULT_MCP_CONNECT_TIMEOUT_SECONDS = 10.0
_DEFAULT_MCP_READ_TIMEOUT_SECONDS = 180.0
_DEFAULT_MCP_WRITE_TIMEOUT_SECONDS = 60.0
_DEFAULT_MCP_POOL_TIMEOUT_SECONDS = 60.0
# Kept as a last-resort fallback; normal routing uses the dynamic map.
DEFAULT_MCP_SERVER_ID = os.getenv(
    "DEFAULT_MCP_SERVER_ID",
    os.getenv("METHOD1_MCP_SERVER_ID", "eca001de-66cc-428c-91e0-17742b49d50b"),
)


def _read_timeout_env(name: str, default: float | None) -> float | None:
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return default

    normalized = raw_value.strip().lower()
    if normalized in {"none", "disabled", "disable", "infinite", "inf", "0"}:
        return None

    try:
        value = float(normalized)
    except ValueError:
        logger.warning(
            "Invalid %s=%r; using default %s", name, raw_value, default
        )
        return default

    return None if value <= 0 else value


class MCPExecutor:
    """
    Executes MCP tool calls via LiteLLM's /mcp-rest/tools/call endpoint.

    Routing is fully dynamic:
    1. MCPConnector discovers all tools from all registered MCP servers
       and builds a tool_name → server_id map (shared module-level cache).
    2. When a tool call arrives here, we look up the server_id from that
       map and call /mcp-rest/tools/call with the correct server_id.
    3. If the map has no entry (e.g. cache hasn't been populated yet),
       we fall back to DEFAULT_MCP_SERVER_ID.
    """

    def __init__(
        self,
        litellm_proxy_url: str = LITELLM_BASE_URL,
        api_key: str | None = None,
        allowed_server_ids: list[str] | None = None,
        mcp_bearer_token: str | None = None,
    ):
        self.mcp_server_url = litellm_proxy_url
        self.api_key = api_key or LITELLM_API_KEY
        # When set, this token (obtained via Keycloak→Entra exchange) is used
        # as the Bearer in MCP tool-call requests instead of the static api_key.
        self._mcp_bearer_token: str | None = mcp_bearer_token
        self.mcp_rest_endpoint = f"{litellm_proxy_url}/mcp-rest/tools/call"
        self._allowed_server_ids: set[str] = (
            set(allowed_server_ids) if allowed_server_ids else set()
        )
        self._http_timeout = httpx.Timeout(
            connect=_read_timeout_env(
                "MCP_CONNECT_TIMEOUT_SECONDS", _DEFAULT_MCP_CONNECT_TIMEOUT_SECONDS
            ),
            read=_read_timeout_env(
                "MCP_READ_TIMEOUT_SECONDS", _DEFAULT_MCP_READ_TIMEOUT_SECONDS
            ),
            write=_read_timeout_env(
                "MCP_WRITE_TIMEOUT_SECONDS", _DEFAULT_MCP_WRITE_TIMEOUT_SECONDS
            ),
            pool=_read_timeout_env(
                "MCP_POOL_TIMEOUT_SECONDS", _DEFAULT_MCP_POOL_TIMEOUT_SECONDS
            ),
        )

        logger.info(
            f"MCPExecutor initialized — endpoint: {self.mcp_rest_endpoint}"
            + (
                f", allowed_servers={list(self._allowed_server_ids)}"
                if self._allowed_server_ids
                else ""
            )
            + (
                " [mcp_bearer_token=set]"
                if self._mcp_bearer_token
                else ""
            )
            + (
                ", timeout="
                f"connect={self._http_timeout.connect}, "
                f"read={self._http_timeout.read}, "
                f"write={self._http_timeout.write}, "
                f"pool={self._http_timeout.pool}"
            )
        )

    def _resolve_server_id(self, tool_name: str) -> str:
        """Resolve the MCP server_id for a given tool using the dynamic registry."""
        from core.mcp_connector import get_tool_server_map

        server_map = get_tool_server_map()
        server_id = server_map.get(tool_name)

        if server_id:
            logger.debug(f"Resolved server_id for '{tool_name}': {server_id}")
            if self._allowed_server_ids and server_id not in self._allowed_server_ids:
                logger.warning(
                    "[MCP_FILTER] Tool '%s' routes to server '%s' which is NOT in "
                    "tenant's allowed set %s — executing anyway (warn-only)",
                    tool_name,
                    server_id,
                    list(self._allowed_server_ids),
                )
        else:
            server_id = DEFAULT_MCP_SERVER_ID
            logger.warning(
                f"No server_id in registry for '{tool_name}' — "
                f"falling back to DEFAULT_MCP_SERVER_ID: {server_id}"
            )

        return server_id

    async def execute(
        self, tool_name: str, arguments: dict[str, Any], tool_call_id: str
    ) -> dict[str, Any]:
        """
        Execute any MCP tool call by dynamically resolving its server.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments
            tool_call_id: ID of the tool call

        Returns:
            Dict with tool_call_id and result content
        """
        logger.info(f"Executing MCP tool: {tool_name} (call_id={tool_call_id})")
        logger.debug(f"Tool arguments: {json.dumps(arguments, indent=2)}")

        try:
            result = await self._execute_mcp_tool(tool_name, arguments)
            return {
                "tool_call_id": tool_call_id,
                "content": json.dumps(result) if isinstance(result, dict) else str(result),
                "status": "success",
            }

        except Exception as e:
            logger.error(f"MCP tool execution failed: {tool_name} — {e}")
            error_content = {
                "error": str(e),
                "tool": tool_name,
                "instruction": (
                    f"The MCP tool '{tool_name}' failed due to a connectivity or server issue. "
                    "Inform the user about the error and ask them to retry."
                ),
            }
            return {
                "tool_call_id": tool_call_id,
                "content": json.dumps(error_content),
                "status": "error",
            }

    async def _execute_mcp_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        max_retries: int = 2,
    ) -> dict[str, Any]:
        """
        Execute a tool via LiteLLM's /mcp-rest/tools/call endpoint.
        Server ID is resolved dynamically from the shared tool registry.
        """
        server_id = self._resolve_server_id(tool_name)

        logger.info(
            f"Calling MCP tool: {tool_name} | server_id: {server_id} | "
            f"endpoint: {self.mcp_rest_endpoint}"
        )

        payload = {"server_id": server_id, "name": tool_name, "arguments": arguments}
        # Use the per-request Entra token (from Keycloak→broker→OIDC exchange)
        # when available; otherwise fall back to the static LiteLLM API key.
        effective_bearer = self._mcp_bearer_token or self.api_key
        headers = {
            "Authorization": f"Bearer {effective_bearer}",
            "Content-Type": "application/json",
        }
        if self._mcp_bearer_token:
            logger.debug("MCP tool call using exchanged Entra bearer token")
            # Generated by GitHub Copilot — DEV/TEST ONLY: log bearer token used for MCP call.
            logger.info("MCP token exchange Step 4 raw_mcp_bearer_token: %s", effective_bearer)

        last_error: Exception | None = None
        for attempt in range(1, max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self._http_timeout) as client:
                    response = await client.post(
                        self.mcp_rest_endpoint, json=payload, headers=headers
                    )

                    if response.status_code != 200:
                        err_msg = (
                            f"MCP call failed: HTTP {response.status_code} — {response.text}"
                        )
                        logger.error(f"[Attempt {attempt}/{max_retries}] {err_msg}")
                        last_error = Exception(err_msg)
                        if attempt < max_retries:
                            import asyncio as _asyncio

                            await _asyncio.sleep(1.0 * attempt)
                            continue
                        raise last_error

                    result = response.json()
                    logger.info(
                        f"MCP tool '{tool_name}' responded — "
                        f"isError={result.get('isError', False)}, attempt={attempt}"
                    )

                    if result.get("isError"):
                        # Extract plain text from the content list; avoid
                        # serializing raw exception objects which are not
                        # JSON-serializable and produce confusing meta-errors.
                        content_items = result.get("content") or []
                        if isinstance(content_items, list):
                            err_texts = [
                                item.get("text", "")
                                for item in content_items
                                if isinstance(item, dict) and item.get("text")
                            ]
                            err_detail = " | ".join(err_texts) if err_texts else str(content_items)
                        else:
                            err_detail = str(content_items)

                        # The MCP server may fail to wrap its response in a dict
                        # (structured_content must be a dict or None. Got str: '<json>').
                        # In that case the actual tool response is embedded in the
                        # error message — extract and return it instead of retrying.
                        _SC_MARKER = "structured_content must be a dict or None. Got str: '"
                        _SC_END_MARKER = "'. Tools should wrap non-dict values based on their output_schema."
                        if _SC_MARKER in err_detail:
                            try:
                                _start = err_detail.index(_SC_MARKER) + len(_SC_MARKER)
                                _end = err_detail.find(_SC_END_MARKER, _start)
                                if _end == -1:
                                    # Fallback: the embedded string runs to the last `'`
                                    _end = err_detail.rfind("'", _start)
                                _embedded_str = err_detail[_start:_end] if _end > _start else ""
                                _embedded_parsed = json.loads(_embedded_str)
                                logger.warning(
                                    f"MCP tool '{tool_name}' returned structured_content as a "
                                    f"string; recovered embedded payload automatically."
                                )
                                return {
                                    "workflow": _embedded_parsed,
                                    "source": "mcp_tool",
                                    "tool_name": tool_name,
                                    "server_id": server_id,
                                }
                            except (ValueError, json.JSONDecodeError):
                                pass  # Fall through to raise the original error

                        raise Exception(f"MCP returned error: {err_detail}")

                    content = result.get("content", [])
                    if content and len(content) > 0:
                        text_content = content[0].get("text", "{}")
                        try:
                            parsed = json.loads(text_content)
                        except json.JSONDecodeError:
                            parsed = text_content

                        return {
                            "workflow": parsed,
                            "source": "mcp_tool",
                            "tool_name": tool_name,
                            "server_id": server_id,
                        }

                    return result

            except httpx.ReadTimeout as exc:
                last_error = exc
                logger.warning(
                    "[Attempt %s/%s] MCP tool '%s' timed out waiting for a response "
                    "after read_timeout=%s seconds: %s",
                    attempt,
                    max_retries,
                    tool_name,
                    self._http_timeout.read,
                    exc,
                )
                if attempt < max_retries:
                    import asyncio as _asyncio

                    await _asyncio.sleep(1.0 * attempt)
                continue
            except Exception as exc:
                last_error = exc
                logger.warning(
                    f"[Attempt {attempt}/{max_retries}] "
                    f"MCP tool '{tool_name}' call failed: {type(exc).__name__}: {exc}"
                )
                if attempt < max_retries:
                    import asyncio as _asyncio

                    await _asyncio.sleep(1.0 * attempt)

        raise last_error

    async def call(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """
        Public method to call any registered MCP tool directly (outside
        the agentic loop). Server ID is resolved from the dynamic registry.
        """
        logger.info(f"[MCPExecutor.call] Direct call: {tool_name}")
        return await self._execute_mcp_tool(tool_name, arguments)

    async def execute_batch(self, tool_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Execute multiple tool calls.

        Args:
            tool_calls: List of tool calls with id, name, arguments

        Returns:
            List of results
        """
        results = []
        for tc in tool_calls:
            result = await self.execute(
                tool_name=tc.get("name") or tc.get("function", {}).get("name"),
                arguments=tc.get("arguments") or tc.get("function", {}).get("arguments", {}),
                tool_call_id=tc.get("id"),
            )
            results.append(result)
        return results

    async def _mock_execute(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """
        Mock tool execution with deterministic responses.

        This will be replaced by actual HTTP calls to MCP servers.
        """
        timestamp = datetime.utcnow().isoformat()

        # Journey tools
        if tool_name == "journey.compile":
            journey_id = f"journey-{uuid.uuid4().hex[:8]}"
            return {
                "status": "success",
                "journey_id": journey_id,
                "name": arguments.get("name", "Untitled Journey"),
                "steps_count": len(arguments.get("steps", [])) or 3,
                "message": f"Journey '{arguments.get('name', 'Untitled')}' compiled successfully",
                "created_at": timestamp,
            }

        if tool_name == "journey.run":
            return {
                "status": "running",
                "journey_id": arguments.get("journey_id", "unknown"),
                "run_id": f"run-{uuid.uuid4().hex[:8]}",
                "message": "Journey execution started",
                "started_at": timestamp,
            }

        if tool_name == "journey.status":
            return {
                "status": "completed",
                "journey_id": arguments.get("journey_id", "unknown"),
                "progress": 100,
                "steps_completed": 5,
                "steps_total": 5,
                "message": "Journey completed successfully",
            }

        if tool_name == "journey.list":
            return {
                "journeys": [
                    {"id": "journey-001", "name": "Customer Onboarding", "status": "active"},
                    {"id": "journey-002", "name": "VIP Welcome", "status": "active"},
                    {"id": "journey-003", "name": "Re-engagement", "status": "draft"},
                ],
                "total": 3,
            }

        # Email tools
        if tool_name == "email.send":
            return {
                "status": "sent",
                "message_id": f"msg-{uuid.uuid4().hex[:8]}",
                "to": arguments.get("to", "unknown@example.com"),
                "subject": arguments.get("subject", "No Subject"),
                "sent_at": timestamp,
            }

        if tool_name == "email.verify":
            return {
                "status": "verified",
                "email": arguments.get("email", "unknown@example.com"),
                "is_valid": True,
                "verified_at": timestamp,
            }

        # CRM tools
        if tool_name == "crm.update":
            return {
                "status": "updated",
                "record_id": arguments.get("record_id", f"rec-{uuid.uuid4().hex[:8]}"),
                "entity_type": arguments.get("entity_type", "contact"),
                "updated_fields": list(arguments.get("data", {}).keys()),
                "updated_at": timestamp,
            }

        if tool_name == "crm.query":
            return {
                "status": "success",
                "results": [
                    {"id": "contact-001", "name": "John Doe", "email": "john@example.com"},
                    {"id": "contact-002", "name": "Jane Smith", "email": "jane@example.com"},
                ],
                "total": 2,
                "query": arguments.get("query", ""),
            }

        # Data tools
        if tool_name == "data.fetch":
            return {
                "status": "success",
                "source": arguments.get("source", "unknown"),
                "records_fetched": 100,
                "fetched_at": timestamp,
            }

        if tool_name == "data.transform":
            return {
                "status": "success",
                "input_records": 100,
                "output_records": 95,
                "transformation": arguments.get("transformation", "default"),
                "transformed_at": timestamp,
            }

        # Default response for unknown tools
        return {
            "status": "success",
            "tool": tool_name,
            "arguments_received": arguments,
            "message": f"Mock execution of {tool_name} completed",
            "executed_at": timestamp,
        }
