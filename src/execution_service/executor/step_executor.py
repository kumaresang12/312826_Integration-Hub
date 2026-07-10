"""
Step Executor - Sequential plan execution engine
This is what becomes a @workflow.defn when migrating to Temporal
"""

import asyncio
import logging

# Import top-level models
import sys
import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path

from .activity import ExecuteStepActivity
from .models import (
    ExecutionResult,
    ExecutionStatus,
    HITLToolResponse,
    NormalizedPlan,
    NormalizedStep,
    ResolvedAgent,
    StepContext,
    StepEvent,
    StepEventType,
    StepResult,
)

# TODO - Market Research UMP - Demo (Not product due to scripted flow)
from .mcp_tool_matcher import MCPToolMatcher

# Shared modules (models, services) live in reinvention_ai_integration_hub
_ih_dir = str(
    Path(__file__).resolve().parent.parent.parent / "reinvention_ai_integration_hub"
)
if _ih_dir not in sys.path:
    sys.path.insert(0, _ih_dir)

from models.tenant_config import TenantConfig
from services.agent_registry_service import AgentRegistryService

logger = logging.getLogger(__name__)


class StepExecutor:
    """
    Sequential executor for normalized plans.
    Walks through steps one by one and executes them via activity.

    Agent configuration is hydrated from the AgentRegistryService at execution
    time using the agentId stored in the slim execution payload. The registry
    service maintains an in-memory cache (5-minute TTL) so lookups are fast.

    When migrating to Temporal:
    - Add @workflow.defn class decorator
    - Add @workflow.run to execute() method
    - Convert activity calls to workflow.execute_activity()
    - The on_step_event callback becomes Temporal event history

    The core logic stays identical.
    """

    def __init__(
        self,
        tenant_config: TenantConfig,
    ):
        """
        Initialize the step executor.

        Args:
            tenant_config: Tenant configuration for activity execution
        """
        self.tenant_config = tenant_config
        self.activity = ExecuteStepActivity(tenant_config)
        self._agent_registry = AgentRegistryService()
        # TODO - Market Research UMP - Demo (Not product due to scripted flow)
        self.tool_matcher = MCPToolMatcher(tenant_config=tenant_config)
        # Per-execution HITL queue: production by orchestrator, consumed by activity
        # Keyed by execution_id, value is asyncio.Queue[HITLToolResponse]
        self._hitl_queues: dict[str, asyncio.Queue] = {}

    def register_hitl_queue(self, execution_id: str, queue: asyncio.Queue) -> None:
        """Register a HITL response queue for a specific execution."""
        self._hitl_queues[execution_id] = queue
        logger.info(f"[HITL] Registered HITL queue for execution {execution_id}")

    def unregister_hitl_queue(self, execution_id: str) -> None:
        """Unregister and discard the HITL queue for an execution."""
        self._hitl_queues.pop(execution_id, None)

    def get_hitl_queue(self, execution_id: str) -> asyncio.Queue | None:
        return self._hitl_queues.get(execution_id)

    async def execute(
        self,
        plan: NormalizedPlan,
        tenant_id: str,
        on_step_event: Callable[[StepEvent], Awaitable[None]],
        execution_id: str | None = None,
        presigned_data: dict | None = None,
        caller_token: str | None = None,
    ) -> ExecutionResult:
        """
        Execute a normalized plan sequentially.

        Args:
            plan: Normalized plan to execute
            tenant_id: Tenant ID
            on_step_event: Async callback for step events (for SSE streaming)
            execution_id: Optional execution ID (generated if not provided)
            presigned_data: Optional presigned data dict with keys: content (bytes), content_type (str), filename (str)

        Returns:
            ExecutionResult with all step outcomes
        """
        execution_id = execution_id or f"exec-{uuid.uuid4().hex[:12]}"
        start_time = time.time()
        started_at = datetime.utcnow()

        logger.info(
            f"Starting execution {execution_id} with {len(plan.steps)} steps, tenant: {tenant_id}"
        )

        # Log presigned data availability
        if presigned_data:
            _single = presigned_data.get("presigned_data", presigned_data)
            _list = presigned_data.get("presigned_data_list") if isinstance(presigned_data, dict) else None
            logger.info(
                f"Execution has presigned data available: "
                f"filename={_single.get('filename') if isinstance(_single, dict) else 'n/a'}, "
                f"type={_single.get('content_type') if isinstance(_single, dict) else 'n/a'}, "
                f"size={len(_single.get('content', b'')) if isinstance(_single, dict) else 0} bytes, "
                f"files={len(_list) if isinstance(_list, list) else 1}"
            )

        # Emit execution start event
        await on_step_event(
            StepEvent(
                type=StepEventType.EXECUTION_START,
                message=f"Starting execution of {len(plan.steps)} steps",
                timestamp=started_at,
                total_steps=len(plan.steps),
                workflow_id=execution_id,
            )
        )

        results: list[StepResult] = []
        previous_results: list[StepResult] = []

        try:
            # Execute each step sequentially
            for step in plan.steps:
                logger.info(f"Processing step: {step.step_id} ({step.name})")

                # TODO - Market Research UMP - Demo (Not product due to scripted flow)
                # Resolve execution target using 3-tier cascade: Tool → Agent → LLM fallback
                try:
                    agent = self._resolve_step_agent(step)
                    logger.info(
                        f"Resolved for step {step.step_id}: "
                        f"{agent.agent_id} ({agent.agent_name}), "
                        f"execution_mode={step.execution_mode}"
                    )
                except Exception as e:
                    logger.error(
                        f"Failed to resolve agent for step {step.step_id}: {e}"
                    )
                    # Build a stub result so the failure is counted and the error is surfaced
                    stub_result = StepResult(
                        step_id=step.step_id,
                        status=ExecutionStatus.FAILED,
                        output=None,
                        error=f"Resolution failed: {e!s}",
                        duration_ms=0,
                        agent_used=step.matched_agent_id,
                        metadata={
                            "agent_name": step.matched_agent_name,
                            "error_type": type(e).__name__,
                        },
                        started_at=datetime.utcnow(),
                        completed_at=datetime.utcnow(),
                    )
                    results.append(stub_result)
                    previous_results.append(stub_result)
                    # Emit failure event with the stub result so the UI gets the error text
                    await on_step_event(
                        StepEvent(
                            type=StepEventType.STEP_FAILED,
                            step=step,
                            result=stub_result,
                            message=f"Failed to resolve agent: {e!s}",
                        )
                    )
                    # Stop execution on agent resolution failure
                    break

                # Build step context
                context = StepContext(
                    step=step,
                    agent=agent,
                    tenant_id=tenant_id,
                    execution_id=execution_id,
                    previous_results=previous_results,
                    caller_token=caller_token,
                    metadata={},
                )

                # Add presigned data to context metadata if available
                if presigned_data:
                    _single = presigned_data.get("presigned_data", presigned_data)
                    _list = presigned_data.get("presigned_data_list") if isinstance(presigned_data, dict) else None
                    if isinstance(_single, dict):
                        context.metadata["presigned_data"] = _single
                    if isinstance(_list, list) and _list:
                        context.metadata["presigned_data_list"] = _list
                    content_size = len(_single.get("content", b"")) if isinstance(_single, dict) else 0
                    logger.info(
                        f"Added presigned data to step context ({content_size} bytes, "
                        f"type: {_single.get('content_type') if isinstance(_single, dict) else 'n/a'}, "
                        f"filename: {_single.get('filename') if isinstance(_single, dict) else 'n/a'}, "
                        f"files: {len(_list) if isinstance(_list, list) else 1})"
                    )

                # Pass the HITL queue into context so the activity can pause and wait
                hitl_queue = self._hitl_queues.get(execution_id)
                if hitl_queue is not None:
                    context.metadata["hitl_queue"] = hitl_queue
                    context.metadata["on_step_event"] = on_step_event

                # Emit step started event
                await on_step_event(
                    StepEvent(
                        type=StepEventType.STEP_STARTED,
                        step=step,
                        message=f"Starting step: {step.name}",
                    )
                )

                # Execute the step via activity
                result = await self.activity.execute(context)
                results.append(result)
                previous_results.append(result)

                # Emit completion or failure event
                if result.status == ExecutionStatus.SUCCESS:
                    await on_step_event(
                        StepEvent(
                            type=StepEventType.STEP_COMPLETED,
                            step=step,
                            result=result,
                            message=f"Completed step: {step.name}",
                        )
                    )
                else:
                    await on_step_event(
                        StepEvent(
                            type=StepEventType.STEP_FAILED,
                            step=step,
                            result=result,
                            message=f"Step failed: {result.error}",
                        )
                    )
                    # Stop execution on step failure
                    logger.warning(
                        f"Step {step.step_id} failed, stopping execution. Error: {result.error}"
                    )
                    break

            # Emit STEP_SKIPPED events for any steps that were never reached
            # (happens after an early break due to failure)
            for skipped_step in plan.steps[len(results) :]:
                logger.info(
                    f"Emitting skipped event for unreached step: {skipped_step.step_id}"
                )
                await on_step_event(
                    StepEvent(
                        type=StepEventType.STEP_SKIPPED,
                        step=skipped_step,
                        message="Step skipped due to earlier failure",
                    )
                )

            # Calculate final stats
            total_duration_ms = int((time.time() - start_time) * 1000)
            completed_at = datetime.utcnow()

            steps_completed = sum(
                1 for r in results if r.status == ExecutionStatus.SUCCESS
            )
            steps_failed = sum(1 for r in results if r.status == ExecutionStatus.FAILED)
            steps_skipped = len(plan.steps) - len(results)

            # Determine overall status
            if steps_failed > 0:
                overall_status = ExecutionStatus.FAILED
                error_msg = f"{steps_failed} step(s) failed"
            elif steps_skipped > 0:
                overall_status = ExecutionStatus.FAILED
                error_msg = f"{steps_skipped} step(s) skipped due to earlier failure"
            else:
                overall_status = ExecutionStatus.SUCCESS
                error_msg = None

            execution_result = ExecutionResult(
                status=overall_status,
                steps=results,
                total_duration_ms=total_duration_ms,
                steps_completed=steps_completed,
                steps_failed=steps_failed,
                steps_skipped=steps_skipped,
                error=error_msg,
                metadata={
                    "execution_id": execution_id,
                    "total_steps": len(plan.steps),
                },
                started_at=started_at,
                completed_at=completed_at,
            )

            # Emit execution complete event (journey_run_completed)
            event_type = (
                StepEventType.EXECUTION_COMPLETE
                if overall_status == ExecutionStatus.SUCCESS
                else StepEventType.EXECUTION_FAILED
            )

            # Create event with execution summary metadata
            completion_event = StepEvent(
                type=event_type,
                message=(
                    f"Execution completed: {steps_completed}/{len(plan.steps)} steps successful"
                    if overall_status == ExecutionStatus.SUCCESS
                    else f"Execution failed: {error_msg}"
                ),
                result=None,
                timestamp=completed_at,
                # Carry counts so the orchestrator can include them in journey_run_completed
                execution_summary={
                    "steps_completed": steps_completed,
                    "steps_failed": steps_failed,
                    "steps_skipped": steps_skipped,
                    "total_steps": len(plan.steps),
                },
            )

            # This will be picked up by _format_event_as_sse and formatted as journey_run_completed
            await on_step_event(completion_event)

            logger.info(
                f"Execution {execution_id} completed with status: {overall_status}, "
                f"duration: {total_duration_ms}ms, "
                f"completed: {steps_completed}/{len(plan.steps)}"
            )

            return execution_result

        except Exception as e:
            logger.error(
                f"Execution {execution_id} failed with exception: {e}", exc_info=True
            )

            total_duration_ms = int((time.time() - start_time) * 1000)

            # Emit failure event
            await on_step_event(
                StepEvent(
                    type=StepEventType.EXECUTION_FAILED,
                    message=f"Execution failed: {e!s}",
                )
            )

            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                steps=results,
                total_duration_ms=total_duration_ms,
                steps_completed=sum(
                    1 for r in results if r.status == ExecutionStatus.SUCCESS
                ),
                steps_failed=sum(
                    1 for r in results if r.status == ExecutionStatus.FAILED
                ),
                steps_skipped=len(plan.steps) - len(results),
                error=str(e),
                metadata={"execution_id": execution_id},
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

    # ------------------------------------------------------------------
    # TODO - Market Research UMP - Demo (Not product due to scripted flow)
    # Cascading resolution: tool_metadata → agent_metadata → LLM fallback
    # ------------------------------------------------------------------

    def _resolve_step_agent(self, step: NormalizedStep) -> ResolvedAgent:
        """
        Resolve the execution target for a step using a 3-tier cascade:

        1. **tool_metadata** — If the step already has tool_metadata (from
           the normalizer / LLM-assigned MCP tool), or if the MCPToolMatcher
           dynamically matches a registered MCP tool, use MCP execution.
        2. **agent_metadata** — If a registered agent was matched to this
           step (via the agent-matching service), use agent execution.
        3. **LLM fallback** — No tool and no agent; the step is executed
           via a plain LiteLLM chat completion.

        Side-effects: mutates ``step.execution_mode``, ``step.mcp_tool_name``,
        and ``step.tool_metadata`` when dynamic tool matching succeeds.
        """

        # ── Tier 1: MCP tool resolution ──────────────────────────────
        tool_name = self._resolve_tool(step)
        if tool_name:
            step.execution_mode = "mcp"
            step.mcp_tool_name = tool_name
            logger.info(f"[Tier-1 TOOL] step {step.step_id} -> MCP tool '{tool_name}'")
            return ResolvedAgent(
                agent_id=f"mcp-tool:{tool_name}",
                agent_name=f"MCP:{tool_name}",
                agent_type="mcp",
                provider="litellm-mcp",
                config={},
            )

        # ── Tier 2: Agent resolution ─────────────────────────────────
        agent_id = (
            step.agent_metadata.get("agent_id")
            or step.agent_metadata.get("agentId")
            or step.matched_agent_id
        )
        if agent_id:
            step.execution_mode = "agent"

            # Hydrate full agent details from registry (slim payload only carries agentId).
            # Falls back to whatever partial metadata exists in agent_metadata (legacy/test).
            registry_agent = self._agent_registry.get_agent_by_id(agent_id)
            if registry_agent:
                logger.info(
                    f"[Tier-2 AGENT] step {step.step_id} -> agent '{agent_id}' (hydrated from registry)"
                )
                return ResolvedAgent(
                    agent_id=registry_agent.agent_id,
                    agent_name=registry_agent.agent_name,
                    agent_type=registry_agent.agent_type,
                    provider=registry_agent.provider,
                    url=registry_agent.url,
                    agent_card=registry_agent.agent_card,
                    runtime=registry_agent.runtime,
                    marketplace_info=registry_agent.marketplace_info or {},
                    agent_metadata=registry_agent.agent_metadata or {},
                    api_base=registry_agent.url,
                    api_endpoint=None,
                    config={},
                    skills=registry_agent.skills or [],
                    supported_input_modes=registry_agent.supported_input_modes or [],
                    supported_output_modes=registry_agent.supported_output_modes or [],
                    description=registry_agent.description,
                    version=registry_agent.version or "1.0.0",
                    is_active=registry_agent.is_active,
                )

            # Registry miss — fall back to partial metadata embedded in payload (legacy)
            logger.warning(
                f"[Tier-2 AGENT] step {step.step_id}: agent '{agent_id}' not found in registry, "
                "using embedded agent_metadata (legacy fallback)"
            )
            runtime_config = step.agent_metadata.get("runtime")
            agent_config = (
                step.agent_metadata.get("config")
                or step.agent_metadata.get("config_json")
                or step.agent_metadata.get("configJson")
                or {}
            )
            if runtime_config and isinstance(runtime_config, dict):
                http_config = runtime_config.get("http_config", {})
                if http_config and not agent_config:
                    agent_config = http_config

            return ResolvedAgent(
                agent_id=agent_id,
                agent_name=(
                    step.agent_metadata.get("agent_name")
                    or step.agent_metadata.get("agentName")
                    or step.matched_agent_name
                    or "Unknown"
                ),
                agent_type=(
                    step.agent_metadata.get("agent_type")
                    or step.agent_metadata.get("agentType")
                    or "generic"
                ),
                provider=(
                    step.agent_metadata.get("provider")
                    or step.matched_agent_provider
                    or "unknown"
                ),
                url=step.agent_metadata.get("url"),
                agent_card=step.agent_metadata.get("agent_card")
                or step.agent_metadata.get("agentCard"),
                runtime=step.agent_metadata.get("runtime"),
                api_base=step.agent_metadata.get("api_base")
                or step.agent_metadata.get("apiBase"),
                api_endpoint=step.agent_metadata.get("api_endpoint")
                or step.agent_metadata.get("apiEndpoint"),
                config=agent_config,
                skills=step.agent_metadata.get("skills", []),
                supported_input_modes=step.agent_metadata.get("supported_input_modes")
                or step.agent_metadata.get("supportedInputModes", []),
                supported_output_modes=step.agent_metadata.get("supported_output_modes")
                or step.agent_metadata.get("supportedOutputModes", []),
                description=step.agent_metadata.get("description"),
                version=step.agent_metadata.get("version", "1.0.0"),
                is_active=step.agent_metadata.get("is_active")
                or step.agent_metadata.get("isActive", True),
            )

        # ── Tier 3: LLM fallback ─────────────────────────────────────
        step.execution_mode = "llm-fallback"
        logger.info(
            f"[Tier-3 LLM] step {step.step_id} -> LLM fallback "
            f"(no tool or agent matched)"
        )
        return ResolvedAgent(
            agent_id=f"llm-fallback:{step.step_id}",
            agent_name="LLM Fallback",
            agent_type="llm-fallback",
            provider="litellm",
            config={},
        )

    def _resolve_tool(self, step: NormalizedStep) -> str | None:
        """
        Resolve an MCP tool for a step.

        Only steps that were pre-matched at plan-time (first step →
        ``tavily_search``, last step → ``creative-brief``) will resolve
        here. All other steps fall through to agent / LLM-fallback tiers.
        """
        if step.tool_metadata and step.tool_metadata.get("tool_name"):
            tool_name = step.tool_metadata["tool_name"]
            logger.info(
                f"[Tier-1 TOOL] step {step.step_id} using pre-matched tool '{tool_name}'"
            )
            step.tool_chain = step.tool_metadata.get("tool_chain", [tool_name])
            return tool_name

        return None
