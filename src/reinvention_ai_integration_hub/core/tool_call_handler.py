"""
Tool call handling for the agentic orchestrator.

Encapsulates tool approval checking, MCP execution, and decision response
building. Extracted from AgenticOrchestrator for SRP.
"""

import json
import logging
import time
from typing import Any

from core.mcp_executor import MCPExecutor
from models.chat_completion import (
    AgenticMetadata,
    AgenticState,
    ChatCompletionResponse,
    ToolCall,
    ToolOption,
)

logger = logging.getLogger(__name__)

# Static human-readable descriptions for known tools
_TOOL_DESCRIPTIONS = {
    "journey.compile": lambda args: f"Create journey: {args.get('name', 'Untitled')}",
    "journey.run": lambda args: f"Run journey: {args.get('journey_id', 'unknown')}",
    "journey.status": lambda args: f"Check status of journey: {args.get('journey_id', 'unknown')}",
    "journey.list": lambda _: "List all available journeys",
    "email.send": lambda args: f"Send email to: {args.get('to', 'unknown')}",
    "email.verify": lambda args: f"Verify email: {args.get('email', 'unknown')}",
    "crm.update": lambda args: f"Update CRM record: {args.get('record_id', 'unknown')}",
    "crm.query": lambda args: f"Query CRM: {args.get('query', 'unknown')}",
}


class ToolCallHandler:
    """Handles tool approval checking, execution, and decision response building."""

    def __init__(
        self,
        mcp_executor: MCPExecutor,
        tools_requiring_approval: list[str],
    ) -> None:
        self._executor = mcp_executor
        self._tools_requiring_approval = tools_requiring_approval

    def get_tools_requiring_approval(
        self, tool_calls: list[ToolCall]
    ) -> list[ToolCall]:
        """Filter tool calls that require user approval."""
        requiring_approval = []
        for tc in tool_calls:
            tool_name = tc.function.get("name", "")
            if tool_name in self._tools_requiring_approval:
                requiring_approval.append(tc)
                continue
            prefix = tool_name.split(".")[0] + ".*"
            if prefix in self._tools_requiring_approval:
                requiring_approval.append(tc)
        return requiring_approval

    async def execute_tools(self, tool_calls: list[ToolCall]) -> list[dict[str, Any]]:
        """Execute tool calls via MCP."""
        results = []
        for tc in tool_calls:
            tool_name = tc.function.get("name", "unknown")
            arguments_str = tc.function.get("arguments", "{}")
            try:
                arguments = (
                    json.loads(arguments_str)
                    if isinstance(arguments_str, str)
                    else arguments_str
                )
            except json.JSONDecodeError:
                arguments = {}

            _tool_start = time.time()
            result = await self._executor.execute(
                tool_name=tool_name, arguments=arguments, tool_call_id=tc.id
            )
            _tool_ms = int((time.time() - _tool_start) * 1000)
            logger.info("[AGENTIC] tool_executed: name=%s duration_ms=%d", tool_name, _tool_ms)
            results.append(result)
        return results

    def create_decision_response(
        self,
        response: ChatCompletionResponse,
        tool_calls: list[ToolCall],
        conversation_id: str | None,
        turn_count: int,
    ) -> ChatCompletionResponse:
        """Create response with pending options for Canvas to display."""
        pending_options = []
        for tc in tool_calls:
            tool_name = tc.function.get("name", "unknown")
            arguments_str = tc.function.get("arguments", "{}")
            try:
                arguments = (
                    json.loads(arguments_str)
                    if isinstance(arguments_str, str)
                    else arguments_str
                )
            except json.JSONDecodeError:
                arguments = {}

            option = ToolOption(
                tool_call_id=tc.id,
                tool_name=tool_name,
                description=generate_tool_description(tool_name, arguments),
                arguments=arguments,
                requires_approval=True,
            )
            pending_options.append(option)

        response.agentic_metadata = AgenticMetadata(
            state=AgenticState.AWAITING_DECISION,
            conversation_id=conversation_id,
            turn_count=turn_count,
            message="Please choose which tool to execute",
            pending_tool_calls=pending_options,
        )
        return response


def generate_tool_description(tool_name: str, arguments: dict[str, Any]) -> str:
    """Generate human-readable description for a tool call."""
    desc_fn = _TOOL_DESCRIPTIONS.get(tool_name)
    if desc_fn:
        return desc_fn(arguments)
    return f"Execute {tool_name}"
