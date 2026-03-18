"""
Temporal Activities for executing journey steps.
"""

import asyncio
import logging
from datetime import timedelta
from typing import Dict, Any, Optional
from temporalio import activity
from temporalio.common import RetryPolicy

logger = logging.getLogger(__name__)


@activity.defn(name="execute_tool")
async def execute_tool_activity(tool_name: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Execute a tool/action activity.
    
    This is a placeholder implementation. In a real system, this would:
    - Call actual tools (HTTP APIs, CLI commands, etc.)
    - Handle tool-specific logic
    - Return results that can be used for conditional branching
    
    Args:
        tool_name: Name/identifier of the tool to execute
        params: Parameters for the tool
        
    Returns:
        Dictionary with execution results (status, output, etc.)
    """
    logger.info(f"Executing tool: {tool_name} with params: {params}")
    
    # Simulate tool execution with a delay
    # In real implementation, this would call actual tools
    await asyncio.sleep(0.5)
    
    # Simulate different outcomes based on tool name
    if "fail" in tool_name.lower() or (params and params.get("fail")):
        return {
            "status": "failed",
            "error": f"Tool {tool_name} failed",
            "output": None
        }
    
    return {
        "status": "success",
        "output": f"Tool {tool_name} executed successfully",
        "data": params or {}
    }


@activity.defn(name="wait_for_human_approval")
async def wait_for_human_approval_activity(
    step_id: str,
    role: str,
    approval_type: str,
    form_schema: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Wait for human approval activity.
    
    In a real implementation, this would:
    - Send approval request to a notification system
    - Wait for human response (via Temporal signal)
    - Return approval decision
    
    For now, this simulates approval after a delay.
    
    Args:
        step_id: ID of the step requiring approval
        role: Role required for approval
        approval_type: Type of approval needed
        form_schema: Optional form schema for approval
        
    Returns:
        Dictionary with approval result (approved, rejected, or timeout)
    """
    logger.info(f"Waiting for human approval: step={step_id}, role={role}, type={approval_type}")
    
    # In real implementation, this would:
    # 1. Send approval request (email, Slack, etc.)
    # 2. Wait for signal from workflow
    # 3. Return approval decision
    
    # For simulation, wait a bit then return approved
    await asyncio.sleep(1.0)
    
    return {
        "status": "approved",
        "decision": "approved",
        "approved_by": f"user-{role}",
        "comment": "Simulated approval"
    }


@activity.defn(name="handle_step_error")
async def handle_step_error_activity(
    step_id: str,
    error_message: str,
    error_step_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle step error activity.
    
    Args:
        step_id: ID of the step that failed
        error_message: Error message
        error_step_id: Optional step ID to transition to
        
    Returns:
        Error handling result
    """
    logger.warning(f"Handling error for step {step_id}: {error_message}")
    
    return {
        "status": "error_handled",
        "step_id": step_id,
        "error": error_message,
        "next_step": error_step_id
    }


# Retry policy for activities
ACTIVITY_RETRY_POLICY = RetryPolicy(
    maximum_attempts=3,
    initial_interval=timedelta(seconds=1.0),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=60.0),
)