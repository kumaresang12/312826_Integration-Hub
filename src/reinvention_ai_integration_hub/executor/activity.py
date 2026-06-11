"""
Activity - Unit of work for step execution.

All steps are executed by calling the resolved A2A agent via the official
a2a-sdk (SendMessageRequest over JSON-RPC streaming).

The agent URL is read from:
    agent.runtime["http_config"]["base_url"]

This field is populated by:
  - LiteLLMAgentSource._adapt_a2a_card()  (AGENT_SOURCE=litellm_a2a, default)
  - agent_registry DB runtime column       (AGENT_SOURCE=registry)

If base_url is absent the step fails immediately with a clear error — there
is no LLM or direct-HTTP fallback.
"""

import logging
import time
from abc import ABC, abstractmethod
from datetime import datetime

from .a2a_step_executor import call_a2a_agent
from .models import ExecutionStatus, StepContext, StepResult

logger = logging.getLogger(__name__)


class Activity(ABC):
    """Abstract base class for activities."""

    name: str

    @abstractmethod
    async def execute(self, context: StepContext) -> StepResult:
        """Execute the activity with the given context."""


class ExecuteStepActivity(Activity):
    """
    Executes a single journey step by calling the matched A2A agent.

    The agent must have been generated and deployed via the ASL agent
    generator service.  Its base URL is carried in the execution payload
    under agent.runtime["http_config"]["base_url"].

    Call flow:
        call_a2a_agent(base_url, step.description)
          → minimal_agent_card(base_url)   (JSONRPC at POST /)
          → RemoteAgentConnection.send_message()
              → ClientFactory(streaming=True).create(card)
              → client.send_message(Message)   (JSON-RPC 2.0 over HTTP)
          → aggregated artifact / status / message text
    """

    name = "execute_step"

    def __init__(self, tenant_config: object | None = None) -> None:
        # Keep optional tenant_config for backwards compatibility with
        # the sequential `StepExecutor` which may instantiate with it.
        self.tenant_config = tenant_config

    async def execute(self, context: StepContext) -> StepResult:
        start_time = time.time()
        started_at = datetime.utcnow()

        step = context.step
        agent = context.agent

        logger.info(
            "[A2A] Executing step: %s (%s) with agent: %s (%s)",
            step.step_id,
            step.name,
            agent.agent_id,
            agent.agent_name,
        )

        try:
            # ── Tier 1: MCP tool execution (when present) ───────────────
            is_tool = (
                getattr(step, "execution_mode", None) == "mcp"
                or (getattr(step, "tool_metadata", None) and step.tool_metadata.get("tool_name"))
                or getattr(agent, "agent_type", None) == "mcp"
            )

            if is_tool:
                # Local import to avoid module-level circular imports
                from core.mcp_executor import MCPExecutor

                tool_name = (
                    step.mcp_tool_name
                    or (step.tool_metadata.get("tool_name") if step.tool_metadata else None)
                )
                if not tool_name:
                    raise ValueError(f"Step {step.step_id} resolved to tool execution but no tool name available")

                tool_args = (step.tool_metadata.get("arguments") if step.tool_metadata else {}) or {}
                tool_call_id = f"{context.execution_id}-{step.step_id}-{int(time.time())}"

                logger.info(
                    "[MCP] Executing MCP tool '%s' for step %s (call_id=%s)",
                    tool_name,
                    step.step_id,
                    tool_call_id,
                )

                mcp = MCPExecutor()
                mcp_result = await mcp.execute(tool_name, tool_args, tool_call_id)

                duration_ms = int((time.time() - start_time) * 1000)
                status = ExecutionStatus.SUCCESS if mcp_result.get("status") == "success" else ExecutionStatus.FAILED

                return StepResult(
                    step_id=step.step_id,
                    status=status,
                    output=mcp_result.get("content"),
                    error=None if status == ExecutionStatus.SUCCESS else str(mcp_result),
                    duration_ms=duration_ms,
                    agent_used=agent.agent_id,
                    metadata={
                        "tool_name": tool_name,
                        "mcp_status": mcp_result.get("status"),
                        "server_id": mcp_result.get("server_id"),
                    },
                    started_at=started_at,
                    completed_at=datetime.utcnow(),
                )

            # ── Tier 2: A2A agent execution ─────────────────────────────

            base_url: str | None = (
                agent.runtime.get("http_config", {}).get("base_url")
                if agent.runtime
                else None
            )
            if not base_url:
                raise ValueError(
                    f"Agent '{agent.agent_id}' has no runtime.http_config.base_url. "
                    "Ensure the agent was built and deployed via the ASL agent generator "
                    "before executing this step."
                )

            timeout: int = (
                int(agent.runtime.get("http_config", {}).get("timeout", 300))
                if agent.runtime
                else 300
            )

            output = await call_a2a_agent(base_url, step.description, timeout=timeout)

            duration_ms = int((time.time() - start_time) * 1000)
            logger.info(
                "[A2A] Step %s completed in %dms (%d chars output)",
                step.step_id,
                duration_ms,
                len(output),
            )

            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.SUCCESS,
                output=output,
                error=None,
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata={
                    "agent_name": agent.agent_name,
                    "agent_provider": agent.provider,
                    "model": f"a2a:{base_url}",
                },
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "[A2A] Step %s failed after %dms: %s",
                step.step_id,
                duration_ms,
                str(e),
                exc_info=True,
            )
            return StepResult(
                step_id=step.step_id,
                status=ExecutionStatus.FAILED,
                output=None,
                error=str(e),
                duration_ms=duration_ms,
                agent_used=agent.agent_id,
                metadata={
                    "agent_name": agent.agent_name,
                    "error_type": type(e).__name__,
                },
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )
