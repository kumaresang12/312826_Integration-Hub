"""
Temporal Activities for Journey Execution

Each activity is a unit of work that runs on a Temporal worker.
Activities perform the A2A agent call for each step.

Agent metadata (including runtime.http_config.base_url) is carried through
the payload from the matching stage — no DB lookups during execution.
"""

import logging
import time
from datetime import datetime
from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError

logger = logging.getLogger(__name__)

# ── Thread-safe module setup ────────────────────────────────────────────
# Instead of mutating sys.path at runtime inside every activity invocation,
# we add the src directory once at import time (module level, before workers fork).
import sys
from pathlib import Path

_src_dir = str(Path(__file__).parent.parent.parent)
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

# Now we can import executor modules at the top level in a thread-safe manner.
from executor.activity import ExecuteStepActivity  # noqa: E402
from executor.models import (  # noqa: E402
    ExecutionStatus,
    NormalizedStep,
    ResolvedAgent,
    StepContext,
    StepResult,
)
from executor.temporal.errors import classify_step_failure  # noqa: E402


def _resolve_agent_from_metadata(step: NormalizedStep) -> ResolvedAgent:
    """
    Build a ResolvedAgent directly from the agent_metadata carried in the step payload.

    This eliminates the per-step DB lookup.  All required fields were already
    populated by the agent-matching stage and carried through by the normalizer.

    Falls back to minimal defaults when metadata fields are missing.
    """
    meta = step.agent_metadata or {}

    return ResolvedAgent(
        agent_id=meta.get("agentId") or step.matched_agent_id,
        agent_name=meta.get("agentName") or step.matched_agent_name or "Unknown Agent",
        agent_type=meta.get("agentType", "hyperscalar"),
        provider=meta.get("provider") or step.matched_agent_provider or "unknown",
        runtime=meta.get("runtime"),
        api_base=meta.get("apiBase"),
        api_endpoint=meta.get("apiEndpoint"),
        config=meta.get("configJson") or {},
        skills=meta.get("skills") or [],
        supported_input_modes=meta.get("supportedInputModes") or [],
        supported_output_modes=meta.get("supportedOutputModes") or [],
        description=meta.get("description"),
        version=meta.get("version", "1.0.0"),
        is_active=meta.get("isActive", True),
    )


@activity.defn
async def resolve_and_execute_step(
    step_dict: dict[str, Any],
    tenant_id: str,
    execution_id: str,
    previous_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Resolve an agent from the step payload and execute the step via A2A SDK.

    Agent metadata (including runtime.http_config.base_url) is carried in the
    step payload — no database lookup is performed.

    Args:
        step_dict: Serialized NormalizedStep as dict
        tenant_id: Tenant ID for tracking only
        execution_id: Execution ID for tracking
        previous_results: Accepted for interface compatibility (not used)

    Returns:
        Serialized StepResult as dict
    """
    step = NormalizedStep(**step_dict)
    step_display_name = f"🔷 {step.name} (#{step.step_id})"

    # Send heartbeat with step name for Temporal UI visibility
    activity.heartbeat(step_display_name)

    activity.logger.info(
        f"[Temporal Activity] Executing step: {step.step_id} ({step.name}) "
        f"for tenant: {tenant_id}, execution: {execution_id}"
    )

    start_time = time.time()

    try:
        # Heartbeat to signal we're alive (important for long-running LLM calls)
        activity.heartbeat(f"⚙️ {step.name}: Resolving agent")

        # 1. Resolve agent from payload metadata (no DB lookup)
        agent = _resolve_agent_from_metadata(step)
        activity.logger.info(
            f"Resolved agent from payload metadata: {agent.agent_id} ({agent.agent_name}) "
            f"for step {step.step_id}"
        )

        # Heartbeat before LLM call
        activity.heartbeat(f"🚀 {step.name}: Calling agent API")

        # 2. Build StepContext
        context = StepContext(
            step=step,
            agent=agent,
            tenant_id=tenant_id,
            execution_id=execution_id,
            previous_results=[],
            metadata={"executor_backend": "temporal"},
        )

        # 3. Execute via A2A SDK
        step_activity = ExecuteStepActivity()
        result = await step_activity.execute(context)

        # ── Translate application-level failures into Temporal signals ────────
        # ExecuteStepActivity.execute() never raises — it always returns a
        # StepResult.  We inspect the returned status here and convert failures
        # into ApplicationError so that Temporal's RetryPolicy is triggered
        # for transient errors and the UI shows the correct ActivityTaskFailed
        # event instead of a misleading green ActivityTaskCompleted.
        if result.status == ExecutionStatus.FAILED:
            is_retryable, reason = classify_step_failure(
                error=result.error,
                error_type=(result.metadata or {}).get("error_type"),
            )
            activity.logger.warning(
                f"Step {step.step_id} failed — "
                f"{'retryable' if is_retryable else 'non-retryable'}: {reason}. "
                f"Original error: {result.error}"
            )
            raise ApplicationError(
                message=result.error or "Step execution failed",
                non_retryable=not is_retryable,
                type="RetryableStepError" if is_retryable else "NonRetryableStepError",
            )
        # ── End failure translation ────────────────────────────────────────────

        # Final heartbeat on completion
        activity.heartbeat(f"✅ {step.name}: Completed")

        activity.logger.info(
            f"Step {step.step_id} completed with status: {result.status}, "
            f"duration: {result.duration_ms}ms"
        )

        # 6. Serialize result for Temporal
        return result.model_dump(mode="json")

    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        activity.logger.error(
            f"Step {step.step_id} failed after {duration_ms}ms: {e}",
            exc_info=True,
        )
        # Return a failure result (don't swallow - let Temporal retry if configured)
        error_result = StepResult(
            step_id=step.step_id,
            status=ExecutionStatus.FAILED,
            output=None,
            error=str(e),
            duration_ms=duration_ms,
            agent_used=step.matched_agent_id,
            metadata={"error_type": type(e).__name__, "executor_backend": "temporal"},
            started_at=datetime.utcnow(),
            completed_at=datetime.utcnow(),
        )
        # Raise to trigger Temporal retry policy
        raise
