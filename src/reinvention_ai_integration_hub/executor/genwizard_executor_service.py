"""
GenWizard Proxy Executor Service
=================================
Dedicated execution engine for GENWIZARD_PROXY workflows (migration, greenfield,
evolve/enhance).  Mirrors the ``execute_and_stream`` interface of
``ExecutionOrchestrator`` so the call site in ``JourneyBuilderService`` can swap
between the two without any structural changes.

Pipeline agents
---------------
    codegen-unified-001  →  POST  <base_url>/codegen   (SSE — planning + codegen)
    builder-gwp-003      →  POST  <base_url>/build/mock
    tester-gwp-004       →  POST  <base_url>/test/mock

The ``base_url`` and endpoint ``path`` are read at runtime from the agent's
``runtime.http_config`` block embedded in the matching payload's
``agentMetadata`` field.

codegen-unified-001 session lifecycle
--------------------------------------
1. IH calls  POST /codegen  → agent opens a long-lived SSE session.
2. Agent emits ``codegen_init`` / ``session`` → IH stores sessionId + asyncio.Queue
   in the module-level ``_codegen_sessions`` registry keyed by conversation_id.
3. Agent emits ``tool_request`` (e.g. get_file_tree, read_file) →
     IH yields ``gwp_tool_request`` SSE downstream (stream stays open).
     IH awaits the Queue.
     Extension performs the action and sends a new POST /v1/chat/completions
     with ``gwp_tool_result`` in the body.
     JourneyBuilderService detects the active session, puts result into Queue.
     IH resumes, POSTs result to  POST /sessions/{sessionId}/tool-response.
4. Agent emits ``plan`` + ``awaitApproval`` →
     IH yields ``gwp_plan`` + ``gwp_await_approval`` SSE downstream.
     Same Queue mechanism for user approval via ``gwp_tool_result``.
     IH POSTs to  POST /codegen/{sessionId}/approve  on resume.
5. Agent emits ``file_generated`` → IH yields ``gwp_file_generated`` per file.
6. Agent emits ``codegen_code_complete`` → IH yields ``gwp_codegen_complete``,
   stashes artifact_id / codegen_id / base_url on self, then BREAKS out of the
   SSE reader so the sequential loop can proceed to builder and tester.
7. After all steps finish, IH POSTs to POST /codegen/{id}/fix-signal:
     {"type": "fix", "phase": "build"|"test", "errors": [...]}  — re-run codegen
     {"type": "proceed"}  — all phases passed; codegen closes its SSE stream.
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
    "codegen-gwp-unified-001": "CodegenUnified",
    "builder-gwp-003": "Builder",
    "tester-gwp-004": "Tester",
    # Retired — kept for backwards-compat log messages if old payloads arrive
    "planner-gwp-001": "Planner (retired)",
    "codegen-gwp-002": "CodeGen (retired)",
}

# ---------------------------------------------------------------------------
# Module-level codegen session registry
# Primary index: conversation_id → session dict
# Secondary index: codegen_id → conversation_id  (for direct approve endpoint)
# Entries live until stream_end or error.
# ---------------------------------------------------------------------------
_codegen_sessions: dict[str, dict[str, Any]] = {}
_codegen_id_to_conv: dict[str, str] = {}  # codegen_id → conversation_id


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
        conversation_id: str | None = None,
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
        self._conversation_id = conversation_id  # stash for _call_codegen_endpoint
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
                # codegen-gwp-unified-001 is a streaming async generator — yield its
                # SSE events inline so gwp_plan / gwp_await_approval reach the
                # extension *before* the coroutine suspends for approval.
                agent_id_for_step = step.matched_agent_id or "unknown"
                if agent_id_for_step == "codegen-gwp-unified-001":
                    output = ""
                    async for sse_chunk in self._call_codegen_stream(
                        step=step,
                        execution_id=execution_id,
                    ):
                        if isinstance(sse_chunk, str) and sse_chunk.startswith("data:"):
                            yield sse_chunk
                        else:
                            output = sse_chunk  # final return value sentinel
                else:
                    self._pending_sse_events: list[str] = []
                    output = await self._call_gwp_agent(
                        step=step,
                        execution_id=execution_id,
                    )
                    for pending_event in getattr(self, "_pending_sse_events", []):
                        yield pending_event
                    self._pending_sse_events = []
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

        # ── 3b. POST fix/proceed to codegen if it ran ────────────────────────
        # codegen parks after codegen_code_complete waiting for this signal.
        # Send it now that builder and tester have both completed.
        if getattr(self, "_codegen_id", None):
            await self._finalize_codegen_session()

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

        codegen-unified-001  →  _call_codegen_endpoint  (bidirectional SSE session)
        builder-gwp-003      →  _call_builder_mock
        tester-gwp-004       →  _call_tester_mock
        """
        agent_id = step.matched_agent_id or "unknown"
        agent_meta = step.agent_metadata or {}
        runtime = agent_meta.get("runtime") or {}
        http_cfg = runtime.get("http_config") or {}

        base_url: str | None = http_cfg.get("base_url") or agent_meta.get("url")

        # Build headers — merge config headers, always set Content-Type
        headers: dict = {
            "Content-Type": "application/json",
            **{k: v for k, v in (http_cfg.get("headers") or {}).items()
               if k.lower() != "content-type"},
        }

        if not base_url:
            logger.info(
                "[GWP_EXECUTOR] No endpoint configured for agent %s (step %s) — "
                "returning stub response.",
                agent_id,
                step.step_id,
            )
            return self._stub_response(step, agent_id)

        logger.info(
            "[GWP_EXECUTOR] Calling agent %s for step %s",
            agent_id,
            step.step_id,
        )

        try:
            import httpx  # lazy import — only needed when real endpoints are live

            timeout = http_cfg.get("timeout", 300)

            # ── codegen-gwp-unified-001: bidirectional SSE session ───────────────
            if agent_id == "codegen-gwp-unified-001":
                exec_path = (
                    (http_cfg.get("endpoints") or {}).get("execute", {}).get("path")
                    or "/codegen"
                )
                endpoint = base_url.rstrip("/") + exec_path
                logger.info(
                    "[GWP_EXECUTOR][CodegenUnified] Opening SSE session at %s", endpoint
                )
                # Drain the generator and return the final output string.
                # (The streaming path in execute_and_stream yields chunks inline.)
                output = ""
                async for chunk in self._call_codegen_stream(
                    step=step,
                    execution_id=execution_id,
                    endpoint=endpoint,
                    base_url=base_url,
                    http_cfg=http_cfg,
                    headers=headers,
                    timeout=timeout,
                ):
                    if not chunk.startswith("data:"):
                        output = chunk
                return output

            exec_path: str = (
                (http_cfg.get("endpoints") or {}).get("execute", {}).get("path") or "/execute"
            )
            endpoint = base_url.rstrip("/") + exec_path

            # builder-gwp-003 uses a mock SSE endpoint
            if agent_id == "builder-gwp-003":
                return await self._call_builder_mock(endpoint, headers, timeout, step)

            # tester-gwp-004 uses a mock SSE endpoint
            if agent_id == "tester-gwp-004":
                return await self._call_tester_mock(endpoint, headers, timeout, step)

            # Retired agents — should not be matched anymore but guard defensively
            if agent_id in ("planner-gwp-001", "codegen-gwp-002"):
                logger.warning(
                    "[GWP_EXECUTOR] Retired agent %s matched for step %s — "
                    "returning stub. Update agent registry to use codegen-unified-001.",
                    agent_id,
                    step.step_id,
                )
                return self._stub_response(step, agent_id)

            # Generic JSON POST for other GWP agents
            async with httpx.AsyncClient(timeout=timeout) as client:
                prompt = step.description or step.name
                response = await client.post(
                    endpoint, json={"prompt": prompt}, headers=headers
                )
                response.raise_for_status()
                data = response.json()

            if isinstance(data, str):
                return data
            if isinstance(data, dict):
                return data.get("summary") or data.get("output") or json.dumps(data)
            return str(data)

        except Exception as exc:
            try:
                import httpx as _httpx
                _is_connect_err = isinstance(exc, _httpx.ConnectError)
            except ImportError:
                _is_connect_err = False

            if _is_connect_err:
                logger.warning(
                    "[GWP_EXECUTOR] Agent %s is unreachable for step %s — "
                    "falling back to stub response.",
                    agent_id,
                    step.step_id,
                )
                return self._stub_response(step, agent_id)

            logger.error(
                "[GWP_EXECUTOR] HTTP call failed for step %s (agent=%s): %s",
                step.step_id,
                agent_id,
                exc,
            )
            raise

    async def _call_codegen_stream(
        self,
        step: NormalizedStep,
        execution_id: str,
        endpoint: str | None = None,
        base_url: str | None = None,
        http_cfg: dict | None = None,
        headers: dict | None = None,
        timeout: int = 600,
    ) -> AsyncIterator[str]:
        """
        Async generator for the unified /codegen SSE endpoint.

        Yields SSE strings (``data: {...}\\n\\n``) immediately as they are
        produced — including gwp_plan and gwp_await_approval — so
        execute_and_stream can relay them to the extension before suspending
        on the approval queue.

        Yields a final non-SSE string as the return value sentinel
        (the JSON result from the agent).

        The agent emits a sequence of SSE events that IH relays downstream via
        the still-open /v1/chat/completions/stream response:

        codegen_init / session  → store sessionId in _codegen_sessions
        tool_request            → yield gwp_tool_request SSE, await Queue for
                                  extension response, POST tool-response to agent
        plan + awaitApproval    → yield gwp_plan + gwp_await_approval SSE,
                                  await Queue for user approval, POST approve to agent
        file_generated          → yield gwp_file_generated SSE per file
        result / stream_end     → yield gwp_codegen_output, clean up session

        The Queue is populated by JourneyBuilderService when the extension sends
        a new POST /v1/chat/completions with gwp_tool_result in the body.
        """
        import httpx

        # Resolve connection params from step metadata if not passed directly
        if base_url is None or http_cfg is None or headers is None:
            agent_meta = step.agent_metadata or {}
            runtime = agent_meta.get("runtime") or {}
            _http_cfg = runtime.get("http_config") or {}
            _base_url = _http_cfg.get("base_url") or agent_meta.get("url") or "http://localhost:6001"
            _headers: dict = {
                "Content-Type": "application/json",
                **{k: v for k, v in (_http_cfg.get("headers") or {}).items()
                   if k.lower() != "content-type"},
            }
            _timeout = _http_cfg.get("timeout", 600)
            _exec_path = (
                (_http_cfg.get("endpoints") or {}).get("execute", {}).get("path") or "/codegen"
            )
            _endpoint = _base_url.rstrip("/") + _exec_path
            base_url = base_url or _base_url
            http_cfg = http_cfg or _http_cfg
            headers = headers or _headers
            timeout = _timeout
            endpoint = endpoint or _endpoint

        conversation_id = getattr(self, "_conversation_id", None)
        codegen_id: str | None = None          # from codegen_init event
        agent_session_id: str | None = None    # from session event
        session_token: str | None = None       # from session event (X-Session-Token)
        tool_response_url_path: str | None = None  # from session event
        result_data: dict | None = None
        all_generated_files: dict[str, str] = {}

        # /codegen accepts: prompt, task_type, concurrency, allowRunCommand
        # It does NOT use a `files` field — file access happens via RemoteSession tool RPCs
        prompt = step.description or step.name
        source_files: dict[str, str] = getattr(self, "_request_source_code", None) or {}
        task_type = getattr(self, "_task_type", None)
        payload: dict = {"prompt": prompt, "concurrency": 2}
        if task_type:
            payload["task_type"] = task_type

        logger.info(
            "[GWP_EXECUTOR][CodegenUnified] Attaching %d source file(s): %s",
            len(source_files), list(source_files.keys()),
        )

        # ── Helper: serve tool requests from source_files ──────────────────────
        def serve_tool_locally(name: str, args: dict) -> tuple[bool, str]:
            """Answer RemoteSession tool RPCs from the in-memory source_files map."""
            if name == "get_file_tree":
                tree = "\n".join(sorted(source_files.keys())) if source_files else "(empty)"
                return True, tree
            elif name == "read_file":
                fpath = args.get("path", "")
                content = source_files.get(fpath)
                if content is None:
                    return False, f"File not found in source: {fpath}"
                return True, content
            elif name == "analyze_file":
                fpath = args.get("path", "")
                content = source_files.get(fpath)
                if content is None:
                    return False, f"File not found: {fpath}"
                return True, content  # agent has its own parser server-side
            elif name == "list_directory":
                dir_req = args.get("path", ".").rstrip("/")
                prefix = "" if dir_req == "." else dir_req + "/"
                seen: set = set()
                lines = []
                for fp in source_files:
                    if prefix and not fp.startswith(prefix):
                        continue
                    rest = fp[len(prefix):]
                    if not rest:
                        continue
                    slash = rest.find("/")
                    part = rest if slash == -1 else rest[:slash]
                    if part and part not in seen:
                        seen.add(part)
                        lines.append(f"[file] {part}" if slash == -1 else f"[dir]  {part}")
                return True, "\n".join(lines) if lines else "(empty directory)"
            elif name == "search_files":
                pattern = args.get("pattern", "").lower()
                matches = [p for p in source_files if pattern in p.lower()]
                return True, "\n".join(matches) if matches else "No matching files found."
            else:
                return False, f"Tool '{name}' not supported by IH remote session"

        # Register a Queue for approval responses from the extension
        approval_queue: asyncio.Queue = asyncio.Queue()
        if conversation_id:
            _codegen_sessions[conversation_id] = {
                "agent_session_id": None,
                "base_url": base_url,
                "headers": headers,
                "queue": approval_queue,
                "pending": None,
            }
            logger.info(
                "[GWP_EXECUTOR][CodegenUnified] Session registered for conversation_id=%s",
                conversation_id,
            )

        logger.info("[GWP_EXECUTOR][CodegenUnified] Opening SSE stream at %s", endpoint)
        logger.debug("[GWP_EXECUTOR][CodegenUnified] POST payload: %s", payload)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream(
                    "POST", endpoint, json=payload, headers=headers
                ) as response:
                    response.raise_for_status()

                    # Track the SSE `event:` line type separately from data JSON
                    current_sse_type: str = ""

                    async for raw_line in response.aiter_lines():
                        line = raw_line.strip()

                        if not line:
                            # Blank line = end of SSE event block
                            current_sse_type = ""
                            continue

                        if line.startswith("event:"):
                            current_sse_type = line[len("event:"):].strip()
                            continue

                        if not line.startswith("data:"):
                            continue

                        try:
                            event = json.loads(line[len("data:"):].strip())
                        except Exception:
                            continue

                        # Prefer SSE `event:` line type; fall back to data["type"]
                        event_type = current_sse_type or event.get("type") or ""

                        # ── codegen_init ─────────────────────────────────────────
                        if event_type == "codegen_init":
                            codegen_id = event.get("codegenId") or event.get("codegen_id")
                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] codegen_init: codegenId=%s",
                                codegen_id,
                            )
                            # Register secondary index so the approve endpoint can
                            # find the session by codegen_id without needing conv id.
                            if codegen_id and conversation_id:
                                _codegen_id_to_conv[codegen_id] = conversation_id
                            import json as _json
                            yield f"data: {_json.dumps({'event': 'gwp_codegen_init', 'data': {'codegen_id': codegen_id}})}\n\n"

                        # ── session ───────────────────────────────────────────────
                        elif event_type == "session":
                            agent_session_id = event.get("sessionId") or event.get("session_id")
                            session_token = event.get("sessionToken") or event.get("session_token")
                            tool_response_url_path = event.get("toolResponseUrl") or event.get("tool_response_url")
                            if conversation_id and agent_session_id:
                                _codegen_sessions[conversation_id]["agent_session_id"] = agent_session_id
                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] session established: sessionId=%s",
                                agent_session_id,
                            )

                        # ── tool_request ──────────────────────────────────────────
                        # SSE data: { requestId, name, args }  (no "type" field)
                        elif event_type == "tool_request":
                            request_id = event.get("requestId") or event.get("request_id") or ""
                            tool_name = event.get("name") or event.get("tool_name") or ""
                            args = event.get("args") or {}

                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] tool_request: tool=%s requestId=%s",
                                tool_name, request_id,
                            )

                            ok, result_str = serve_tool_locally(tool_name, args)

                            if agent_session_id and session_token:
                                tool_resp_path = (
                                    tool_response_url_path
                                    or f"/sessions/{agent_session_id}/tool-response"
                                )
                                tool_resp_url = base_url.rstrip("/") + tool_resp_path
                                tool_resp_headers = {**headers, "X-Session-Token": session_token}
                                try:
                                    async with httpx.AsyncClient(timeout=30) as relay:
                                        tr = await relay.post(
                                            tool_resp_url,
                                            json={"requestId": request_id, "ok": ok, "result": result_str},
                                            headers=tool_resp_headers,
                                        )
                                        tr.raise_for_status()
                                    logger.info(
                                        "[GWP_EXECUTOR][CodegenUnified] Tool response sent: tool=%s ok=%s",
                                        tool_name, ok,
                                    )
                                except Exception as _tr_err:
                                    logger.warning(
                                        "[GWP_EXECUTOR][CodegenUnified] Failed to send tool response: %s",
                                        _tr_err,
                                    )
                            else:
                                logger.warning(
                                    "[GWP_EXECUTOR][CodegenUnified] Cannot send tool response — "
                                    "session not established yet (requestId=%s)", request_id,
                                )

                        # ── plan ──────────────────────────────────────────────────
                        elif event_type == "plan":
                            plan_data = event.get("data") or {}
                            markdown = plan_data.get("markdown") if isinstance(plan_data, dict) else ""
                            plan_obj = plan_data.get("plan") if isinstance(plan_data, dict) else {}
                            spec_files = plan_data.get("specFiles") if isinstance(plan_data, dict) else {}
                            if not isinstance(spec_files, dict):
                                spec_files = {}
                            # Derive the plan file name from task_type
                            _tt = getattr(self, "_task_type", None) or ""
                            plan_file_name = (
                                "ENHANCEMENT_PLAN.md" if _tt.lower() == "enhancement"
                                else "GREENFIELD_PLAN.md" if _tt.lower() == "greenfield"
                                else "MIGRATION_PLAN.md"
                            )
                            # For greenfield (and any case where markdown is absent),
                            # fall back to PLAN.json from specFiles so the frontend
                            # has something meaningful to show for approval.
                            logger.debug(
                                "[GWP_EXECUTOR][CodegenUnified] specFiles keys: %s",
                                list(spec_files.keys()),
                            )
                            if not markdown and spec_files:
                                # Key may be prefixed (e.g. "migrated/PLAN.json") — match by suffix
                                plan_json_key = next(
                                    (k for k in spec_files if k.lower().endswith("plan.json")), None
                                )
                                plan_json_content = spec_files.get(plan_json_key) if plan_json_key else None
                                if plan_json_content:
                                    # Pretty-print JSON inside a fenced block for readability
                                    try:
                                        import json as _json2
                                        parsed = _json2.loads(plan_json_content) if isinstance(plan_json_content, str) else plan_json_content
                                        markdown = f"```json\n{_json2.dumps(parsed, indent=2)}\n```"
                                    except Exception:
                                        markdown = f"```json\n{plan_json_content}\n```"
                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] plan event (%d chars markdown, %d spec files, planFileName=%s)",
                                len(markdown or ""), len(spec_files), plan_file_name,
                            )
                            import json as _json
                            yield f"data: {_json.dumps({'event': 'gwp_plan', 'data': {'markdown': markdown, 'plan': plan_obj, 'specFiles': spec_files, 'planFileName': plan_file_name}})}\n\n"

                        # ── awaitApproval ─────────────────────────────────────────
                        elif event_type == "awaitApproval":
                            approve_url_path = (
                                event.get("approveUrl")
                                or (f"/codegen/{codegen_id}/approve" if codegen_id else None)
                            )
                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] awaitApproval (approveUrl=%s)",
                                approve_url_path,
                            )

                            if conversation_id and conversation_id in _codegen_sessions:
                                _codegen_sessions[conversation_id]["pending"] = "approval"
                                # Store the full approve URL so JourneyBuilderService can
                                # call the codegen agent directly when the FE sends the
                                # gwp_tool_result trigger via POST /v1/chat/completions.
                                _codegen_sessions[conversation_id]["approve_url"] = (
                                    base_url.rstrip("/") + approve_url_path
                                    if approve_url_path else None
                                )

                            import json as _json
                            # Yield immediately so the FE knows to show the approval UI.
                            yield f"data: {_json.dumps({'event': 'gwp_await_approval', 'data': {'codegen_id': codegen_id}})}\n\n"

                            # Suspend until JourneyBuilderService forwards the decision to
                            # the codegen agent and then puts a signal on this queue.
                            # Keep-alive pings prevent load-balancers from dropping the
                            # idle connection while the user reviews the plan.
                            logger.info("[GWP_EXECUTOR][CodegenUnified] Awaiting approval signal from JBS...")
                            _KEEPALIVE_INTERVAL = 20  # seconds
                            while True:
                                try:
                                    await asyncio.wait_for(
                                        approval_queue.get(),
                                        timeout=_KEEPALIVE_INTERVAL,
                                    )
                                    break  # decision forwarded — resume stream
                                except asyncio.TimeoutError:
                                    yield ": keepalive\n\n"
                                    logger.debug(
                                        "[GWP_EXECUTOR][CodegenUnified] Sent keepalive ping (awaiting approval)"
                                    )

                            if conversation_id and conversation_id in _codegen_sessions:
                                _codegen_sessions[conversation_id]["pending"] = None
                                _codegen_sessions[conversation_id]["approve_url"] = None

                        # ── file_generated ────────────────────────────────────────
                        # Note: file contents are NOT in this event (only path+size)
                        # Full contents arrive in the final `result` event's `files` map
                        elif event_type == "file_generated":
                            file_path = event.get("path") or ""
                            file_size = event.get("size")
                            file_content = event.get("content") or ""
                            if file_path:
                                all_generated_files[file_path] = file_content if file_content else all_generated_files.get(file_path, "")
                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] file_generated: %s (%s bytes)",
                                file_path, file_size,
                            )
                            import json as _json
                            yield f"data: {_json.dumps({'event': 'gwp_file_generated', 'data': {'path': file_path, 'size': file_size, 'content': file_content}})}\n\n"

                        # ── result ────────────────────────────────────────────────
                        elif event_type == "result":
                            result_data = event if isinstance(event, dict) else {}
                            status = result_data.get("status", "unknown")
                            # result event now contains only file paths (contents delivered via file_generated events)
                            files_raw = result_data.get("files") or []
                            file_count = result_data.get("fileCount", len(files_raw))
                            skipped = result_data.get("skipped") or []
                            errors = result_data.get("errors") or []
                            error_msg = result_data.get("error") or ""
                            error_detail = result_data.get("errorDetail") or ""
                            if status == "failure" or error_msg:
                                logger.error(
                                    "[GWP_EXECUTOR][CodegenUnified] result: FAILURE status=%s "
                                    "files=%d skipped=%d errors=%d error=%s detail=%s",
                                    status, file_count, len(skipped), len(errors),
                                    error_msg, error_detail,
                                )
                            else:
                                logger.info(
                                    "[GWP_EXECUTOR][CodegenUnified] result: status=%s files=%d skipped=%d errors=%d",
                                    status, file_count, len(skipped), len(errors),
                                )

                        # ── codegen_code_complete ─────────────────────────────────────────────
                        # Codegen finished generating all files and uploaded the artifact to
                        # MinIO. IH breaks out here so builder and tester run as the next
                        # sequential steps. _finalize_codegen_session (called after the loop)
                        # POSTs fix/proceed to close the parked codegen SSE session.
                        elif event_type == "codegen_code_complete":
                            _artifact_id = (
                                event.get("artifactId") or event.get("artifact_id") or ""
                            )
                            _file_count = event.get("fileCount", 0)
                            _files = event.get("files") or []
                            # Stash everything needed for the later fix-signal POST.
                            self._codegen_id = codegen_id
                            self._codegen_fix_base_url = base_url
                            self._codegen_fix_headers = dict(headers or {})
                            self._codegen_artifact_id = _artifact_id
                            logger.info(
                                "[GWP_EXECUTOR][CodegenUnified] codegen_code_complete "
                                "— artifactId=%s files=%d — breaking SSE reader, "
                                "builder+tester run next",
                                _artifact_id,
                                _file_count,
                            )
                            import json as _json
                            yield (
                                "data: "
                                + _json.dumps(
                                    {
                                        "event": "gwp_codegen_complete",
                                        "data": {
                                            "artifactId": _artifact_id,
                                            "fileCount": _file_count,
                                            "files": _files,
                                        },
                                    }
                                )
                                + "\n\n"
                            )
                            # Codegen server is now parked in fix loop waiting for
                            # POST /codegen/{id}/fix-signal. We exit the SSE reader
                            # and let the orchestrator send that signal after builder
                            # and tester have run.
                            break

                        # ── stream_end ────────────────────────────────────────────
                        elif event_type == "stream_end":
                            logger.info("[GWP_EXECUTOR][CodegenUnified] stream_end — done")
                            break

                        # ── error ─────────────────────────────────────────────────
                        elif event_type == "error":
                            err_msg = event.get("content") or event.get("error") or "unknown error"
                            raise RuntimeError(f"Codegen agent error: {err_msg}")

                        # ── thinking / streaming content chunks ────────────────
                        elif event_type in ("thinking", "token", "content", "text_delta", "message_delta", "text"):
                            content = event.get("content") or event.get("text") or event.get("delta") or ""
                            logger.debug(
                                "[GWP_EXECUTOR][CodegenUnified] %s chunk : %s",
                                event_type, content,
                            )
                            import json as _json
                            yield f"data: {_json.dumps({'event': 'gwp_agent_thinking', 'data': {'type': event_type, 'content': content}})}\n\n"

        finally:
            if all_generated_files:
                self._codegen_artifacts: dict = {"files": all_generated_files}
                logger.info(
                    "[GWP_EXECUTOR][CodegenUnified] %d generated file(s): %s",
                    len(all_generated_files), list(all_generated_files.keys()),
                )
                import json as _json
                # Send full path→content map so the extension can write files to disk.
                yield f"data: {_json.dumps({'event': 'gwp_codegen_output', 'data': {'files': all_generated_files}})}\n\n"

            if conversation_id and conversation_id in _codegen_sessions:
                del _codegen_sessions[conversation_id]
                # Clean up secondary codegen_id index
                stale_keys = [k for k, v in _codegen_id_to_conv.items() if v == conversation_id]
                for k in stale_keys:
                    del _codegen_id_to_conv[k]
                logger.info(
                    "[GWP_EXECUTOR][CodegenUnified] Session removed for conversation_id=%s",
                    conversation_id,
                )

        # Final sentinel yield (non-SSE string) — consumed by execute_and_stream
        # and _call_gwp_agent as the "return value"
        if result_data:
            yield json.dumps(result_data)
        elif all_generated_files:
            yield json.dumps({"files": list(all_generated_files.keys())})
        else:
            yield self._stub_response(step, "codegen-unified-001")

    async def _call_planner_sse(self, *args, **kwargs) -> str:
        """Retired — superseded by _call_codegen_stream via codegen-unified-001."""
        logger.warning("[GWP_EXECUTOR] _call_planner_sse called — this path is retired.")
        return "[RETIRED] planner-gwp-001 has been replaced by codegen-unified-001."

    async def _call_codegen_mock(self, *args, **kwargs) -> str:
        """Retired — superseded by _call_codegen_stream via codegen-unified-001."""
        logger.warning("[GWP_EXECUTOR] _call_codegen_mock called — this path is retired.")
        return "[RETIRED] codegen-gwp-002 has been replaced by codegen-unified-001."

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

        # Hardcoded mock payload — mirrors the curl command for the mock endpoint.
        # artifactId is forwarded from codegen so real builder agents can pull the
        # generated artifact from MinIO when they are wired up.
        _codegen_artifact_id = getattr(self, "_codegen_artifact_id", None)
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
        if _codegen_artifact_id:
            mock_payload["artifactId"] = _codegen_artifact_id

        logger.info(
            "[GWP_EXECUTOR][Builder] Opening mock SSE stream at %s (artifactId=%s)",
            endpoint,
            _codegen_artifact_id or "n/a",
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
            return json.dumps(result_data)
        if content_parts:
            return "\n".join(content_parts)
        return self._stub_response(step, step.matched_agent_id or "builder-gwp-003")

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
        # Hardcoded mock payload — mirrors the curl command for the mock endpoint.
        # artifactId is forwarded from codegen so real tester agents can locate the
        # built artifact / deployed service when they are wired up.
        _codegen_artifact_id = getattr(self, "_codegen_artifact_id", None)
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
        if _codegen_artifact_id:
            mock_payload["artifactId"] = _codegen_artifact_id

        logger.info(
            "[GWP_EXECUTOR][Tester] Opening mock SSE stream at %s (artifactId=%s)",
            endpoint,
            _codegen_artifact_id or "n/a",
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
            return json.dumps(result_data)
        if content_parts:
            return "\n".join(content_parts)
        return self._stub_response(step, step.matched_agent_id or "tester-gwp-004")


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

    async def _finalize_codegen_session(self) -> None:
        """
        POST fix/proceed to the codegen /fix-signal endpoint after builder and
        tester have both completed.

        Decision logic:
          - builder failed  → fix with phase="build" and builder error logs
          - tester  failed  → fix with phase="test"  and tester summary
          - both passed     → proceed (codegen closes its parked SSE session)

        When real builder/tester agents arrive, the caller should re-invoke
        _call_codegen_stream after a "fix" signal and repeat until "proceed".
        """
        import httpx

        codegen_id = getattr(self, "_codegen_id", None)
        base_url = getattr(self, "_codegen_fix_base_url", None)
        headers = getattr(self, "_codegen_fix_headers", None) or {}

        if not codegen_id or not base_url:
            logger.warning(
                "[GWP_EXECUTOR] _finalize_codegen_session: no codegen_id/base_url "
                "— skipping fix-signal (codegen may not have run)"
            )
            return

        fix_url = base_url.rstrip("/") + f"/codegen/{codegen_id}/fix-signal"

        builder_arts: dict = getattr(self, "_builder_artifacts", None) or {}
        tester_arts: dict = getattr(self, "_tester_artifacts", None) or {}

        builder_failed = builder_arts and (
            builder_arts.get("status") or ""
        ).lower() in ("failed", "error")

        tester_passed = tester_arts.get("passed")  # bool | None
        tester_failed = tester_arts and (
            tester_passed is False
            or (tester_arts.get("status") or "").lower() in ("failed", "error")
        )

        if builder_failed:
            signal: dict = {
                "type": "fix",
                "phase": "build",
                "errors": [{"message": builder_arts.get("logs") or "Build failed"}],
                "guidance": None,
            }
            logger.info(
                "[GWP_EXECUTOR] Sending fix-signal phase=build → codegen %s", codegen_id
            )
        elif tester_failed:
            signal = {
                "type": "fix",
                "phase": "test",
                "errors": [{"message": tester_arts.get("summary") or "Tests failed"}],
                "guidance": None,
            }
            logger.info(
                "[GWP_EXECUTOR] Sending fix-signal phase=test → codegen %s", codegen_id
            )
        else:
            signal = {"type": "proceed"}
            logger.info(
                "[GWP_EXECUTOR] Sending fix-signal proceed → codegen %s", codegen_id
            )

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(fix_url, json=signal, headers=headers)
                resp.raise_for_status()
            logger.info(
                "[GWP_EXECUTOR] fix-signal sent (type=%s) → %s", signal["type"], fix_url
            )
        except Exception as exc:
            logger.warning(
                "[GWP_EXECUTOR] Failed to send fix-signal to codegen %s: %s",
                codegen_id,
                exc,
            )
        finally:
            # Clear stashed context so it doesn't leak into subsequent runs.
            self._codegen_id = None
            self._codegen_fix_base_url = None
            self._codegen_fix_headers = None

    def _sse(self, event: StepEvent) -> str:
        """Format a StepEvent as an SSE data line."""
        return format_step_event_as_sse(event, self.tenant_id)
