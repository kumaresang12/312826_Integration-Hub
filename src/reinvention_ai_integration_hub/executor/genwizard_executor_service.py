"""
GenWizard Proxy Executor Service
=================================
Dedicated execution engine for GENWIZARD_PROXY workflows (migration, greenfield,
evolve/enhance).  Mirrors the ``execute_and_stream`` interface of
``ExecutionOrchestrator`` so the call site in ``JourneyBuilderService`` can swap
between the two without any structural changes.

Pipeline agents
---------------
Each step in a GWP plan is matched to one of the four GWP pipeline agents:

    planner-gwp-001   →  POST  <base_url>/plan
    codegen-gwp-002   →  POST  <base_url>/generate
    builder-gwp-003   →  POST  <base_url>/build
    tester-gwp-004    →  POST  <base_url>/test

The ``base_url`` and endpoint ``path`` are read at runtime from the agent's
``runtime.http_config`` block that is embedded in the matching payload's
``agentMetadata`` field.  When the real agent services are ready, simply
populate the ``url`` / ``runtime.http_config.base_url`` fields on the four GWP
agents in the agent registry — no code changes required.

Until the real endpoints are live, ``_call_gwp_agent`` returns a structured
stub response so the rest of the SSE streaming pipeline (step events, journey
tracking, frontend rendering) can be exercised end-to-end.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any

import sys
from pathlib import Path

src_dir = Path(__file__).parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from models.tenant_config import TenantConfig

from .event_formatter import format_step_event_as_sse
from .models import (
    ExecutionStatus,
    NormalizedStep,
    StepEvent,
    StepEventType,
    StepResult,
)
from .normalizer import PlanNormalizer

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Agent-ID → human-friendly role label (used in log / stub messages)
# ---------------------------------------------------------------------------
_GWP_AGENT_ROLES: dict[str, str] = {
    "planner-gwp-001": "Planner",
    "codegen-gwp-002": "CodeGen",
    "builder-gwp-003": "Builder",
    "tester-gwp-004": "Tester",
}


class GenwizardExecutorService:
    """
    Executor for GENWIZARD_PROXY workflows.

    Drop-in replacement for ``ExecutionOrchestrator`` for GWP workflows.
    Exposes the same ``execute_and_stream`` async-generator interface so the
    call site in ``JourneyBuilderService`` requires no structural change.

    When real GWP agent endpoints are ready, update the ``url`` / runtime
    config on each of the four agents in the agent registry.  The HTTP call
    in ``_call_gwp_agent`` will pick them up automatically.
    """

    def __init__(self, tenant_config: TenantConfig, tenant_id: str) -> None:
        self.tenant_config = tenant_config
        self.tenant_id = tenant_id
        self.normalizer = PlanNormalizer()

    # ------------------------------------------------------------------
    # Public interface — matches ExecutionOrchestrator.execute_and_stream
    # ------------------------------------------------------------------

    async def execute_and_stream(
        self,
        matching_payload: dict[str, Any],
        execution_id: str | None = None,
        step_selection: dict[str, Any] | None = None,
        presigned_url: str | None = None,
    ) -> AsyncIterator[str]:
        """
        Execute a GWP plan and stream SSE events.

        Each step is dispatched to its matched GWP pipeline agent via HTTP POST.
        Events are emitted in the same format as ``ExecutionOrchestrator`` so
        the frontend and journey-tracking logic need no changes.

        Args:
            matching_payload:  Agent-matching result (``matches`` + ``unassigned``).
            execution_id:      Optional ID; auto-generated when omitted.
            step_selection:    Reserved — not used yet (parity with base orchestrator).
            presigned_url:     Reserved — not used yet (parity with base orchestrator).

        Yields:
            SSE-formatted strings (``data: {...}\\n\\n``).
        """
        execution_id = execution_id or f"gwp-exec-{uuid.uuid4().hex[:12]}"
        start_time = time.time()

        logger.info(
            "[GWP_EXECUTOR] Starting GWP execution %s for tenant %s",
            execution_id,
            self.tenant_id,
        )

        # ── 1. Normalise payload into ordered steps ──────────────────────────
        try:
            plan = self.normalizer.normalize(matching_payload)
        except Exception as exc:
            logger.exception("[GWP_EXECUTOR] Failed to normalise GWP plan: %s", exc)
            yield self._sse(
                StepEvent(
                    type=StepEventType.EXECUTION_FAILED,
                    message=f"GWP plan normalisation failed: {exc}",
                    timestamp=datetime.utcnow(),
                )
            )
            return

        total_steps = len(plan.steps)

        # ── 2. EXECUTION_START ───────────────────────────────────────────────
        yield self._sse(
            StepEvent(
                type=StepEventType.EXECUTION_START,
                message=f"GenWizard pipeline starting — {total_steps} step(s)",
                timestamp=datetime.utcnow(),
                total_steps=total_steps,
                workflow_id=execution_id,
            )
        )

        # ── 3. Execute steps sequentially ────────────────────────────────────
        step_results: list[StepResult] = []
        steps_completed = steps_failed = steps_skipped = 0

        for step in plan.steps:
            agent_id = step.matched_agent_id or "unknown"
            agent_role = _GWP_AGENT_ROLES.get(agent_id, agent_id)

            logger.info(
                "[GWP_EXECUTOR] Executing step %s — agent=%s (%s)",
                step.step_id,
                agent_id,
                agent_role,
            )

            # STEP_STARTED
            yield self._sse(
                StepEvent(
                    type=StepEventType.STEP_STARTED,
                    step=step,
                    message=f"[{agent_role}] Starting: {step.name}",
                    timestamp=datetime.utcnow(),
                )
            )

            step_start = time.time()
            try:
                output = await self._call_gwp_agent(
                    step=step,
                    execution_id=execution_id,
                )
                duration_ms = int((time.time() - step_start) * 1000)
                result = StepResult(
                    step_id=step.step_id,
                    status=ExecutionStatus.SUCCESS,
                    output=output,
                    duration_ms=duration_ms,
                    agent_used=agent_id,
                    started_at=datetime.utcnow(),
                    completed_at=datetime.utcnow(),
                )
                steps_completed += 1
                yield self._sse(
                    StepEvent(
                        type=StepEventType.STEP_COMPLETED,
                        step=step,
                        result=result,
                        message=f"[{agent_role}] Completed: {step.name}",
                        timestamp=datetime.utcnow(),
                    )
                )
            except Exception as exc:
                duration_ms = int((time.time() - step_start) * 1000)
                logger.exception(
                    "[GWP_EXECUTOR] Step %s failed (agent=%s): %s",
                    step.step_id,
                    agent_id,
                    exc,
                )
                result = StepResult(
                    step_id=step.step_id,
                    status=ExecutionStatus.FAILED,
                    error=str(exc),
                    duration_ms=duration_ms,
                    agent_used=agent_id,
                    started_at=datetime.utcnow(),
                    completed_at=datetime.utcnow(),
                )
                steps_failed += 1
                yield self._sse(
                    StepEvent(
                        type=StepEventType.STEP_FAILED,
                        step=step,
                        result=result,
                        message=f"[{agent_role}] Failed: {step.name} — {exc}",
                        timestamp=datetime.utcnow(),
                    )
                )

            step_results.append(result)

        # ── 4. EXECUTION_COMPLETE / EXECUTION_FAILED ─────────────────────────
        total_ms = int((time.time() - start_time) * 1000)
        final_status = (
            StepEventType.EXECUTION_COMPLETE
            if steps_failed == 0
            else StepEventType.EXECUTION_FAILED
        )
        yield self._sse(
            StepEvent(
                type=final_status,
                message=(
                    f"GWP execution {'completed' if steps_failed == 0 else 'finished with errors'} "
                    f"in {total_ms} ms — "
                    f"{steps_completed} completed, {steps_failed} failed, {steps_skipped} skipped"
                ),
                timestamp=datetime.utcnow(),
                execution_summary={
                    "steps_completed": steps_completed,
                    "steps_failed": steps_failed,
                    "steps_skipped": steps_skipped,
                    "total_steps": total_steps,
                    "total_duration_ms": total_ms,
                },
                workflow_id=execution_id,
            )
        )

        logger.info(
            "[GWP_EXECUTOR] Execution %s done — %d/%d steps succeeded in %d ms",
            execution_id,
            steps_completed,
            total_steps,
            total_ms,
        )

    # ------------------------------------------------------------------
    # Agent HTTP dispatch
    # ------------------------------------------------------------------

    async def _call_gwp_agent(
        self,
        step: NormalizedStep,
        execution_id: str,
    ) -> str:
        """
        Call the GWP pipeline agent assigned to *step* and return its output.

        Endpoint resolution (in priority order):
          1. ``step.agent_metadata["runtime"]["http_config"]["base_url"]``
             + ``step.agent_metadata["runtime"]["http_config"]["endpoints"]["execute"]["path"]``
          2. ``step.agent_metadata["url"]`` (top-level agent URL fallback)
          3. Stub — returns a placeholder when neither is configured.

        Request body follows the Planner's ``input_schema`` convention; adapt
        per-agent once the real services are running:

            {
                "prompt":        "<step description>",
                "task_type":     "<inferred from step name>",
                "execution_id":  "<execution_id>",
                "step_id":       "<step.step_id>"
            }

        TODO: Replace the stub branch with a real ``httpx`` POST once all four
        GWP agent endpoints are registered in the agent registry.
        """
        agent_id = step.matched_agent_id or "unknown"
        agent_meta = step.agent_metadata or {}
        runtime = agent_meta.get("runtime") or {}
        http_cfg = runtime.get("http_config") or {}

        base_url: str | None = http_cfg.get("base_url") or agent_meta.get("url")
        exec_path: str = (
            (http_cfg.get("endpoints") or {}).get("execute", {}).get("path") or "/execute"
        )

        prompt = step.description or step.name
        payload = {
            "prompt": prompt,
            "task_type": self._infer_task_type(step),
            "execution_id": execution_id,
            "step_id": step.step_id,
        }

        if not base_url:
            # ── STUB: real endpoint not yet configured ───────────────────────
            logger.info(
                "[GWP_EXECUTOR] No endpoint configured for agent %s (step %s) — "
                "returning stub response. Register the agent's runtime.http_config "
                "to enable real execution.",
                agent_id,
                step.step_id,
            )
            return self._stub_response(step, agent_id)

        # ── REAL HTTP CALL (activated once base_url is populated) ────────────
        endpoint = base_url.rstrip("/") + exec_path
        logger.info(
            "[GWP_EXECUTOR] Calling agent %s at %s for step %s",
            agent_id,
            endpoint,
            step.step_id,
        )

        try:
            import httpx  # lazy import — only needed when real endpoints are live

            timeout = http_cfg.get("timeout", 300)
            headers = {**http_cfg.get("headers", {}), "Content-Type": "application/json"}

            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(endpoint, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

            # Normalise response — accept either a plain string or a structured object
            if isinstance(data, str):
                return data
            if isinstance(data, dict):
                return data.get("summary") or data.get("output") or json.dumps(data)
            return str(data)

        except Exception as exc:
            logger.error(
                "[GWP_EXECUTOR] HTTP call to %s failed for step %s: %s",
                endpoint,
                step.step_id,
                exc,
            )
            raise

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _infer_task_type(step: NormalizedStep) -> str:
        """Infer GWP task_type from step name/description for the request body."""
        text = (step.name + " " + (step.description or "")).lower()
        if any(kw in text for kw in ("migrat", "port", "convert", "transpil")):
            return "migration"
        if any(kw in text for kw in ("greenfield", "scaffold", "new service", "build from")):
            return "greenfield"
        return "evolve"  # default — enhancements / feature additions

    @staticmethod
    def _stub_response(step: NormalizedStep, agent_id: str) -> str:
        """
        Placeholder output returned when the agent endpoint is not yet configured.
        Structured to match what the real agent would return so downstream
        parsing is exercised even before endpoints are live.
        """
        role = _GWP_AGENT_ROLES.get(agent_id, agent_id)
        return (
            f"[STUB — {role}] Step '{step.name}' acknowledged. "
            f"Real execution will begin once the {role} agent endpoint is registered "
            f"in the agent registry (agent_id={agent_id})."
        )

    def _sse(self, event: StepEvent) -> str:
        """Format a StepEvent as an SSE data line."""
        return format_step_event_as_sse(event, self.tenant_id)
