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
import os
import json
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
# Created lazily (first use) and reused across calls on the same host.
_signal_client_cache: dict[str, Any] = {}


async def _get_or_create_signal_client():
    """Return a cached Temporal SDK client for per-tool result signalling."""
    from temporalio.client import (
        Client as _TClient,
    )  # local import to avoid sandbox issues

    url = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
    namespace = os.getenv(
        "EXECUTION_TEMPORAL_NAMESPACE",
        os.getenv("EXECUTOR_TEMPORAL_NAMESPACE", "default"),
    )
    cache_key = f"{url}:{namespace}"
    if cache_key not in _signal_client_cache:
        _signal_client_cache[cache_key] = await _TClient.connect(
            url, namespace=namespace
        )
    return _signal_client_cache[cache_key]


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

    # Hydrate from registry if runtime is missing (sparse metadata case)
    if agent_id and not resolved.runtime:
        try:
            repo = AgentRegistryRepository()
            full_agent = repo.get_agent_by_id(agent_id)
            if full_agent:
                # Enrich with full agent details
                resolved.runtime = full_agent.runtime
                resolved.agent_name = resolved.agent_name or full_agent.agent_name
                resolved.description = resolved.description or full_agent.description
                resolved.skills = resolved.skills or (full_agent.skills or [])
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

_TEMPORAL_RESULT_MAX_BYTES = int(
    os.getenv("EXECUTOR_TEMPORAL_RESULT_MAX_BYTES", "1048576")
)
_TEMPORAL_RESULT_OUTPUT_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_RESULT_OUTPUT_MAX_CHARS", "200000")
)
_TEMPORAL_RESULT_STRING_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_RESULT_STRING_MAX_CHARS", "100000")
)
_TEMPORAL_RESULT_TOOL_OUTPUT_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_RESULT_TOOL_OUTPUT_MAX_CHARS", "100000")
)
_TEMPORAL_RESULT_LIST_MAX_ITEMS = int(
    os.getenv("EXECUTOR_TEMPORAL_RESULT_LIST_MAX_ITEMS", "25")
)


def _estimate_json_size_bytes(value: Any) -> int:
    return len(json.dumps(value, default=str, ensure_ascii=False).encode("utf-8"))


def _truncate_text(value: str, max_chars: int) -> str:
    if len(value) <= max_chars:
        return value
    truncated_chars = len(value) - max_chars
    return f"{value[:max_chars]}\n...[truncated {truncated_chars} chars]"


def _compact_value_for_temporal(
    value: Any,
    *,
    max_string_chars: int,
    max_list_items: int,
) -> Any:
    if isinstance(value, str):
        return _truncate_text(value, max_string_chars)
    if isinstance(value, list):
        compacted = [
            _compact_value_for_temporal(
                item,
                max_string_chars=max_string_chars,
                max_list_items=max_list_items,
            )
            for item in value[:max_list_items]
        ]
        if len(value) > max_list_items:
            compacted.append(f"...[truncated {len(value) - max_list_items} items]")
        return compacted
    if isinstance(value, dict):
        return {
            key: _compact_value_for_temporal(
                item,
                max_string_chars=max_string_chars,
                max_list_items=max_list_items,
            )
            for key, item in value.items()
        }
    return value


def _compact_output_for_temporal(output: str | None, max_chars: int) -> str | None:
    if not output:
        return output
    try:
        parsed = json.loads(output)
    except Exception:
        return _truncate_text(output, max_chars)

    if not isinstance(parsed, dict):
        return _truncate_text(output, max_chars)

    compacted = dict(parsed)
    for key in ("html_content", "md_content", "content", "text"):
        if isinstance(compacted.get(key), str):
            compacted[key] = _truncate_text(compacted[key], max_chars)

    try:
        return json.dumps(compacted, ensure_ascii=False)
    except Exception:
        return _truncate_text(output, max_chars)


def _compact_metadata_for_temporal(metadata: dict[str, Any]) -> dict[str, Any]:
    compacted = dict(metadata)

    tool_chain_results = compacted.get("tool_chain_results")
    if isinstance(tool_chain_results, list):
        reduced_results = []
        for entry in tool_chain_results[:_TEMPORAL_RESULT_LIST_MAX_ITEMS]:
            if not isinstance(entry, dict):
                reduced_results.append(entry)
                continue
            reduced_entry = {
                "step_id": entry.get("step_id"),
                "tool_name": entry.get("tool_name"),
                "tool_index": entry.get("tool_index"),
                "total_tools": entry.get("total_tools"),
                "tool_status": entry.get("tool_status"),
                "image_url": entry.get("image_url"),
            }
            if isinstance(entry.get("tool_payload"), dict):
                reduced_entry["tool_payload"] = _compact_value_for_temporal(
                    entry["tool_payload"],
                    max_string_chars=_TEMPORAL_RESULT_STRING_MAX_CHARS,
                    max_list_items=min(_TEMPORAL_RESULT_LIST_MAX_ITEMS, 10),
                )
            if isinstance(entry.get("tool_output"), str):
                reduced_entry["tool_output"] = _truncate_text(
                    entry["tool_output"], _TEMPORAL_RESULT_TOOL_OUTPUT_MAX_CHARS
                )
            reduced_results.append(reduced_entry)
        if len(tool_chain_results) > _TEMPORAL_RESULT_LIST_MAX_ITEMS:
            reduced_results.append(
                f"...[truncated {len(tool_chain_results) - _TEMPORAL_RESULT_LIST_MAX_ITEMS} tool results]"
            )
        compacted["tool_chain_results"] = reduced_results

    tool_payload_results = compacted.get("tool_payload_results")
    if isinstance(tool_payload_results, list):
        compacted["tool_payload_results"] = _compact_value_for_temporal(
            tool_payload_results,
            max_string_chars=_TEMPORAL_RESULT_STRING_MAX_CHARS,
            max_list_items=min(_TEMPORAL_RESULT_LIST_MAX_ITEMS, 10),
        )

    tool_raw_results = compacted.get("tool_raw_results")
    if isinstance(tool_raw_results, list):
        compacted["tool_raw_results"] = _compact_value_for_temporal(
            tool_raw_results,
            max_string_chars=_TEMPORAL_RESULT_STRING_MAX_CHARS,
            max_list_items=min(_TEMPORAL_RESULT_LIST_MAX_ITEMS, 10),
        )

    return _compact_value_for_temporal(
        compacted,
        max_string_chars=_TEMPORAL_RESULT_STRING_MAX_CHARS,
        max_list_items=_TEMPORAL_RESULT_LIST_MAX_ITEMS,
    )


def _serialize_step_result_for_temporal(result: StepResult) -> dict[str, Any]:
    payload = result.model_dump(mode="json")
    original_size = _estimate_json_size_bytes(payload)
    if original_size <= _TEMPORAL_RESULT_MAX_BYTES:
        return payload

    compacted = dict(payload)
    compacted["output"] = _compact_output_for_temporal(
        compacted.get("output"), _TEMPORAL_RESULT_OUTPUT_MAX_CHARS
    )

    metadata = compacted.get("metadata")
    if isinstance(metadata, dict):
        compacted["metadata"] = _compact_metadata_for_temporal(metadata)
    else:
        compacted["metadata"] = {}

    compacted_size = _estimate_json_size_bytes(compacted)
    if compacted_size > _TEMPORAL_RESULT_MAX_BYTES:
        compacted["output"] = _compact_output_for_temporal(compacted.get("output"), 8000)
        compacted["metadata"] = {
            "temporal_payload_compacted": True,
            "temporal_original_size_bytes": original_size,
            "agent_name": payload.get("metadata", {}).get("agent_name")
            if isinstance(payload.get("metadata"), dict)
            else None,
            "agent_provider": payload.get("metadata", {}).get("agent_provider")
            if isinstance(payload.get("metadata"), dict)
            else None,
            "model": payload.get("metadata", {}).get("model")
            if isinstance(payload.get("metadata"), dict)
            else None,
            "image_url": payload.get("metadata", {}).get("image_url")
            if isinstance(payload.get("metadata"), dict)
            else None,
        }

    compacted.setdefault("metadata", {})
    if isinstance(compacted["metadata"], dict):
        compacted["metadata"]["temporal_payload_compacted"] = True
        compacted["metadata"]["temporal_original_size_bytes"] = original_size

    logger.warning(
        "Compacted Temporal step result payload for step %s from %s bytes to %s bytes",
        payload.get("step_id"),
        original_size,
        _estimate_json_size_bytes(compacted),
    )
    return compacted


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
    dependency_step_ids: list[str],
    workflow_id: str,
    workflow_run_id: str,
) -> dict[str, Any]:
    """
    Resolve an agent and execute a single step.

    Previous step results are fetched from Temporal workflow storage via
    the get_step_results query handler instead of being passed as activity
    input arguments.  This keeps activity payloads small and always provides
    the latest results.

    Args:
        step_dict: Serialized NormalizedStep as dict
        tenant_id: Tenant ID for config lookup
        execution_id: Execution ID for tracking
        dependency_step_ids: Ordered list of completed step IDs to fetch results for
        workflow_id: Parent workflow ID for querying step results
        workflow_run_id: Parent workflow run ID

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

        # 2. Fetch previous results from Temporal workflow storage via query
        activity.heartbeat(f"📥 {step.name}: Fetching previous step results")
        deserialized_previous: list[StepResult] = []
        if dependency_step_ids:
            try:
                client = await _get_or_create_signal_client()
                handle = client.get_workflow_handle(
                    workflow_id, run_id=workflow_run_id
                )
                all_step_results: dict[str, dict[str, Any]] = await handle.query(
                    "get_step_results"
                )
                # Build ordered list: dependencies first, then remaining
                for dep_id in dependency_step_ids:
                    prev_dict = all_step_results.get(dep_id)
                    if prev_dict:
                        try:
                            deserialized_previous.append(StepResult(**prev_dict))
                        except Exception:
                            pass  # Skip malformed previous results
                activity.logger.info(
                    f"Fetched {len(deserialized_previous)} previous step results "
                    f"from Temporal storage for step {step.step_id}"
                )
            except Exception as e:
                activity.logger.warning(
                    f"Failed to fetch previous results from Temporal for step "
                    f"{step.step_id}: {e}. Proceeding without previous context."
                )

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
                **(
                    {"user_token": step_dict.get("_user_token")}
                    if step_dict.get("_user_token")
                    else {}
                ),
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
        return _serialize_step_result_for_temporal(result)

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
