"""
Execution Service HTTP Client
==============================

Async HTTP client for the Journey Builder to communicate with the
Execution Service exclusively via REST API.

Uses ``EXECUTION_SERVICE_URL`` env var (default: ``http://localhost:8001``).
"""

import json
import logging
import os
from collections.abc import AsyncIterator
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_DEFAULT_EXECUTION_SERVICE_URL = "http://localhost:8001"


class ExecutionServiceClient:
    """
    HTTP client for JB → Execution Service communication.

    All execution-related operations go through this client.
    The execution service can be co-located (same container, different port)
    or a remote service — controlled by ``EXECUTION_SERVICE_URL``.
    """

    def __init__(self, base_url: str | None = None, timeout: float = 1800.0) -> None:
        self._base_url = (
            base_url
            or os.getenv("EXECUTION_SERVICE_URL", _DEFAULT_EXECUTION_SERVICE_URL)
        ).rstrip("/")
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
        """POST /v1/journeys — create a new journey.

        Can be called with no phases/payload to reserve a journey ID upfront.
        The payload can be attached later via ``update_journey()``.
        """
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
        else:
            # Empty payload — reserve journey ID only
            body["phases"] = []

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
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """PATCH /v1/journeys/{journey_id} — update journey payload.

        ``metadata`` (optional) is persisted alongside ``phases`` inside
        the stored payload.  It is later surfaced as ``NormalizedPlan.
        metadata`` by the executor and forwarded into each step's
        ``StepContext.metadata`` so agent input-schema fields can be
        auto-populated (e.g. ITSM ``repo_url`` / ``branch`` /
        ``github_token`` parsed from PROJECT_CONTEXT).
        """
        client = await self._get_client()
        body: dict[str, Any] = {"phases": phases}
        if metadata:
            body["metadata"] = metadata
        resp = await client.patch(
            f"/v1/journeys/{journey_id}",
            json=body,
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
        presigned_urls: list[str] | None = None,
        conversation_summary: str | None = None,
        token: str | None = None,
        locale: str | None = None,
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
        if presigned_urls:
            body["presigned_urls"] = presigned_urls
        if conversation_summary:
            body["conversation_summary"] = conversation_summary

        headers = self._headers(tenant_id, token)
        if locale and locale != "en":
            headers["x-locale"] = locale

        client = await self._get_client()
        try:
            async with client.stream(
                "POST",
                f"/v1/journeys/{journey_id}/execute/stream",
                json=body or None,
                headers=headers,
                timeout=httpx.Timeout(1800.0, connect=10.0),
            ) as resp:
                resp.raise_for_status()
                try:
                    async for line in resp.aiter_lines():
                        if line:
                            if "HITL" in line or "step_lifecycle" in line:
                                logger.info(
                                    "[EXEC_CLIENT] SSE event: %s",
                                    line[:200],
                                )
                            yield line + "\n\n"
                except (httpx.RemoteProtocolError, httpx.ReadError) as stream_err:
                    logger.error(
                        "[EXEC_CLIENT] Stream interrupted for journey %s: %s",
                        journey_id,
                        stream_err,
                    )
                    yield 'data: {"type": "error", "error": "Stream interrupted due to a connection issue."}\n\n'
                    yield "data: [DONE]\n\n"
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 409:
                # Journey already executing — attach to the running stream
                logger.warning(
                    "[EXEC_CLIENT] 409 Conflict for journey %s — "
                    "attaching to running execution stream",
                    journey_id,
                )
                async for line in self.stream_journey_events(
                    tenant_id=tenant_id,
                    journey_id=journey_id,
                    token=token,
                ):
                    yield line
            else:
                raise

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
        try:
            async with client.stream(
                "GET",
                f"/v1/journeys/{journey_id}/stream",
                headers=self._headers(tenant_id, token),
                timeout=httpx.Timeout(1800.0, connect=10.0),
            ) as resp:
                resp.raise_for_status()
                try:
                    async for line in resp.aiter_lines():
                        if line:
                            yield line + "\n\n"
                except (httpx.RemoteProtocolError, httpx.ReadError) as stream_err:
                    logger.error(
                        "[EXEC_CLIENT] Stream interrupted for journey %s: %s",
                        journey_id,
                        stream_err,
                    )
                    yield 'data: {"type": "error", "error": "Stream interrupted due to a connection issue."}\n\n'
                    yield "data: [DONE]\n\n"
        except httpx.HTTPStatusError:
            raise
        except Exception as exc:
            logger.error(
                "[EXEC_CLIENT] stream_journey_events failed for %s: %s",
                journey_id,
                exc,
                exc_info=True,
            )
            yield 'data: {"type": "error", "error": "Stream connection failed."}\n\n'
            yield "data: [DONE]\n\n"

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

    # ── Workflow Ask Mode ─────────────────────────────────────────────

    async def get_journey_context(
        self,
        tenant_id: str,
        journey_id: str,
        token: str | None = None,
    ) -> dict[str, Any]:
        """GET /v1/journeys/{journey_id}/context — full workflow context for Q&A.

        Returns state + plan + payload + all step results in one call.
        Used by Workflow Ask Mode to build the LLM context block.
        """
        client = await self._get_client()
        resp = await client.get(
            f"/v1/journeys/{journey_id}/context",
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

    async def set_indicative_context(
        self,
        tenant_id: str,
        journey_id: str,
        context: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        """POST /v1/journeys/{id}/plan/indicative-context — persist indicative journey metadata."""
        client = await self._get_client()
        resp = await client.post(
            f"/v1/journeys/{journey_id}/plan/indicative-context",
            json=context,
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
