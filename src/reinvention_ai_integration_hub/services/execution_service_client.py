"""
Execution Service HTTP Client
==============================

Async HTTP client for the Journey Builder to communicate with the
Execution Service exclusively via REST API.

Uses ``EXECUTION_SERVICE_URL`` env var. If not set, defaults to the co-located
Journey Builder app URL derived from ``APP_HOST``/``APP_PORT``.
"""

import json
import logging
import os
from collections.abc import AsyncIterator
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_DEFAULT_EXECUTION_SERVICE_URL = "http://localhost:8002"


def _resolve_default_execution_service_url() -> str:
    """Resolve execution-service URL, preferring explicit env override."""
    explicit_url = (os.getenv("EXECUTION_SERVICE_URL") or "").strip()
    if explicit_url:
        return explicit_url.rstrip("/")

    host = (os.getenv("APP_HOST") or "localhost").strip() or "localhost"
    if host in {"0.0.0.0", "::", "[::]"}:
        host = "localhost"
    port = (os.getenv("APP_PORT") or "8002").strip() or "8002"
    return f"http://{host}:{port}"


class ExecutionServiceClient:
    """
    HTTP client for JB → Execution Service communication.

    All execution-related operations go through this client.
    The execution service can be co-located (same container, different port)
    or a remote service — controlled by ``EXECUTION_SERVICE_URL``.
    """

    def __init__(self, base_url: str | None = None, timeout: float = 120.0) -> None:
        self._base_url = (base_url or _resolve_default_execution_service_url()).rstrip(
            "/"
        ) or _DEFAULT_EXECUTION_SERVICE_URL
        self._timeout = timeout
        self._client: httpx.AsyncClient | None = None
        logger.info("ExecutionServiceClient configured: base_url=%s", self._base_url)

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout, connect=10.0),
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    def _headers(self, tenant_id: str, token: str | None = None) -> dict[str, str]:
        h: dict[str, str] = {"tenant-id": tenant_id, "Content-Type": "application/json"}
        if token:
            h["Authorization"] = f"Bearer {token}"
        return h

    # ── Journey CRUD ──────────────────────────────────────────────────

    async def create_journey(
        self,
        tenant_id: str,
        phases: list[dict[str, Any]] | None = None,
        matching_payload: dict[str, Any] | None = None,
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys — create a new journey."""
        body: dict[str, Any] = {}
        if phases:
            body["phases"] = phases
        elif matching_payload:
            # Prefer the canonical phases shape for create_journey payloads.
            # Agent-matching output usually arrives as {"matches": [...], ...}.
            # Convert it to {"phases": [...]} for API consistency.
            matches = (
                matching_payload.get("matches")
                if isinstance(matching_payload, dict)
                else None
            )
            if isinstance(matches, list) and matches:
                body["phases"] = matches
            else:
                body["matching_payload"] = matching_payload

        client = await self._get_client()
        resp = await client.post(
            "/v1/journeys",
            json=body,
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def get_journey_state(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """GET /v1/journeys/{journey_id} — get journey state."""
        client = await self._get_client()
        resp = await client.get(
            f"/v1/journeys/{journey_id}",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def get_journey_payload(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """GET /v1/journeys/{journey_id}/payload — get stored payload."""
        client = await self._get_client()
        resp = await client.get(
            f"/v1/journeys/{journey_id}/payload",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def update_journey(
        self,
        tenant_id: str,
        journey_id: str,
        phases: list[dict[str, Any]],
        token: str | None = None,
    ) -> dict[str, Any]:
        """PATCH /v1/journeys/{journey_id} — update journey payload."""
        client = await self._get_client()
        resp = await client.patch(
            f"/v1/journeys/{journey_id}",
            json={"phases": phases},
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def cancel_journey(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """DELETE /v1/journeys/{journey_id} — cancel journey."""
        client = await self._get_client()
        resp = await client.delete(
            f"/v1/journeys/{journey_id}",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    # ── Execution ─────────────────────────────────────────────────────

    async def execute_journey_stream(
        self,
        tenant_id: str,
        journey_id: str,
        phase_ids: list[str] | None = None,
        step_ids: list[str] | None = None,
        token: str | None = None,
    ) -> AsyncIterator[str]:
        """
        POST /v1/journeys/{journey_id}/execute/stream — start execution
        and yield SSE event lines as they arrive.
        """
        body: dict[str, Any] = {}
        if phase_ids:
            body["phase_ids"] = phase_ids
        if step_ids:
            body["step_ids"] = step_ids

        client = await self._get_client()
        async with client.stream(
            "POST",
            f"/v1/journeys/{journey_id}/execute/stream",
            json=body or None,
            headers=self._headers(tenant_id, token),
            timeout=httpx.Timeout(600.0, connect=10.0),
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line:
                    yield line + "\n"

    async def stream_journey_events(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> AsyncIterator[str]:
        """
        GET /v1/journeys/{journey_id}/stream — attach to running execution
        and yield SSE event lines.
        """
        client = await self._get_client()
        async with client.stream(
            "GET",
            f"/v1/journeys/{journey_id}/stream",
            headers=self._headers(tenant_id, token),
            timeout=httpx.Timeout(600.0, connect=10.0),
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line:
                    yield line + "\n"

    # ── HITL / Input ──────────────────────────────────────────────────

    async def send_journey_input(
        self,
        tenant_id: str,
        journey_id: str,
        signal: str,
        step_id: str,
        payload: dict[str, Any] | None = None,
        comment: str | None = None,
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{journey_id}/input — send HITL signal."""
        body: dict[str, Any] = {"signal": signal, "step_id": step_id}
        if payload:
            body["payload"] = payload
        if comment:
            body["comment"] = comment

        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/input",
            json=body,
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    # ── Steps ─────────────────────────────────────────────────────────

    async def get_step_result(
        self,
        tenant_id: str,
        journey_id: str,
        step_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """GET /v1/journeys/{journey_id}/steps/{step_id} — get step result."""
        client = await self._get_client()
        resp = await client.get(
            f"/v1/journeys/{journey_id}/steps/{step_id}",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    # ── HITL Tool Response (workflow-level) ────────────────────────────

    async def send_hitl_tool_response(
        self,
        tenant_id: str,
        journey_id: str,
        hitl_payload: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        """
        POST /v1/journeys/{journey_id}/input — send tool-level HITL response.

        Wraps the payload with signal='resume' and injects tool_name into payload
        so the execution service routes it correctly.
        """
        body: dict[str, Any] = {
            "signal": "resume",
            "step_id": hitl_payload.get("step_id", ""),
            "payload": hitl_payload,
        }
        if hitl_payload.get("comment"):
            body["comment"] = hitl_payload["comment"]

        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/input",
            json=body,
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    # ── Planning State (called during conversational plan flow) ───────

    async def attach_plan(
        self,
        tenant_id: str,
        journey_id: str,
        plan_data: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/attach — attach plan + payload → PLAN_READY."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/attach",
            json=plan_data,
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def approve_plan(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/approve — PLAN_READY → APPROVED."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/approve",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def reject_plan(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/reject — PLAN_READY → THINKING."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/reject",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def reject_for_replan(
        self,
        tenant_id: str,
        journey_id: str,
        updates: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/replan — PLAN_READY → THINKING (with notes)."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/replan",
            json=updates,
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def update_thinking_state(
        self,
        tenant_id: str,
        journey_id: str,
        updates: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/thinking-state — update clarification metadata."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/thinking-state",
            json=updates,
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()

    async def complete_planning(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/complete — mark planning COMPLETE."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/complete",
            headers=self._headers(tenant_id, token),
        )
        resp.raise_for_status()
        return resp.json()


# ── Module-level singleton ────────────────────────────────────────────

_execution_service_client: ExecutionServiceClient | None = None


def get_execution_service_client() -> ExecutionServiceClient:
    """Return the singleton ExecutionServiceClient, creating if needed."""
    global _execution_service_client
    if _execution_service_client is None:
        _execution_service_client = ExecutionServiceClient()
    return _execution_service_client


async def close_execution_service_client() -> None:
    """Close the HTTP client during shutdown."""
    global _execution_service_client
    if _execution_service_client:
        await _execution_service_client.close()
        _execution_service_client = None
