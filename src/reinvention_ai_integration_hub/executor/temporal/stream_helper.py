"""
Temporal Execution Stream Helper

Drop-in replacement for ExecutionStreamHelper that routes execution through
Temporal instead of the local in-process executor.

Same public interface:
    helper = TemporalExecutionStreamHelper(agent_resolver, tenant_config, tenant_id)
    async for sse_event in helper.execute_and_stream(matching_payload):
        yield sse_event

Internally:
1. Normalizes the plan (reuses PlanNormalizer)
2. Starts a Temporal workflow via TemporalClientWrapper
3. Polls the workflow's query handlers every 2s for new events
4. Converts events to SSE format (reuses existing formatting logic)
5. Yields SSE strings until the workflow completes
"""

import asyncio
import contextlib
import json
import logging
import os
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

# Ensure src dir is on path for imports
src_dir = Path(__file__).parent.parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from executor.event_formatter import format_step_event_as_sse  # noqa: E402
from executor.models import StepEvent  # noqa: E402
from executor.normalizer import PlanNormalizer  # noqa: E402
from executor.temporal.client import ExecutorTemporalClient  # noqa: E402
from helpers.event_builder import (  # noqa: E402
    EventBuilder,
    StepEventType as BuilderStepEventType,
)
from models.tenant_config import TenantConfig  # noqa: E402

logger = logging.getLogger(__name__)

# Default polling interval (ms) - configurable via EXECUTOR_SSE_POLL_INTERVAL_MS
DEFAULT_POLL_INTERVAL_MS = int(os.getenv("EXECUTOR_SSE_POLL_INTERVAL_MS", "2000"))


def _parse_step_number(raw: str | int) -> int | None:
    """Extract an integer step number from various input formats."""
    if isinstance(raw, int):
        return raw
    if not isinstance(raw, str) or not raw:
        return None
    if ":" in raw:
        with contextlib.suppress(ValueError, IndexError):
            return int(raw.split(":")[-1].strip())
    else:
        with contextlib.suppress(ValueError):
            return int(raw)
    return None


class TemporalExecutionStreamHelper:
    """
    Bridges Temporal workflow execution to SSE streaming.

    Same interface as ExecutionStreamHelper so it can be swapped in
    via the EXECUTOR_BACKEND toggle in JourneyBuilderService.
    """

    def __init__(
        self,
        tenant_config: TenantConfig,
        tenant_id: str,
        temporal_client: ExecutorTemporalClient | None = None,
        agent_resolver: Any = None,  # AgentResolver - deprecated, kept for backward compatibility
    ):
        """
        Initialize the Temporal execution stream helper.

        Args:
            tenant_config: Tenant configuration
            tenant_id: Tenant ID
            temporal_client: Optional pre-connected Temporal client wrapper
            agent_resolver: (Deprecated) Agent resolver - not used, Temporal activities handle resolution
        """
        self.agent_resolver = agent_resolver
        self.tenant_config = tenant_config
        self.tenant_id = tenant_id
        self.normalizer = PlanNormalizer()
        self.temporal_client = temporal_client
        self._poll_interval_s = DEFAULT_POLL_INTERVAL_MS / 1000.0
        # HITL: set after start_execution so the service layer can route signals
        self.last_workflow_id: str | None = None
        # Set True when a DAG discrepancy was detected and the workflow was NOT started
        self._hitl_intercepted: bool = False

    async def execute_and_stream(
        self,
        matching_payload: dict[str, Any],
        execution_id: str | None = None,
        step_selection: dict[str, Any] | None = None,
        presigned_url: str
        | None = None,  # accepted for interface parity; not used by Temporal path
    ) -> AsyncIterator[str]:
        """
        Execute a plan via Temporal and stream events as SSE in real-time.

        This is the main entry point, matching ExecutionStreamHelper's interface.

        Flow:
        1. Normalize the agent-matching payload into a plan
        2. Start a Temporal workflow
        3. Poll the workflow's query handlers for new events
        4. Convert events to SSE format and yield them
        5. Stop when workflow reaches a terminal state

        Args:
            matching_payload: Agent matching result payload
            execution_id: Optional execution ID
            presigned_url: Optional presigned URL (passed through to Temporal workflow args if set)

        Yields:
            SSE-formatted event strings
        """
        try:
            # 1. Normalize the plan (reuse existing normalizer - no change)
            logger.info("Normalizing agent-matching payload into execution plan")
            plan = self.normalizer.normalize(matching_payload)
            logger.info(f"Normalized plan: {len(plan.steps)} steps")

            # ── Pre-flight: HITL dependency discrepancy check ──────────────────
            # If the user selected a specific subset of steps and that subset has
            # unmet DAG dependencies, pause and show a structured choice card
            # instead of silently auto-expanding.
            # Before running the check, fetch step IDs already completed in any
            # previous partial run of this canvas workflow so they are excluded
            # from the "missing deps" calculation.
            if step_selection:
                already_completed_ids = await self._get_completed_step_ids(execution_id)
                discrepancy = self._check_selection_discrepancy(plan, step_selection, already_completed_ids)
                if discrepancy:
                    logger.info(
                        "HITL: step selection discrepancy — missing deps: %s",
                        [d["step_id"] for d in discrepancy["missing_deps"]],
                    )
                    self._hitl_intercepted = True
                    res_type = discrepancy.get("resolution_type", "missing_deps")
                    requested_names = ", ".join(s["name"] for s in discrepancy["requested_steps"])
                    missing_names = ", ".join(d["name"] for d in discrepancy["missing_deps"])
                    if res_type == "not_found":
                        content_msg = (
                            f"**Phase / step not found:** Could not find **{requested_names}** in this plan.\n\n"
                            "Please choose how to proceed:"
                        )
                    else:
                        content_msg = (
                            f"**Dependency check:** You selected **{requested_names}**, "
                            f"but it depends on **{missing_names}** which wasn't included.\n\n"
                            "Please choose how to proceed:"
                        )
                    content_event = {
                        "type": "content",
                        "content": content_msg,
                    }
                    yield f"data: {json.dumps(content_event)}\n\n"
                    hitl_event = {
                        "type": "hitl_awaiting_selection",
                        "message": "Step selection requires dependency resolution.",
                        "requested_steps": discrepancy["requested_steps"],
                        "missing_deps": discrepancy["missing_deps"],
                        "options": discrepancy["options"],
                        "resolution_type": res_type,
                        "available_phases": discrepancy.get("available_phases", []),
                    }
                    yield f"data: {json.dumps(hitl_event)}\n\n"
                    return
            # ──────────────────────────────────────────────────────────────────

            # 2. Serialize plan for Temporal (Pydantic → dict)
            plan_dict = plan.model_dump(mode="json")

            # 3. Ensure we have a connected Temporal client
            if not self.temporal_client or not self.temporal_client.is_connected:
                raise RuntimeError(
                    "Temporal client not connected. Ensure EXECUTOR_BACKEND=temporal "
                    "and Temporal server is running."
                )

            # 4. Check if a Temporal workflow already exists for this execution_id
            # (SSE-reconnect path: SSE dropped but the Temporal workflow kept running)
            is_reconnect = False
            existing = None
            if execution_id:
                existing = await self.temporal_client.check_existing_execution(
                    tenant_id=self.tenant_id,
                    execution_id=execution_id,
                )

            if existing:
                existing_status = existing.get("status", "running")
                workflow_id = existing["workflow_id"]
                self.last_workflow_id = workflow_id

                if existing_status in ("success", "failed"):
                    # ── History replay vs. fresh execution decision ────────
                    # Compare the incoming step_selection against what the
                    # completed workflow originally ran.  If they differ this is
                    # a NEW execution request (different phase/step), not a
                    # reconnect — fall through to start_execution() below.
                    def _canonical_sel(sel: dict | None) -> str:
                        if not sel:
                            return ""
                        return json.dumps(
                            {
                                "phases": sorted(str(p) for p in (sel.get("phases") or [])),
                                "step_ids": sorted(str(s) for s in (sel.get("step_ids") or [])),
                            },
                            sort_keys=True,
                        )

                    incoming_canon = _canonical_sel(step_selection)
                    stored_canon = _canonical_sel(existing.get("stored_step_selection"))

                    if incoming_canon != stored_canon:
                        if not step_selection and stored_canon:
                            # ── Continuation run ──────────────────────────────
                            # User said "complete the execution" (no step_selection)
                            # but the previous run only covered a subset.
                            # Instead of restarting from step 1, compute the steps
                            # that were NOT executed yet and run only those.
                            # _get_completed_step_ids returns cumulative_completed_ids
                            # (all steps done across ALL prior partial runs), so even
                            # steps from earlier runs (e.g. 15-23 before 1-8) are
                            # correctly excluded from the remaining set.
                            already_done = await self._get_completed_step_ids(execution_id)
                            all_step_ids = [str(s.step_id) for s in plan.steps]
                            remaining_ids = [sid for sid in all_step_ids if sid not in already_done]
                            if remaining_ids:
                                step_selection = {"phases": [], "step_ids": remaining_ids}
                                _prior_completed = list(already_done)
                                logger.info(
                                    f"Continuation run for {workflow_id}: "
                                    f"{len(already_done)} steps already done, "
                                    f"running {len(remaining_ids)} remaining: {remaining_ids}"
                                )
                                existing = None  # start a new Temporal workflow
                            else:
                                # All steps already completed — replay history
                                _stored_events = existing.get("events", [])
                                logger.info(
                                    f"All steps already completed for {workflow_id}, "
                                    f"replaying {len(_stored_events)} events"
                                )
                                for _ev in _stored_events:
                                    sse_str = self._format_event_as_sse(_ev)
                                    if sse_str:
                                        yield sse_str
                                import datetime as _dt
                                yield (
                                    f"data: {json.dumps({'type': 'event', 'eventName': 'stream_lifecycle', 'eventStatus': 'completed', 'eventMessage': 'Execution history replayed', 'journey_status': existing_status, 'steps_completed': existing.get('steps_completed', 0), 'steps_failed': existing.get('steps_failed', 0), 'steps_skipped': existing.get('steps_skipped', 0), 'total_steps': existing.get('total_steps', 0), 'is_history_replay': True, 'timestamp': _dt.datetime.utcnow().isoformat()})}\n\n"
                                )
                                return
                        else:
                            # Different explicit step_selection (e.g. "execute phase 2"
                            # after phase 1 already completed).  Must carry forward the
                            # cumulative completed IDs so the NEW workflow stores them in
                            # its result and future "complete execution" calls don't
                            # re-run steps that were finished in earlier partial runs.
                            _prior_completed = list(
                                await self._get_completed_step_ids(execution_id)
                            )
                            logger.info(
                                f"SSE history replay skipped for {workflow_id}: "
                                f"incoming step_selection {incoming_canon!r} differs from "
                                f"stored {stored_canon!r} — starting fresh execution "
                                f"(carrying {len(_prior_completed)} prior completed IDs)"
                            )
                            existing = None  # handled by if not existing block below
                    else:
                        # ── History replay (same selection / both empty) ───────────
                        # Before replaying: if the prior run had skipped steps AND the
                        # user is not requesting a specific selection (i.e. "complete
                        # execution"), check whether those skipped steps still need to
                        # run.  cumulative_completed_ids only includes *completed* steps
                        # (never skipped), so any step not in that set is still pending.
                        if not step_selection and existing.get("steps_skipped", 0) > 0:
                            already_done = await self._get_completed_step_ids(execution_id)
                            all_step_ids = [str(s.step_id) for s in plan.steps]
                            remaining_ids = [
                                sid for sid in all_step_ids if sid not in already_done
                            ]
                            if remaining_ids:
                                _prior_completed = list(already_done)
                                step_selection = {"phases": [], "step_ids": remaining_ids}
                                logger.info(
                                    f"Completion run for {workflow_id}: prior run had "
                                    f"{existing['steps_skipped']} skipped steps; "
                                    f"{len(already_done)} done, "
                                    f"running {len(remaining_ids)} remaining: {remaining_ids}"
                                )
                                existing = None  # start new workflow below

                        if existing:
                            # ── History replay path ───────────────────────────────────
                            # Workflow already COMPLETED in Temporal.  Emit all stored
                            # step-lifecycle events as an instant burst so the frontend
                            # board catches up, then send a final stream_lifecycle event
                            # and close — no polling loop required.
                            _stored_events = existing.get("events", [])
                            logger.info(
                                f"SSE history replay: workflow {workflow_id} already "
                                f"{existing_status}, replaying {len(_stored_events)} events"
                            )
                            for _ev in _stored_events:
                                sse_str = self._format_event_as_sse(_ev)
                                if sse_str:
                                    yield sse_str

                            # Final stream_lifecycle so the frontend knows the replay ended
                            import datetime as _dt
                            yield (
                                f"data: {json.dumps({'type': 'event', 'eventName': 'stream_lifecycle', 'eventStatus': 'completed', 'eventMessage': 'Execution history replayed', 'journey_status': existing_status, 'steps_completed': existing.get('steps_completed', 0), 'steps_failed': existing.get('steps_failed', 0), 'steps_skipped': existing.get('steps_skipped', 0), 'total_steps': existing.get('total_steps', 0), 'is_history_replay': True, 'timestamp': _dt.datetime.utcnow().isoformat()})}\n\n"
                            )
                            return  # ← no polling loop, stream closes here

                else:
                    # ── Live reconnect path (RUNNING) ──────────────────────
                    is_reconnect = True
                    logger.info(
                        f"SSE reconnect: attaching to existing Temporal workflow {workflow_id} "
                        f"(status={existing_status})"
                    )

                    # ── Honour mid-run step_selection ──────────────────────
                    # The user asked to execute specific phases/steps while the
                    # workflow is already running (e.g. "execute step 11").
                    # Signal the workflow to apply the new filter so any step
                    # not yet executing is skipped by the throttled_execute gate.
                    if step_selection:
                        try:
                            await self.temporal_client.send_step_selection(
                                workflow_id=workflow_id,
                                phases=step_selection.get("phases") or [],
                                step_ids=step_selection.get("step_ids") or [],
                            )
                            logger.info(
                                f"Sent step_selection_signal to running workflow {workflow_id}: "
                                f"phases={step_selection.get('phases')}, "
                                f"step_ids={step_selection.get('step_ids')}"
                            )
                        except Exception as _exc:
                            logger.warning(
                                f"Failed to send step_selection_signal to {workflow_id}: {_exc}"
                            )

                        # If the workflow is currently paused, auto-resume it so the
                        # newly selected steps can actually execute.  Without this,
                        # the step holding the serial lock stays blocked on
                        # wait_condition(not self._paused) and phase 3+ never starts.
                        if existing_status == "paused":
                            try:
                                await self.temporal_client.resume_execution(workflow_id)
                                logger.info(
                                    f"Auto-resumed paused workflow {workflow_id} "
                                    f"after step_selection_signal (phases={step_selection.get('phases')})"
                                )
                            except Exception as _exc:
                                logger.warning(
                                    f"Failed to auto-resume paused workflow {workflow_id}: {_exc}"
                                )

            if not existing:
                # Fresh execution — covers both "never existed" and the mismatch
                # case above where existing was reset to None.
                workflow_id = await self.temporal_client.start_execution(
                    plan_dict=plan_dict,
                    tenant_id=self.tenant_id,
                    execution_id=execution_id,
                    step_selection=step_selection,
                    prior_completed_ids=locals().get("_prior_completed"),
                )
                # Expose for HITL signal routing in the service layer
                self.last_workflow_id = workflow_id
                logger.info(f"Temporal workflow started: {workflow_id}, polling for events...")

            # 5. Poll for events and stream as SSE.
            # On fresh start: begin at index 0.
            # On reconnect: use a two-pass reconciliation strategy:
            #
            # Pass 1 — reconciliation burst:
            #   Replay every terminal event (step_completed / step_failed /
            #   step_skipped) that is already in the store.  This catches steps
            #   that completed in the gap between the SSE drop and this reconnect
            #   that the frontend never received a completion event for.
            #   step_started events for already-completed steps are intentionally
            #   omitted so the frontend never sees a "downgrade" from completed →
            #   in_progress.
            #
            # Pass 2 — live resume:
            #   Continue polling from just after the last stored event so new
            #   events (currently in-progress step + future steps) arrive normally.
            _STEP_TERMINAL_TYPES = {
                "step_completed",
                "step_failed",
                "step_skipped",
            }
            last_event_index = 0

            if is_reconnect:
                _stored = await self.temporal_client.query_events(workflow_id)

                # Identify which steps have reached a terminal state in the store
                _terminal_step_ids: set[str] = set()
                for _ev in _stored:
                    if _ev.get("type") in _STEP_TERMINAL_TYPES:
                        _sid = (
                            _ev.get("step_id")
                            or (_ev.get("step") or {}).get("step_id")
                        )
                        if _sid:
                            _terminal_step_ids.add(_sid)

                # Pass 1: emit terminal events for all completed steps (reconcile
                # any that the frontend missed during the gap).
                _reconciled = 0
                for _ev in _stored:
                    if _ev.get("type") in _STEP_TERMINAL_TYPES:
                        sse_str = self._format_event_as_sse(_ev)
                        if sse_str:
                            yield sse_str
                            _reconciled += 1

                # Pass 2: set last_event_index to just after the last stored event
                # so live polling continues from there without re-sending anything.
                if _stored:
                    last_event_index = _stored[-1].get("event_index", 0) + 1

                logger.info(
                    f"SSE reconnect: reconciled {_reconciled} terminal events for "
                    f"{len(_terminal_step_ids)} completed steps; "
                    f"live polling resumes from event_index={last_event_index}"
                )

            terminal_states = {"success", "failed"}

            # For reconnects, skip the first sleep so the live poll fires immediately.
            first_iteration = is_reconnect

            while True:
                if first_iteration:
                    first_iteration = False
                else:
                    await asyncio.sleep(self._poll_interval_s)

                # Query for new events
                events = await self.temporal_client.query_events(workflow_id)

                # Yield only new events (events we haven't sent yet)
                for event in events[last_event_index:]:
                    sse_str = self._format_event_as_sse(event)
                    if sse_str:
                        yield sse_str
                    last_event_index = event.get("event_index", last_event_index) + 1

                # Check if workflow has reached a terminal state
                status = await self.temporal_client.query_status(workflow_id)
                current_status = status.get("status", "running")

                if current_status in terminal_states:
                    # One final poll to catch any remaining events
                    events = await self.temporal_client.query_events(workflow_id)
                    for event in events[last_event_index:]:
                        sse_str = self._format_event_as_sse(event)
                        if sse_str:
                            yield sse_str
                    break

        except Exception as e:
            logger.error(f"Temporal execution stream failed: {e}", exc_info=True)
            error_event = {
                "type": "execution_error",
                "error": str(e),
                "message": f"Temporal execution failed: {e!s}",
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    async def _get_completed_step_ids(self, execution_id: str | None) -> set[str]:
        """
        Return the set of step_ids already completed (or in-progress) in the
        current or most recent Temporal run of this canvas workflow.

        For RUNNING workflows: queries live events via query_events() so that the
        pre-flight dependency check knows which steps are already done or executing
        mid-run — preventing false "missing dependency" warnings for steps that
        completed while the workflow was still running.

        For COMPLETED workflows: reads the stored result events (same logic as before).

        Returns an empty set if the workflow has never run or the query fails.
        """
        if not execution_id or not self.temporal_client or not self.temporal_client.is_connected:
            return set()
        try:
            workflow_id = self.temporal_client._get_workflow_id(self.tenant_id, execution_id)
            client = self.temporal_client._get_client()
            handle = client.get_workflow_handle(workflow_id)
            desc = await handle.describe()

            if desc.status.name == "RUNNING":
                # Query live events from the running workflow.
                # Treat both completed AND started steps as "accounted for" so that
                # the pre-flight dep check does not flag them as missing.
                events = await self.temporal_client.query_events(workflow_id)
                accounted: set[str] = set()
                for ev in events:
                    if ev.get("type") in ("step_completed", "step_started", "step_failed", "step_skipped"):
                        sid = ev.get("step_id") or (ev.get("step") or {}).get("step_id")
                        if sid:
                            accounted.add(sid)
                logger.debug(
                    "_get_completed_step_ids (RUNNING): %d accounted steps for %s",
                    len(accounted),
                    workflow_id,
                )
                return accounted

            if desc.status.name == "COMPLETED":
                result = await handle.result()
                # Prefer cumulative_completed_ids — it includes steps from ALL
                # prior partial runs, not just this workflow's events.
                cumulative = (result.get("metadata") or {}).get("cumulative_completed_ids")
                if cumulative:
                    completed = set(str(s) for s in cumulative)
                    logger.debug(
                        "_get_completed_step_ids (COMPLETED, cumulative): %d steps for %s",
                        len(completed),
                        workflow_id,
                    )
                    return completed
                # Fallback for older workflows that predate this field
                completed: set[str] = set()
                for ev in result.get("events", []):
                    if ev.get("type") == "step_completed":
                        sid = ev.get("step_id") or (ev.get("step") or {}).get("step_id")
                        if sid:
                            completed.add(sid)
                logger.debug(
                    "_get_completed_step_ids (COMPLETED, fallback): %d steps for %s",
                    len(completed),
                    workflow_id,
                )
                return completed

            return set()
        except Exception as exc:
            logger.debug("_get_completed_step_ids: could not fetch history (%s)", exc)
            return set()

    @staticmethod
    def _check_selection_discrepancy(
        plan: Any,
        step_selection: dict[str, Any] | None,
        already_completed_ids: set[str] | None = None,
    ) -> dict[str, Any] | None:
        """
        Pre-flight DAG check: detect if any selected step has dependencies
        that were NOT included in the selection AND have not already been
        completed in a previous partial run.

        Mirrors the phase-matching logic in JourneyExecutionWorkflow._resolve_selection
        so the pre-flight result is consistent with what the workflow would do.

        Returns a discrepancy dict with ``requested_steps``, ``missing_deps``, and
        ``options`` (suitable for the hitl_awaiting_selection SSE payload), or None
        if there is no discrepancy (safe to proceed with execution).
        """
        if not step_selection:
            return None

        steps = plan.steps  # list[NormalizedStep]
        step_by_id = {s.step_id: s for s in steps}
        all_step_ids = {s.step_id for s in steps}

        # Build numeric lookup: "22" → "Step: 22" (mirrors hitl_handler.resolve_selection)
        import re as _re

        def _extract_num(s: str) -> str | None:
            m = _re.search(r"(\d+)", str(s))
            return m.group(1) if m else None

        num_to_step_id: dict[str, str] = {}
        for step in steps:
            n = _extract_num(step.step_id)
            if n:
                num_to_step_id[n] = step.step_id

        # Resolve selected step_ids with fuzzy numeric matching
        selected_ids: set[str] = set()
        for raw in (step_selection.get("step_ids") or []):
            raw_str = str(raw).strip()
            if raw_str in step_by_id:
                selected_ids.add(raw_str)
            else:
                n = _extract_num(raw_str)
                if n and n in num_to_step_id:
                    selected_ids.add(num_to_step_id[n])
        phases = [str(p) for p in (step_selection.get("phases") or [])]
        if phases:
            for s in steps:
                step_phase = s.phase or ""
                for p in phases:
                    if (
                        step_phase == p
                        or step_phase.startswith(p + ":")
                        or step_phase.startswith(p + " ")
                        or (
                            p.isdigit()
                            and (
                                step_phase == f"Phase {p}"
                                or step_phase.startswith(f"Phase {p}:")
                                or step_phase.startswith(f"Phase {p} ")
                            )
                        )
                    ):
                        selected_ids.add(s.step_id)

        def _num(sid: str) -> str:
            return sid.replace("Step:", "").replace("Step", "").strip()

        # not_found: step_ids were specified but none resolved to a real step
        if not selected_ids:
            raw_phases = step_selection.get("phases") or []
            raw_step_ids = step_selection.get("step_ids") or []
            requested_label = ", ".join([str(p) for p in raw_phases] + [str(s) for s in raw_step_ids]) or "the requested selection"
            independent_steps = [s for s in steps if not s.depends_on]
            last_independent = independent_steps[-1] if independent_steps else None
            available_phases = sorted({s.phase for s in steps if s.phase})
            nf_options: list[dict[str, Any]] = []
            if last_independent:
                nf_options.append(
                    {
                        "label": f"Execute {last_independent.name} (last independent step)",
                        "message": f"execute step {_num(last_independent.step_id)}",
                        "variant": "primary",
                    }
                )
            nf_options.append(
                {
                    "label": "Execute entire journey",
                    "message": "execute all steps",
                    "variant": "secondary" if last_independent else "primary",
                }
            )
            return {
                "resolution_type": "not_found",
                "requested_steps": [{"step_id": "?", "name": requested_label}],
                "missing_deps": [],
                "options": nf_options,
                "available_phases": available_phases,
            }

        # Walk deps of every selected step; collect any dep NOT in selection
        missing_dep_ids: set[str] = set()
        for sid in selected_ids:
            step = step_by_id.get(sid)
            if not step:
                continue
            for dep_id in step.depends_on:
                if (
                    dep_id not in selected_ids
                    and dep_id in all_step_ids
                    and dep_id not in (already_completed_ids or set())
                ):
                    missing_dep_ids.add(dep_id)

        if not missing_dep_ids:
            return None

        # Build human-readable payload (preserving plan ordering)
        requested_steps = [
            {"step_id": s.step_id, "name": s.name} for s in steps if s.step_id in selected_ids
        ]
        missing_deps = [
            {"step_id": s.step_id, "name": s.name, "phase": s.phase or ""}
            for s in steps
            if s.step_id in missing_dep_ids
        ]

        # Build a combined "execute step X and step Y" message covering both
        # the selected steps and their missing dependencies
        all_ids_ordered = [
            s.step_id for s in steps if s.step_id in (selected_ids | missing_dep_ids)
        ]

        combined_msg = "execute " + " and ".join(f"step {_num(sid)}" for sid in all_ids_ordered)
        missing_names = ", ".join(d["name"] for d in missing_deps)

        options = [
            {
                "label": f"Execute {missing_names} first, then continue",
                "message": combined_msg,
                "variant": "primary",
            },
            {
                "label": "Execute entire journey",
                "message": "execute all steps",
                "variant": "secondary",
            },
        ]
        return {
            "resolution_type": "missing_deps",
            "requested_steps": requested_steps,
            "missing_deps": missing_deps,
            "options": options,
        }

    def _format_event_as_sse(self, event: dict[str, Any]) -> str:
        """
        Format a workflow event dict as an SSE event string.

        Workflow events are stored as StepEvent.model_dump(mode='json') dicts.
        We reconstruct a StepEvent via model_validate and pass it to the shared
        event_formatter — producing byte-identical SSE to the local executor path.

        Args:
            event: Serialized StepEvent dict from workflow state (includes event_index)

        Returns:
            SSE-formatted event string
        """
        try:
            step_event = StepEvent.model_validate(event)
            return format_step_event_as_sse(step_event, self.tenant_id)
        except Exception as e:
            logger.warning(f"Could not reconstruct StepEvent from event dict: {e}")
            # Fallback: emit the raw dict so nothing is silently dropped
            safe = {k: v for k, v in event.items() if k != "event_index"}
            return f"data: {json.dumps(safe)}\n\n"

    def _format_step_event_as_sse_UNUSED(
        self,
        event: dict[str, Any],
        event_type: str,
        timestamp: str | None,
        message: str | None,
        step: dict[str, Any],
    ) -> str:
        """Legacy step-level SSE formatter — superseded by event_formatter.py."""
        step_name = step.get("name", "Unknown Step")

        # Map event types
        step_event_type_mapping = {
            "step_started": BuilderStepEventType.STEP_STARTED,
            "step_completed": BuilderStepEventType.STEP_COMPLETED,
            "step_failed": BuilderStepEventType.STEP_FAILED,
        }

        builder_event_type = step_event_type_mapping.get(event_type)

        if builder_event_type:
            # Extract step number
            step_num = _parse_step_number(step.get("step_number", ""))

            result = event.get("result")

            # Build lifecycle event using EventBuilder (same as local executor)
            lifecycle_event = EventBuilder.create_step_event(
                step_name=step_name,
                event_type=builder_event_type,
                tenant_id=self.tenant_id,
                step_id=step.get("step_id"),
                step_number=step_num,
                agent_id=step.get("matched_agent_id"),
                agent_name=step.get("matched_agent_name"),
                output=result.get("output") if result else None,
                error=result.get("error") if result else None,
                duration_ms=result.get("duration_ms") if result else None,
            )

            # Add step info for backward compatibility
            lifecycle_event["step"] = {
                "step_id": step.get("step_id"),
                "step_number": step.get("step_number"),
                "name": step.get("name"),
                "matched_agent_id": step.get("matched_agent_id"),
                "matched_agent_name": step.get("matched_agent_name"),
            }

            # Add result info if available
            if result:
                lifecycle_event["result"] = {
                    "step_id": result.get("step_id"),
                    "status": result.get("status"),
                    "output": result.get("output"),
                    "error": result.get("error"),
                    "duration_ms": result.get("duration_ms"),
                    "agent_used": result.get("agent_used"),
                    "metadata": result.get("metadata", {}),
                }
                if result.get("output"):
                    lifecycle_event["step_output"] = result["output"]

            return EventBuilder.format_as_sse(lifecycle_event)

        # Fallback for other step events
        event_data = {
            "type": event_type,
            "timestamp": timestamp,
            "message": message,
        }
        if step:
            event_data["step"] = {
                "step_id": step.get("step_id"),
                "step_number": step.get("step_number"),
                "name": step.get("name"),
                "matched_agent_id": step.get("matched_agent_id"),
                "matched_agent_name": step.get("matched_agent_name"),
            }
        return f"data: {json.dumps(event_data)}\n\n"
