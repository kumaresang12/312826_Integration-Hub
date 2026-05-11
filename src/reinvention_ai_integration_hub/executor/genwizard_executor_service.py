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
    codegen-gwp-002   →  POST  <base_url>/code/mock
    builder-gwp-003   →  POST  <base_url>/build/mock
    tester-gwp-004    →  POST  <base_url>/test/mock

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
        source_code: dict[str, str] | None = None,
        task_type: str | None = None,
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
            source_code:       Optional map of relative file paths → file contents
                               sent by the frontend.  Forwarded to the planner
                               agent as the ``files`` field.
            task_type:         GWP sub-type ("migration", "greenfield", "enhancement").
                               Forwarded to the planner agent so it can skip
                               source-code scanning for greenfield builds.

        Yields:
            SSE-formatted strings (``data: {...}\\n\\n``).
        """
        self._request_source_code = source_code  # stash for _call_gwp_agent
        self._task_type = task_type  # stash for _call_gwp_agent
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
                async for _sub in self._call_gwp_agent(
                    step=step,
                    execution_id=execution_id,
                ):
                    yield _sub
                output = getattr(self, "_current_agent_result", "")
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

                # After tester finishes, push test results to the frontend.
                if agent_id == "tester-gwp-004":
                    tester_artifacts = getattr(self, "_tester_artifacts", None)
                    if tester_artifacts:
                        logger.info(
                            "[GWP_EXECUTOR][Tester] Emitting gwp_tester_output — "
                            "status=%s passed=%s summary=%s logFile=%s",
                            tester_artifacts.get("status"),
                            tester_artifacts.get("passed"),
                            tester_artifacts.get("summary"),
                            tester_artifacts.get("logFile", {}).get("path"),
                        )
                        import json as _json
                        yield (
                            f"data: {_json.dumps({'event': 'gwp_tester_output', 'data': tester_artifacts})}\n\n"
                        )

                # After builder finishes, push deployment info to the frontend.
                if agent_id == "builder-gwp-003":
                    builder_artifacts = getattr(self, "_builder_artifacts", None)
                    if builder_artifacts:
                        logger.info(
                            "[GWP_EXECUTOR][Builder] Emitting gwp_builder_output — deployedUrl=%s "
                            "buildCommand=%s runCommand=%s status=%s logs=%s logFile=%s",
                            builder_artifacts.get("deployedUrl"),
                            builder_artifacts.get("buildCommand"),
                            builder_artifacts.get("runCommand"),
                            builder_artifacts.get("status"),
                            (builder_artifacts.get("logs") or "")[:80],
                            builder_artifacts.get("logFile", {}).get("path"),
                        )
                        import json as _json
                        yield (
                            f"data: {_json.dumps({'event': 'gwp_builder_output', 'data': builder_artifacts})}\n\n"
                        )

                # After codegen finishes, push generated files to the frontend
                # so the VSCode extension can save them to the workspace.
                if agent_id == "codegen-gwp-002":
                    codegen_artifacts = getattr(self, "_codegen_artifacts", None)
                    if codegen_artifacts:
                        logger.info(
                            "[GWP_EXECUTOR][CodeGen] Emitting gwp_codegen_output — files=%s",
                            list(codegen_artifacts["files"].keys()),
                        )
                        import json as _json
                        yield (
                            f"data: {_json.dumps({'event': 'gwp_codegen_output', 'data': codegen_artifacts})}\n\n"
                        )

                # After the planner finishes, push its artifacts to the frontend
                # so the UI can save the migration-plan.md and spec files.
                if agent_id == "planner-gwp-001":
                    artifacts = getattr(self, "_planner_artifacts", None)
                    if artifacts:
                        spec_file_names = list(artifacts["specFiles"].keys())
                        logger.info(
                            "[GWP_EXECUTOR][Planner] Emitting gwp_planner_output — "
                            "markdown=%d chars, specFiles=%s",
                            len(artifacts["markdown"]),
                            spec_file_names,
                        )
                        import json as _json
                        yield (
                            f"data: {_json.dumps({'event': 'gwp_planner_output', 'data': artifacts})}\n\n"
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

        Request body varies by agent role:

        **planner-gwp-001** (POST /plan):
            { "prompt": "<step description>", "files": <optional dict> }
            Headers: Content-Type: application/json, X-API-Key: <key>
            Response: SSE stream — collects all events; returns final 'result'
                      event data as a JSON string, or accumulated 'plan' content.

        **codegen-gwp-002, builder-gwp-003, tester-gwp-004**:
            Same shape; endpoints and fields differ per agent — extend here once
            those backends are live.

        TODO: Plumb step output (e.g. MigrationPlan from planner) as input to the
        next step once the full pipeline is wired.
        """
        agent_id = step.matched_agent_id or "unknown"
        agent_meta = step.agent_metadata or {}
        runtime = agent_meta.get("runtime") or {}
        http_cfg = runtime.get("http_config") or {}

        base_url: str | None = http_cfg.get("base_url") or agent_meta.get("url")
        exec_path: str = (
            (http_cfg.get("endpoints") or {}).get("execute", {}).get("path") or "/execute"
        )

        # Build headers — merge config headers, always set Content-Type
        headers: dict = {
            "Content-Type": "application/json",
            **{k: v for k, v in (http_cfg.get("headers") or {}).items()
               if k.lower() != "content-type"},
        }

        # Build request body per agent contract
        prompt = step.description or step.name
        payload: dict = {"prompt": prompt}

        # planner-gwp-001: include files map — priority order:
        #   1. source_code from the incoming chat request (sent by frontend)
        #   2. source_files carried in agent/step metadata
        if agent_id == "planner-gwp-001":
            source_files = (
                getattr(self, "_request_source_code", None)
                or agent_meta.get("source_files")
                or (step.metadata.get("source_files") if hasattr(step, "metadata") else None)
            )
            if source_files:
                payload["files"] = source_files
                logger.info(
                    "[GWP_EXECUTOR][Planner] Attaching %d source file(s) to /plan request: %s",
                    len(source_files),
                    list(source_files.keys()),
                )

        if not base_url:
            # ── STUB: real endpoint not yet configured ───────────────────────
            logger.info(
                "[GWP_EXECUTOR] No endpoint configured for agent %s (step %s) — "
                "returning stub response. Register the agent's runtime.http_config "
                "to enable real execution.",
                agent_id,
                step.step_id,
            )
            self._current_agent_result = self._stub_response(step, agent_id)
            return

        # ── REAL HTTP CALL ───────────────────────────────────────────────────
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

            # The planner backend streams SSE — collect all events and forward
            # thinking/status sub-messages, then store the final result.
            if agent_id == "planner-gwp-001":
                async for _sub in self._call_planner_sse(endpoint, payload, headers, timeout, step):
                    yield _sub
                return

            # codegen-gwp-002 uses a mock SSE endpoint — call with hardcoded plan payload
            if agent_id == "codegen-gwp-002":
                async for _sub in self._call_codegen_mock(endpoint, headers, timeout, step):
                    yield _sub
                return

            # builder-gwp-003 uses a mock SSE endpoint — call with hardcoded build payload
            if agent_id == "builder-gwp-003":
                async for _sub in self._call_builder_mock(endpoint, headers, timeout, step):
                    yield _sub
                return

            # tester-gwp-004 uses a mock SSE endpoint — call with hardcoded test payload
            if agent_id == "tester-gwp-004":
                async for _sub in self._call_tester_mock(endpoint, headers, timeout, step):
                    yield _sub
                return

            # Generic JSON POST for other GWP agents
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(endpoint, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

            if isinstance(data, str):
                self._current_agent_result = data
            elif isinstance(data, dict):
                self._current_agent_result = data.get("summary") or data.get("output") or json.dumps(data)
            else:
                self._current_agent_result = str(data)

        except Exception as exc:
            # If the agent endpoint is simply not reachable (service not yet running),
            # fall back to a stub response so the pipeline can continue.
            try:
                import httpx as _httpx
                _is_connect_err = isinstance(exc, _httpx.ConnectError)
            except ImportError:
                _is_connect_err = False

            if _is_connect_err:
                logger.warning(
                    "[GWP_EXECUTOR] Agent %s at %s is unreachable for step %s — "
                    "falling back to stub response. Start the agent service to enable real execution.",
                    agent_id,
                    endpoint,
                    step.step_id,
                )
                self._current_agent_result = self._stub_response(step, agent_id)
                return

            logger.error(
                "[GWP_EXECUTOR] HTTP call to %s failed for step %s: %s",
                endpoint,
                step.step_id,
                exc,
            )
            raise

    async def _call_planner_sse(
        self,
        endpoint: str,
        payload: dict,
        headers: dict,
        timeout: int,
        step: NormalizedStep,
    ) -> str:
        """
        POST to the planner's SSE endpoint (POST /plan) and collect the stream.

        The planner backend emits newline-delimited ``data: {...}`` SSE events:
        - ``thinking`` / ``status`` / ``plan``  — progress / intermediate content
        - ``result``  — final structured payload: { type, data: MigrationPlan }
        - ``stream_end`` — terminal event; loop exits

        Returns the MigrationPlan JSON string from the ``result`` event, or falls
        back to concatenated ``plan`` content if no result event was received.
        """
        import httpx

        plan_content_parts: list[str] = []
        result_data: dict | None = None

        logger.info("[GWP_EXECUTOR][Planner] Opening SSE stream at %s", endpoint)
        logger.debug(
            "[GWP_EXECUTOR][Planner] POST request — url=%s headers=%s payload=%s",
            endpoint,
            json.dumps({k: ("***" if k.lower() in ("x-api-key", "authorization") else v) for k, v in headers.items()}),
            json.dumps(payload),
        )

        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", endpoint, json=payload, headers=headers) as response:
                response.raise_for_status()
                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    try:
                        event = json.loads(line[len("data:"):].strip())
                    except Exception:
                        continue

                    event_type = event.get("type", "")
                    content = event.get("content") or ""

                    if event_type in ("thinking", "status"):
                        logger.debug("[GWP_EXECUTOR][Planner] %s: %s", event_type, content[:120])
                        yield line + "\n\n"

                    elif event_type == "plan":
                        logger.info("[GWP_EXECUTOR][Planner] plan event received (%d chars)", len(content))
                        plan_content_parts.append(content)

                    elif event_type == "result":
                        result_data = event.get("data") or event
                        logger.info("[GWP_EXECUTOR][Planner] result event received")

                        # Extract artifacts to send to the frontend after step completion
                        _d = result_data if isinstance(result_data, dict) else {}
                        _plan = _d.get("plan") or {}
                        self._planner_artifacts: dict = {
                            "markdown":   _d.get("markdown") or "",
                            "specFiles":  _d.get("specFiles") or {},
                            "plan": {
                                "sourceLanguage": _plan.get("sourceLanguage"),
                                "targetLanguage": _plan.get("targetLanguage"),
                                "framework":      _plan.get("framework"),
                                "deployMode":     _plan.get("deployMode"),
                                "buildCommand":   _plan.get("buildCommand"),
                                "runCommand":     _plan.get("runCommand"),
                                "files":          _plan.get("files") or [],
                                "steps":          _plan.get("steps") or [],
                            },
                        }
                        logger.info(
                            "[GWP_EXECUTOR][Planner] artifacts extracted — "
                            "markdown=%d chars, specFiles=%d, plan.files=%d",
                            len(self._planner_artifacts["markdown"]),
                            len(self._planner_artifacts["specFiles"]),
                            len(self._planner_artifacts["plan"]["files"]),
                        )

                    elif event_type == "error":
                        raise RuntimeError(f"Planner agent error: {content}")

                    elif event_type == "stream_end":
                        logger.info("[GWP_EXECUTOR][Planner] stream_end received — done")
                        break

        if result_data:
            self._current_agent_result = json.dumps(result_data)
        elif plan_content_parts:
            self._current_agent_result = "\n".join(plan_content_parts)
        else:
            self._current_agent_result = self._stub_response(step, step.matched_agent_id or "planner-gwp-001")

    async def _call_codegen_mock(
        self,
        endpoint: str,
        headers: dict,
        timeout: int,
        step: NormalizedStep,
    ) -> str:
        """
        POST to the codegen mock SSE endpoint (POST /code/mock) with a hardcoded
        COBOL-to-Python migration plan and collect the streamed response.
        """
        import httpx

        # Hardcoded mock payload — mirrors the curl command for the mock endpoint
        mock_payload: dict = {
            "plan": {
                "sourceLanguage": "cobol",
                "targetLanguage": "python",
                "deployMode": "none",
                "steps": [],
                "files": [
                    {
                        "sourcePath": "hello.cbl",
                        "targetPath": "hello.py",
                        "action": "convert",
                    }
                ],
            }
        }

        logger.info(
            "[GWP_EXECUTOR][CodeGen] Opening mock SSE stream at %s", endpoint
        )
        logger.debug(
            "[GWP_EXECUTOR][CodeGen] POST request — url=%s payload=%s",
            endpoint,
            json.dumps(mock_payload),
        )

        content_parts: list[str] = []
        result_data: dict | None = None

        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST", endpoint, json=mock_payload, headers=headers
            ) as response:
                response.raise_for_status()
                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    # Handle plain text lines (non-SSE mock responses)
                    if not line.startswith("data:"):
                        content_parts.append(line)
                        continue
                    try:
                        event = json.loads(line[len("data:"):].strip())
                    except Exception:
                        content_parts.append(line[len("data:"):].strip())
                        continue

                    event_type = event.get("type", "")
                    content = event.get("content") or ""

                    if event_type in ("thinking", "status"):
                        logger.debug(
                            "[GWP_EXECUTOR][CodeGen] %s: %s", event_type, content[:120]
                        )
                        yield line + "\n\n"
                    elif event_type in ("result", "output"):
                        result_data = event.get("data") or event
                        logger.info("[GWP_EXECUTOR][CodeGen] result event received")
                        # Stash generated files for emission to the frontend
                        codegen_files = event.get("files") or (result_data.get("files") if isinstance(result_data, dict) else None)
                        if codegen_files:
                            self._codegen_artifacts: dict = {"files": codegen_files}
                            logger.info(
                                "[GWP_EXECUTOR][CodeGen] %d generated file(s) captured: %s",
                                len(codegen_files),
                                list(codegen_files.keys()),
                            )
                    elif event_type == "error":
                        raise RuntimeError(f"CodeGen mock agent error: {content}")
                    elif event_type == "stream_end":
                        logger.info("[GWP_EXECUTOR][CodeGen] stream_end received — done")
                        break
                    else:
                        if content:
                            content_parts.append(content)

        if result_data:
            self._current_agent_result = json.dumps(result_data)
        elif content_parts:
            self._current_agent_result = "\n".join(content_parts)
        else:
            self._current_agent_result = self._stub_response(step, step.matched_agent_id or "codegen-gwp-002")

    async def _call_builder_mock(
        self,
        endpoint: str,
        headers: dict,
        timeout: int,
        step: NormalizedStep,
    ) -> str:
        """
        POST to the builder mock SSE endpoint (POST /build/mock) with a hardcoded
        Python build/run plan and collect the streamed response.
        """
        import httpx

        # Hardcoded mock payload — mirrors the curl command for the mock endpoint
        mock_payload: dict = {
            "plan": {
                "sourceLanguage": "python",
                "targetLanguage": "python",
                "deployMode": "run-locally",
                "buildCommand": "pip install -r requirements.txt",
                "runCommand": "python main.py",
                "files": [],
                "steps": [],
            },
            "delayMs": 500,
        }

        logger.info(
            "[GWP_EXECUTOR][Builder] Opening mock SSE stream at %s", endpoint
        )
        logger.debug(
            "[GWP_EXECUTOR][Builder] POST request — url=%s payload=%s",
            endpoint,
            json.dumps(mock_payload),
        )

        content_parts: list[str] = []
        result_data: dict | None = None

        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST", endpoint, json=mock_payload, headers=headers
            ) as response:
                response.raise_for_status()
                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        content_parts.append(line)
                        continue
                    try:
                        event = json.loads(line[len("data:"):].strip())
                    except Exception:
                        content_parts.append(line[len("data:"):].strip())
                        continue

                    event_type = event.get("type", "")
                    content = event.get("content") or ""

                    if event_type in ("status", "build_output"):
                        logger.debug(
                            "[GWP_EXECUTOR][Builder] %s: %s", event_type, content[:120]
                        )
                        yield line + "\n\n"
                    elif event_type == "result":
                        result_data = event
                        logger.info("[GWP_EXECUTOR][Builder] result event received")
                        # Stash key deployment info for emission to the frontend
                        self._builder_artifacts: dict = {
                            "deployedUrl":   event.get("deployedUrl"),
                            "buildCommand":  event.get("buildCommand"),
                            "runCommand":    event.get("runCommand"),
                            "status":        event.get("status"),
                            "logs":          event.get("logs"),
                            "logFile":       event.get("logFile"),
                        }
                        logger.info(
                            "[GWP_EXECUTOR][Builder] artifacts captured — deployedUrl=%s status=%s",
                            self._builder_artifacts["deployedUrl"],
                            self._builder_artifacts["status"],
                        )
                    elif event_type == "error":
                        raise RuntimeError(f"Builder mock agent error: {content}")
                    elif event_type == "stream_end":
                        logger.info("[GWP_EXECUTOR][Builder] stream_end received — done")
                        break
                    else:
                        if content:
                            content_parts.append(content)

        if result_data:
            self._current_agent_result = json.dumps(result_data)
        elif content_parts:
            self._current_agent_result = "\n".join(content_parts)
        else:
            self._current_agent_result = self._stub_response(step, step.matched_agent_id or "builder-gwp-003")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    async def _call_tester_mock(
        self,
        endpoint: str,
        headers: dict,
        timeout: int,
        step: NormalizedStep,
    ) -> str:
        """
        POST to the tester mock SSE endpoint (POST /test/mock) with a hardcoded
        Python test plan and collect the streamed response.
        """
        import httpx
        # Hardcoded mock payload — mirrors the curl command for the mock endpoint
        mock_payload: dict = {
            "plan": {
                "sourceLanguage": "python",
                "targetLanguage": "python",
                "deployMode": "run-locally",
                "buildCommand": "pip install -r requirements.txt",
                "runCommand": "python main.py",
                "files": [],
                "steps": [],
            },
            "delayMs": 500,
        }

        logger.info(
            "[GWP_EXECUTOR][Tester] Opening mock SSE stream at %s", endpoint
        )
        logger.debug(
            "[GWP_EXECUTOR][Tester] POST request — url=%s payload=%s",
            endpoint,
            json.dumps(mock_payload),
        )

        content_parts: list[str] = []
        result_data: dict | None = None

        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST", endpoint, json=mock_payload, headers=headers
            ) as response:
                response.raise_for_status()
                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        content_parts.append(line)
                        continue
                    try:
                        event = json.loads(line[len("data:"):].strip())
                    except Exception:
                        content_parts.append(line[len("data:"):].strip())
                        continue

                    event_type = event.get("type", "")
                    content = event.get("content") or ""

                    if event_type in ("status", "test_result"):
                        logger.debug(
                            "[GWP_EXECUTOR][Tester] %s: %s", event_type, content[:120]
                        )
                        yield line + "\n\n"
                    elif event_type == "result":
                        result_data = event
                        logger.info("[GWP_EXECUTOR][Tester] result event received")
                        self._tester_artifacts: dict = {
                            "status":   event.get("status"),
                            "passed":   event.get("passed"),
                            "summary":  event.get("summary"),
                            "tests":    event.get("tests"),
                            "logFile":  event.get("logFile"),
                        }
                        logger.info(
                            "[GWP_EXECUTOR][Tester] artifacts captured — status=%s passed=%s",
                            self._tester_artifacts["status"],
                            self._tester_artifacts["passed"],
                        )
                    elif event_type == "error":
                        raise RuntimeError(f"Tester mock agent error: {content}")
                    elif event_type == "stream_end":
                        logger.info("[GWP_EXECUTOR][Tester] stream_end received — done")
                        break
                    else:
                        if content:
                            content_parts.append(content)

        if result_data:
            self._current_agent_result = json.dumps(result_data)
        elif content_parts:
            self._current_agent_result = "\n".join(content_parts)
        else:
            self._current_agent_result = self._stub_response(step, step.matched_agent_id or "tester-gwp-004")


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
