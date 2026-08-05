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

import asyncio
import logging
import os
import time
from datetime import datetime
from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError

logger = logging.getLogger(__name__)

# ── Thread-safe module setup ────────────────────────────────────────────
# Add reinvention_ai_integration_hub to sys.path for shared modules
# (core, models, helpers, services, tenantconfig, repositories).
import sys
from pathlib import Path

_ih_dir = str(
    Path(__file__).resolve().parent.parent.parent.parent
    / "reinvention_ai_integration_hub"
)
if _ih_dir not in sys.path:
    sys.path.insert(0, _ih_dir)

# Now we can import executor modules at the top level in a thread-safe manner.
from execution_service.executor.activity import ExecuteStepActivity  # noqa: E402
from execution_service.executor.models import (  # noqa: E402
    ExecutionStatus,
    NormalizedStep,
    ResolvedAgent,
    StepContext,
    StepResult,
)
from execution_service.executor.temporal.errors import (
    classify_step_failure,
)  # noqa: E402
from execution_service.repositories.agent_registry_repository import (
    AgentRegistryRepository,
)  # noqa: E402
from execution_service.repositories.tenant_config_repository import (
    TenantConfigRepository,
)  # noqa: E402

# ── Temporal client used exclusively for per-tool result signals ─────────
# Reuses the shared connection from app.py. Falls back to creating a new
# connection only if the shared client is unavailable (should not happen in
# normal operation).
_fallback_signal_client: Any = None


async def _get_or_create_signal_client():
    """Return the shared Temporal SDK client for per-tool result signalling."""
    from execution_service.app import get_shared_temporal_sdk_client

    shared = get_shared_temporal_sdk_client()
    if shared is not None:
        return shared

    # Fallback: create a dedicated connection (should rarely happen)
    global _fallback_signal_client
    if _fallback_signal_client is not None:
        return _fallback_signal_client

    from temporalio.client import Client as _TClient

    url = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
    namespace = os.getenv(
        "EXECUTION_TEMPORAL_NAMESPACE",
        os.getenv("EXECUTOR_TEMPORAL_NAMESPACE", "default"),
    )
    logger.warning(
        "[ACTIVITIES] Shared Temporal client unavailable — creating fallback "
        "connection to %s (namespace=%s)",
        url,
        namespace,
    )
    _fallback_signal_client = await _TClient.connect(url, namespace=namespace)
    return _fallback_signal_client


def _resolve_agent_from_metadata(step: NormalizedStep) -> ResolvedAgent:
    """
    Build a ResolvedAgent from the agent_metadata carried in the step payload.

    Sparse metadata (only agentId) is carried by design; full agent details
    (runtime, http_config, etc.) are hydrated from the registry if missing.

    This ensures Tier-2 Agent API execution works by fetching runtime config
    on demand instead of falling back to Tier-3 LLM.
    """
    meta = step.agent_metadata or {}
    agent_id = meta.get("agentId") or step.matched_agent_id or step.step_id

    # Start with metadata fields (sparse payload)
    resolved = ResolvedAgent(
        agent_id=agent_id,
        agent_name=meta.get("agentName") or step.matched_agent_name or "Unknown Agent",
        agent_type=meta.get("agentType", "hyperscalar"),
        provider=meta.get("provider") or step.matched_agent_provider or "unknown",
        url=meta.get("url"),
        agent_card=meta.get("agentCard") or meta.get("agent_card"),
        runtime=meta.get("runtime"),
        marketplace_info=meta.get("marketplaceInfo")
        or meta.get("marketplace_info")
        or {},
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

    # Hydrate from registry if runtime is missing (sparse metadata case)
    if agent_id and not resolved.runtime:
        try:
            repo = AgentRegistryRepository()
            full_agent = repo.get_agent_by_id(agent_id)
            if full_agent:
                # Enrich with full agent details
                resolved.runtime = full_agent.runtime
                resolved.url = resolved.url or full_agent.url
                resolved.agent_card = resolved.agent_card or full_agent.agent_card
                resolved.agent_name = resolved.agent_name or full_agent.agent_name
                resolved.description = resolved.description or full_agent.description
                resolved.skills = resolved.skills or (full_agent.skills or [])
                resolved.marketplace_info = (
                    resolved.marketplace_info or full_agent.marketplace_info or {}
                )
                resolved.agent_metadata = (
                    resolved.agent_metadata or full_agent.agent_metadata or {}
                )
                logger.info(
                    f"[AGENT_HYDRATION] Loaded full agent {agent_id} from registry: "
                    f"runtime={'http_config' in str(resolved.runtime).lower()}"
                )
        except Exception as e:
            logger.warning(
                f"[AGENT_HYDRATION] Failed to hydrate agent {agent_id} from registry: {e}"
            )
            # Continue with sparse metadata; Executor will use Tier-3 fallback if needed

    return resolved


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
async def finalize_journey_execution(payload: dict[str, Any]) -> dict[str, Any]:
    """Sync execution results to JourneyStoreWorkflow and revert/complete."""
    from execution_service.core.finalize_execution import finalize_execution_run
    from execution_service.core.temporal_client import (
        EXECUTION_NAMESPACE,
        ExecutionServiceTemporalClient,
    )

    tenant_id = payload["tenant_id"]
    journey_id = payload["journey_id"]
    exec_status = payload["exec_status"]
    step_results = payload.get("step_results") or {}
    current_step = payload.get("current_step")
    plan_total_steps = payload.get("plan_total_steps", 0)

    client = ExecutionServiceTemporalClient()
    temporal_host = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
    host, _, port_str = temporal_host.partition(":")
    port = int(port_str) if port_str else 7233
    namespace = os.getenv("EXECUTION_TEMPORAL_NAMESPACE", EXECUTION_NAMESPACE)
    await client.connect(host=host, port=port, namespace=namespace)

    try:
        return await finalize_execution_run(
            client,
            tenant_id=tenant_id,
            journey_id=journey_id,
            exec_status=exec_status,
            step_results=step_results,
            current_step=current_step,
            plan_total_steps=plan_total_steps,
        )
    finally:
        await client.disconnect()


@activity.defn
async def resolve_and_execute_step(
    step_dict: dict[str, Any],
    tenant_id: str,
    execution_id: str,
    previous_results: list[dict[str, Any]],
    presigned_urls: list[str] | None = None,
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
        presigned_urls: Optional list of presigned URLs to fetch file data from

    Returns:
        Serialized StepResult as dict
    """
    # Strip transport-only keys before validating against NormalizedStep.
    # ``_plan_metadata`` carries journey-level values (e.g. ITSM repo_url /
    # branch / github_token from PROJECT_CONTEXT) that the workflow
    # attached to every step_dict.  We pop it here so NormalizedStep's
    # schema isn't surprised by an unknown key, then merge it into
    # ``StepContext.metadata`` further down.
    _plan_metadata: dict[str, Any] = step_dict.pop("_plan_metadata", None) or {}
    if _plan_metadata:
        # Mask any token-shaped values before logging so secrets do not
        # leak into Temporal history / log shipping.
        _redacted = {
            k: ("<set>" if "token" in k.lower() or "secret" in k.lower() else v)
            for k, v in _plan_metadata.items()
        }
        activity.logger.info(
            f"[ACTIVITY] Received plan-level metadata for step "
            f"{step_dict.get('step_id', '?')}: {_redacted}"
        )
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
        # Inject injected HITL response (if the workflow is re-running this activity
        # after receiving a hitl_tool_response_signal) into context metadata so that
        # _execute_via_mcp can apply the human-provided values.
        injected_hitl_response: dict | None = step_dict.get("_hitl_response")
        completed_tool_results: list[dict[str, Any]] = (
            step_dict.get("_completed_tool_results") or []
        )
        context = StepContext(
            step=step,
            agent=agent,
            tenant_id=tenant_id,
            execution_id=execution_id,
            previous_results=deserialized_previous,
            metadata={
                "executor_backend": "temporal",
                # Journey-level metadata first (lowest precedence) so
                # any per-step internal keys below can override if needed.
                # The activity layer (``activity.py`` line ~1924) maps
                # ``context.metadata[field_name]`` into ``data_part``
                # whenever ``field_name`` is in the agent's input_schema —
                # this is the deterministic, parser-free path for fields
                # like ITSM ``repo_url`` / ``branch`` / ``github_token``.
                **_plan_metadata,
                **(
                    {"injected_hitl_response": injected_hitl_response}
                    if injected_hitl_response
                    else {}
                ),
                **(
                    {"completed_tool_results": completed_tool_results}
                    if completed_tool_results
                    else {}
                ),
            },
        )

        # Fetch presigned URL data and inject into context for file-capable agents.
        # Backward compatibility: include both presigned_data (first item) and
        # presigned_data_list (all fetched items).
        all_presigned_urls: list[str] = [
            u for u in (presigned_urls or []) if isinstance(u, str) and u
        ]

        if all_presigned_urls:
            from execution_service.executor.presigned_url_fetcher import (
                PresignedURLFetcher,
            )

            fetcher = PresignedURLFetcher(timeout=30)
            resolved_data: list[dict[str, Any]] = []
            for url in all_presigned_urls:
                fetch_result = await fetcher.fetch(url)
                if not fetch_result:
                    continue
                content_bytes, content_type, filename = fetch_result
                resolved_data.append(
                    {
                        "content": content_bytes,
                        "content_type": content_type,
                        "filename": filename,
                    }
                )

            if resolved_data:
                context.metadata["presigned_data_list"] = resolved_data
                context.metadata["presigned_data"] = resolved_data[0]
                activity.logger.info(
                    "Fetched presigned data for step %s: files=%d",
                    step.step_id,
                    len(resolved_data),
                )

        # 4. Load tenant config (cached after first call for this tenant)
        tenant_config = _get_tenant_config(tenant_id)

        # 5. Execute via existing business logic
        step_activity = ExecuteStepActivity(tenant_config)

        # Wire a minimal "emit HITL event" callback so that when the activity
        # detects a HITL scenario it raises HITLRequired instead of blocking.
        # ExecuteStepActivity._hitl_pause() checks for hitl_queue first; when it
        # is absent it returns None (no-op).  For the Temporal path we raise a
        # special ApplicationError so the workflow can intercept it.
        context.metadata["temporal_hitl_raise"] = True

        # ── Per-tool real-time streaming via workflow signals ─────────────────
        # When the MCP tool chain has multiple tools, signal the parent workflow
        # after each tool completes so the workflow can emit a TOOL_RESULT SSE
        # event immediately (rather than batching them all after the step ends).
        _act_info = activity.info()
        _wf_id = _act_info.workflow_id
        _wf_run_id = _act_info.workflow_run_id
        context.metadata["workflow_id"] = _wf_id
        context.metadata["workflow_run_id"] = _wf_run_id

        async def _signal_tool_result(tool_result: dict) -> None:
            _client = await _get_or_create_signal_client()
            handle = _client.get_workflow_handle(_wf_id, run_id=_wf_run_id)
            await handle.signal("tool_result_signal", tool_result)

        context.metadata["_signal_tool_result"] = _signal_tool_result

        result = await step_activity.execute(context)

        # ── Translate application-level failures into Temporal signals ────────
        # ExecuteStepActivity.execute() never raises — it always returns a
        # StepResult.  We inspect the returned status here and convert failures
        # into ApplicationError so that Temporal's RetryPolicy is triggered
        # for transient errors and the UI shows the correct ActivityTaskFailed
        # event instead of a misleading green ActivityTaskCompleted.
        if result.status == ExecutionStatus.FAILED:
            # Check if this is a HITL Required signal raised by _hitl_pause
            if result.error and result.error.startswith("HITL_REQUIRED:"):
                # Re-raise as a non-retryable HITL signal for the workflow to intercept
                raise ApplicationError(
                    message=result.error,
                    non_retryable=True,
                    type="HITLRequired",
                )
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
