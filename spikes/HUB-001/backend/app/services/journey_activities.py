"""
Journey activities for executing compiled manifest steps.
Moved from manifest-schema-compilation; no Kafka here.
"""
import asyncio
import logging
from datetime import timedelta
from typing import Dict, Any, Optional
from temporalio import activity
from temporalio.common import RetryPolicy

logger = logging.getLogger(__name__)

ACTIVITY_RETRY_POLICY = RetryPolicy(
    maximum_attempts=3,
    initial_interval=timedelta(seconds=1.0),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=60.0),
)


@activity.defn(name="execute_tool")
async def execute_tool_activity(
    tool_name: str, params: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Execute a tool/action. Placeholder; in production would call real tools."""
    logger.info(f"Executing tool: {tool_name} with params: {params}")
    await asyncio.sleep(0.5)
    if "fail" in (tool_name or "").lower() or (params and params.get("fail")):
        return {"status": "failed", "error": f"Tool {tool_name} failed", "output": None}
    return {
        "status": "success",
        "output": f"Tool {tool_name} executed successfully",
        "data": params or {},
    }


@activity.defn(name="wait_for_human_approval")
async def wait_for_human_approval_activity(
    step_id: str,
    role: str,
    approval_type: str,
    form_schema: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Placeholder; human approval is handled by workflow signals in practice."""
    logger.info(f"Waiting for human approval: step={step_id}, role={role}, type={approval_type}")
    await asyncio.sleep(1.0)
    return {
        "status": "approved",
        "decision": "approved",
        "approved_by": f"user-{role}",
        "comment": "Simulated approval",
    }


@activity.defn(name="handle_step_error")
async def handle_step_error_activity(
    step_id: str, error_message: str, error_step_id: Optional[str] = None
) -> Dict[str, Any]:
    """Handle step error; can route to an error step."""
    logger.warning(f"Handling error for step {step_id}: {error_message}")
    return {
        "status": "error_handled",
        "step_id": step_id,
        "error": error_message,
        "next_step": error_step_id,
    }
