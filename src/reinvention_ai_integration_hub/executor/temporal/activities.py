"""
Temporal Activities for Journey Execution

Each activity is a unit of work that runs on a Temporal worker.
Activities can perform I/O (database lookups, HTTP calls, LLM invocations).

These activities reuse the existing executor business logic:
- ExecuteStepActivity for LLM/direct-API invocation
- MCPConnector for LiteLLM proxy communication

Agent metadata is now carried through the payload from the matching stage,
eliminating the need for DB lookups during execution.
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
from repositories.tenant_config_repository import TenantConfigRepository  # noqa: E402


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


# ── Tenant config cache (same tenant for all steps in one journey) ──────
_tenant_config_cache: dict[str, Any] = {}


def _get_tenant_config(tenant_id: str):
    """Return cached tenant config, fetching from DB only on first call per tenant."""
    if tenant_id not in _tenant_config_cache:
        repo = TenantConfigRepository()
        config = repo.get_tenant_config(tenant_id)
        if not config:
            raise ValueError(f"Tenant config not found for tenant: {tenant_id}")
        _tenant_config_cache[tenant_id] = config
    return _tenant_config_cache[tenant_id]


@activity.defn
async def resolve_and_execute_step(
    step_dict: dict[str, Any],
    tenant_id: str,
    execution_id: str,
    previous_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Resolve an agent and execute a single step.

    Agent resolution now uses the agent_metadata carried in the step payload
    instead of querying the database on every invocation.

    Tenant config is cached per tenant_id across steps (same tenant within a journey).

    Args:
        step_dict: Serialized NormalizedStep as dict
        tenant_id: Tenant ID for config lookup
        execution_id: Execution ID for tracking
        previous_results: Serialized list of previous StepResult dicts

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

        # 2. Deserialize previous results
        deserialized_previous = []
        for prev_dict in previous_results:
            try:
                deserialized_previous.append(StepResult(**prev_dict))
            except Exception:
                pass  # Skip malformed previous results

        # 3. Build StepContext
        context = StepContext(
            step=step,
            agent=agent,
            tenant_id=tenant_id,
            execution_id=execution_id,
            previous_results=deserialized_previous,
            metadata={"executor_backend": "temporal"},
        )

        # 4. Load tenant config (cached after first call for this tenant)
        tenant_config = _get_tenant_config(tenant_id)

        # 5. Execute via existing business logic
        step_activity = ExecuteStepActivity(tenant_config)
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

        # 6. Serialize result for Temporal.
        # Aggressively trim large fields to stay well under Temporal/gRPC's
        # 4 MB per-message limit (4,194,304 bytes).
        #
        # Fields that can be large:
        #   • output              — raw LLM / agent text (cap at 32 KB)
        #   • structured_output   — parsed agent JSON; keep, but cap string values
        #   • metadata.raw_agent_response — full HTTP response body (drop entirely)
        #
        # structured_output is kept because downstream steps read it via
        # _prepare_request_body (e.g. conversation_id, assistant_message).
        _MAX_OUTPUT_CHARS = 32_000     # 32 KB — plenty for display / logging
        _MAX_STRUCT_STR_CHARS = 16_000 # 16 KB per string field inside structured_output

        result_dict = result.model_dump(mode="json")

        # Trim raw output
        if result_dict.get("output") and len(result_dict["output"]) > _MAX_OUTPUT_CHARS:
            activity.logger.warning(
                f"Step {result.step_id} output truncated "
                f"({len(result_dict['output'])} → {_MAX_OUTPUT_CHARS} chars)"
            )
            result_dict["output"] = result_dict["output"][:_MAX_OUTPUT_CHARS]

        # Drop raw_agent_response from metadata — it is the full HTTP body and
        # is the primary driver of the oversized activity result payload.
        if isinstance(result_dict.get("metadata"), dict):
            result_dict["metadata"].pop("raw_agent_response", None)

        # Cap individual string fields inside structured_output
        if isinstance(result_dict.get("structured_output"), dict):
            for _key, _val in result_dict["structured_output"].items():
                if isinstance(_val, str) and len(_val) > _MAX_STRUCT_STR_CHARS:
                    activity.logger.warning(
                        f"Step {result.step_id} structured_output['{_key}'] truncated "
                        f"({len(_val)} → {_MAX_STRUCT_STR_CHARS} chars)"
                    )
                    result_dict["structured_output"][_key] = _val[:_MAX_STRUCT_STR_CHARS]

        return result_dict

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
