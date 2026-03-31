"""
Step Executor - Sequential plan execution engine
This is what becomes a @workflow.defn when migrating to Temporal
"""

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
    NormalizedPlan,
    ResolvedAgent,
    StepContext,
    StepEvent,
    StepEventType,
    StepResult,
)

src_dir = Path(__file__).parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class StepExecutor:
    """
    Sequential executor for normalized plans.
    Walks through steps one by one and executes them via activity.

    Agent resolution is now embedded in the normalized plan via agent_metadata,
    eliminating runtime database lookups during execution.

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

    async def execute(
        self,
        plan: NormalizedPlan,
        tenant_id: str,
        on_step_event: Callable[[StepEvent], Awaitable[None]],
        execution_id: str | None = None,
        presigned_data: dict | None = None,
        attached_files: list[dict] | None = None,
    ) -> ExecutionResult:
        """
        Execute a normalized plan sequentially.

        Args:
            plan: Normalized plan to execute
            tenant_id: Tenant ID
            on_step_event: Async callback for step events (for SSE streaming)
            execution_id: Optional execution ID (generated if not provided)
            presigned_data: Optional presigned data dict with keys: content (bytes), content_type (str), filename (str)
            attached_files: Optional list of base64-encoded file dicts [{filename, file_content, content_type}]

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
            logger.info(
                f"Execution has presigned data available: "
                f"filename={presigned_data.get('filename')}, "
                f"type={presigned_data.get('content_type')}, "
                f"size={len(presigned_data.get('content', b''))} bytes"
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

                # Resolve agent from metadata embedded in normalized step
                try:
                    # Construct ResolvedAgent directly from step's agent_metadata
                    # This eliminates runtime database lookups
                    # Handle both camelCase (from matching service) and snake_case field names
                    
                    # Extract runtime configuration (contains http_config, input_schema, output_schema)
                    runtime_config = step.agent_metadata.get("runtime")
                    
                    # For legacy compatibility, extract config from runtime.http_config if available
                    agent_config = {}
                    if runtime_config and isinstance(runtime_config, dict):
                        http_config = runtime_config.get("http_config", {})
                        if http_config:
                            agent_config = http_config  # Use http_config as the legacy config

                    agent = ResolvedAgent(
                        agent_id=step.agent_metadata.get("agent_id")
                        or step.agent_metadata.get("agentId")
                        or step.matched_agent_id,
                        agent_name=step.agent_metadata.get("agent_name")
                        or step.agent_metadata.get("agentName")
                        or step.matched_agent_name
                        or "Unknown",
                        agent_type=step.agent_metadata.get("agent_type")
                        or step.agent_metadata.get("agentType")
                        or "generic",
                        provider=step.agent_metadata.get("provider")
                        or step.matched_agent_provider
                        or "unknown",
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
                    logger.info(
                        f"Resolved agent for step {step.step_id}: "
                        f"{agent.agent_id} ({agent.agent_name})"
                    )
                except Exception as e:
                    logger.error(f"Failed to resolve agent for step {step.step_id}: {e}")
                    # Build a stub result so the failure is counted and the error is surfaced
                    stub_result = StepResult(
                        step_id=step.step_id,
                        status=ExecutionStatus.FAILED,
                        output=None,
                        error=f"Agent resolution failed: {e!s}",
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
                    metadata={
                        "plan_strategy": plan.strategy,
                        "plan_model": plan.model,
                    },
                )

                # Add presigned data to context metadata if available
                if presigned_data:
                    context.metadata["presigned_data"] = presigned_data
                    content_size = len(presigned_data.get("content", b""))
                    logger.info(
                        f"Added presigned data to step context ({content_size} bytes, "
                        f"type: {presigned_data.get('content_type')}, "
                        f"filename: {presigned_data.get('filename')})"
                    )

                # Add attached files to context metadata if available
                if attached_files:
                    context.metadata["attached_files"] = attached_files
                    logger.info(
                        f"Added {len(attached_files)} attached file(s) to step context"
                    )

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
                logger.info(f"Emitting skipped event for unreached step: {skipped_step.step_id}")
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

            steps_completed = sum(1 for r in results if r.status == ExecutionStatus.SUCCESS)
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
                    "plan_strategy": plan.strategy,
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
            logger.error(f"Execution {execution_id} failed with exception: {e}", exc_info=True)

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
                steps_completed=sum(1 for r in results if r.status == ExecutionStatus.SUCCESS),
                steps_failed=sum(1 for r in results if r.status == ExecutionStatus.FAILED),
                steps_skipped=len(plan.steps) - len(results),
                error=str(e),
                metadata={"execution_id": execution_id},
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )
