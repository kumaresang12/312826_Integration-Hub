"""
Agentic Orchestrator Service (RIAI-937)
Implements the agentic workflow loop: IH → LiteLLM → MCP → Evaluate → Loop

This is the core orchestration engine that:
1. Calls LLM with available tools
2. Detects tool_calls in response
3. Determines if user decision is needed
4. Executes tools or returns options to Canvas
5. Loops until terminal state (finish_reason: "stop")

Uses the Discovery Conversation System Prompt (Clarification Playbook) to guide
the LLM through structured conversations for workflow/journey creation.
"""

import asyncio
import copy
import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any

from auth.keycloak_mcp_token_service import get_mcp_entra_token
from core.mcp_connector import MCPConnector
from core.mcp_executor import MCPExecutor
from core.skills_loader import get_discovery_system_prompt
from core.tool_call_handler import ToolCallHandler, generate_tool_description
from fastapi import HTTPException
from models.chat_completion import (
    AgenticMetadata,
    AgenticState,
    ChatCompletionChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    ToolCall,
    ToolOption,
)
from models.tenant_config import TenantConfig
from services.agent_registry_service import get_agent_registry_service

logger = logging.getLogger(__name__)

# Retry configuration for transient LLM call failures inside the agentic loop
_LLM_MAX_RETRIES = 3
_LLM_RETRY_DELAY_SECONDS = 2  # Initial delay; doubles each attempt (2s, 4s, 8s)


class AgenticOrchestrator:
    """
    Orchestrates the agentic decision loop.

    Flow:
    1. Receive request from Canvas
    2. Call LiteLLM with user message + available tools
    3. If LLM returns tool_calls:
       a. If tool needs user approval → return options to Canvas
       b. If tool is safe → execute via MCP, append result, loop back
    4. If LLM returns stop → return final answer
    5. Continue until terminal state or max iterations

    This implements the single-endpoint orchestrator pattern (like ChatGPT/Claude)
    where all agentic behavior happens through /v1/chat/completions.
    """

    def __init__(
        self,
        tenant_config: TenantConfig,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        user_token: str | None = None,
    ):
        """
        Initialize the orchestrator.

        Args:
            tenant_config: Tenant configuration with LiteLLM and MCP settings
            transaction_id: Transaction ID for tracking
            product_caller: Product caller identifier
            user_token: Caller JWT from Authorization header. When present and
                MCP token exchange is enabled, it is exchanged to an MCP-ready
                OIDC token for tool invocation.
        """
        self.tenant_config = tenant_config
        self.transaction_id = transaction_id
        self.product_caller = product_caller
        self.user_token = user_token
        self.max_iterations = tenant_config.max_agentic_iterations
        self.tools_requiring_approval = tenant_config.tools_requiring_approval

        # Initialize components
        self.mcp_connector = MCPConnector(
            tenant_config=tenant_config,
            transaction_id=transaction_id,
            product_caller=product_caller,
        )

        # Initialize agent registry service (Raksha's implementation)
        self.agent_registry_service = get_agent_registry_service()

        _mcp_bearer_token = (
            get_mcp_entra_token(user_token) if user_token else None
        )

        # MCP executor — uses LiteLLM proxy URL (where /mcp-rest/tools/call is exposed)
        # api_key intentionally omitted — MCPExecutor resolves via MCP_API_KEY env var
        self.mcp_executor = MCPExecutor(
            litellm_proxy_url=tenant_config.litellm_proxy_url,
            allowed_server_ids=tenant_config.mcp_server_urls,
            mcp_bearer_token=_mcp_bearer_token,
        )

        # Tool call handler (approval checks, execution, decision responses)
        self._tool_handler = ToolCallHandler(
            mcp_executor=self.mcp_executor,
            tools_requiring_approval=self.tools_requiring_approval,
        )

        # Conversation state
        self.conversation_id = None
        self.turn_count = 0

        # MCP tool activity tracking — collected during the agentic loop and
        # surfaced via agentic_metadata so the frontend can visualise tool usage.
        # Controlled by ENABLE_TOOL_ACTIVITY_TRACKING env var (off by default).
        self._track_tool_activity = (
            os.getenv("ENABLE_TOOL_ACTIVITY_TRACKING", "false").lower() == "true"
        )
        self.tool_activity: list[dict] = []

        logger.info(
            f"AgenticOrchestrator initialized - tenant: {tenant_config.tenant_id}, "
            f"max_iterations: {self.max_iterations}"
        )

    async def run(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        """
        Execute the agentic orchestration loop.

        Args:
            request: Chat completion request from Canvas

        Returns:
            ChatCompletionResponse with agentic_metadata
        """
        # Initialize conversation tracking
        self.conversation_id = request.conversation_id or f"conv-{uuid.uuid4().hex[:8]}"
        self.turn_count = 0

        # Check if user selected a tool from previous options
        if request.tool_choice:
            return await self._handle_user_selection(request)

        # Normal flow: start agentic loop
        return await self._agentic_loop(request)

    async def _agentic_loop(
        self, request: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        """
        Main agentic loop: call LLM → check response → execute or return.
        """
        # Work with a mutable copy of messages
        messages = copy.deepcopy(request.messages)

        # Inject discovery system prompt if not already present
        messages = self._ensure_system_prompt(messages)

        iteration = 0

        while iteration < self.max_iterations:
            iteration += 1
            self.turn_count += 1

            logger.info(f"Agentic loop iteration {iteration}/{self.max_iterations}")

            # Build request for LLM
            current_request = ChatCompletionRequest(
                model=request.model,
                messages=messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=False,  # Non-streaming for orchestrator loop
            )

            # Call LLM via MCP connector with transient-only retry
            response = None
            _llm_last_exc: Exception | None = None
            for _llm_attempt in range(1, _LLM_MAX_RETRIES + 1):
                try:
                    response = await self.mcp_connector.chat_completion(current_request)
                    break  # Success — exit retry loop
                except HTTPException as _exc:
                    if _exc.status_code == 503:
                        # Transient: timeout or connection error
                        _llm_last_exc = _exc
                        if _llm_attempt < _LLM_MAX_RETRIES:
                            _wait = _LLM_RETRY_DELAY_SECONDS * (2 ** (_llm_attempt - 1))
                            logger.warning(
                                f"[RETRY][agentic_orchestrator] LLM call timed out "
                                f"(attempt {_llm_attempt}/{_LLM_MAX_RETRIES}), "
                                f"retrying in {_wait}s..."
                            )
                            await asyncio.sleep(_wait)
                        else:
                            logger.error(
                                f"[RETRY][agentic_orchestrator] LLM call failed after "
                                f"{_LLM_MAX_RETRIES} attempts: {_exc.detail}"
                            )
                            return self._create_error_response(_exc.detail)
                    else:
                        # Non-transient (4xx, non-503 5xx) — don't retry
                        logger.error(
                            f"[RETRY][agentic_orchestrator] LLM call failed with "
                            f"HTTP {_exc.status_code} (non-retriable): {_exc.detail}"
                        )
                        return self._create_error_response(str(_exc.detail))
                except Exception as _exc:
                    # Unexpected non-HTTP error — don't retry
                    logger.error(
                        f"LLM call failed for model '{current_request.model}': {_exc}",
                        exc_info=True,
                    )
                    return self._create_error_response(str(_exc))

            if response is None:
                # Safety fallback: all 503 retries exhausted on the last attempt
                return self._create_error_response(str(_llm_last_exc))

            # Check if we have valid response
            if not response.choices:
                logger.warning("No choices in LLM response")
                return self._add_agentic_metadata(response, AgenticState.COMPLETE)

            choice = response.choices[0]
            finish_reason = choice.finish_reason
            assistant_message = choice.message

            logger.info(f"LLM response: finish_reason={finish_reason}")

            # Check for terminal state
            if finish_reason == "stop" or finish_reason is None:
                logger.info(f"Agentic loop complete after {iteration} iterations")
                return self._add_agentic_metadata(response, AgenticState.COMPLETE)

            # Check for tool calls
            if finish_reason == "tool_calls" and assistant_message.tool_calls:
                tool_calls = assistant_message.tool_calls

                tool_summary = [
                    {
                        "name": tc.function.get("name"),
                        "id": tc.id,
                        "arguments_preview": str(tc.function.get("arguments", ""))[
                            :200
                        ],
                    }
                    for tc in tool_calls
                ]
                logger.info(
                    f"LLM requested {len(tool_calls)} tool call(s): "
                    f"{json.dumps(tool_summary, indent=2)}"
                )

                # Check if any tool requires user approval
                tools_needing_approval = self._get_tools_requiring_approval(tool_calls)

                if tools_needing_approval:
                    # Return options to Canvas for user decision
                    logger.info(
                        f"Returning {len(tools_needing_approval)} options to Canvas"
                    )
                    return self._create_decision_response(
                        response=response,
                        tool_calls=tools_needing_approval,
                        all_tool_calls=tool_calls,
                    )

                # All tools are safe to auto-execute
                logger.info("Auto-executing safe tool(s)")
                tool_results = await self._execute_tools(tool_calls)

                for tr in tool_results:
                    content_preview = str(tr.get("content", ""))[:300]
                    logger.info(
                        f"Tool result — call_id: {tr.get('tool_call_id')}, "
                        f"status: {tr.get('status')}, "
                        f"content_preview: {content_preview}"
                    )

                # Collect tool activity when tracking is enabled
                if self._track_tool_activity:
                    for i_tc, tr in enumerate(tool_results):
                        tc_obj = tool_calls[i_tc] if i_tc < len(tool_calls) else None
                        tc_name = (
                            tc_obj.function.get("name", "unknown")
                            if tc_obj
                            else "unknown"
                        )
                        tc_args_raw = (
                            tc_obj.function.get("arguments", "{}") if tc_obj else "{}"
                        )
                        try:
                            tc_args = (
                                json.loads(tc_args_raw)
                                if isinstance(tc_args_raw, str)
                                else tc_args_raw
                            )
                        except json.JSONDecodeError:
                            tc_args = {}
                        raw_content = tr.get("content", "")
                        self.tool_activity.append(
                            {
                                "tool_name": tc_name,
                                "call_id": tr.get("tool_call_id"),
                                "arguments": tc_args,
                                "status": tr.get("status", "unknown"),
                                "content_preview": (
                                    raw_content[:10000] if raw_content else ""
                                ),
                                "content_length": (
                                    len(raw_content) if raw_content else 0
                                ),
                                "iteration": iteration,
                            }
                        )

                # Append assistant message with tool_calls
                messages.append(
                    ChatMessage(
                        role="assistant",
                        content=assistant_message.content,
                        tool_calls=tool_calls,
                    )
                )

                # Append tool results
                for result in tool_results:
                    messages.append(
                        ChatMessage(
                            role="tool",
                            tool_call_id=result["tool_call_id"],
                            content=result["content"],
                        )
                    )

                # Continue loop
                continue

            # Unknown finish_reason, return as-is
            logger.warning(f"Unexpected finish_reason: {finish_reason}")
            return self._add_agentic_metadata(response, AgenticState.COMPLETE)

        # Max iterations reached
        logger.warning(f"Agentic loop reached max iterations ({self.max_iterations})")
        return self._create_max_iterations_response()

    async def _handle_user_selection(
        self, request: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        """
        Handle user's selection from pending options.

        Args:
            request: Request with tool_choice set

        Returns:
            ChatCompletionResponse after executing selected tool
        """
        selected_tool_id = request.tool_choice
        logger.info(f"User selected tool: {selected_tool_id}")

        # Find the selected tool call in the last assistant message
        selected_tool_call = None
        for msg in reversed(request.messages):
            if msg.role == "assistant" and msg.tool_calls:
                for tc in msg.tool_calls:
                    if tc.id == selected_tool_id:
                        selected_tool_call = tc
                        break
                if selected_tool_call:
                    break

        if not selected_tool_call:
            logger.error(f"Selected tool not found: {selected_tool_id}")
            return self._create_error_response(
                f"Invalid tool selection: {selected_tool_id}"
            )

        # Execute the selected tool
        logger.info(
            f"Executing user-selected tool: {selected_tool_call.function.get('name')}"
        )
        results = await self._execute_tools([selected_tool_call])

        # Build new messages with tool result
        messages = copy.deepcopy(request.messages)
        for result in results:
            messages.append(
                ChatMessage(
                    role="tool",
                    tool_call_id=result["tool_call_id"],
                    content=result["content"],
                )
            )

        # Create new request with updated messages
        new_request = ChatCompletionRequest(
            model=request.model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            conversation_id=request.conversation_id,
            agentic_mode=request.agentic_mode,
        )

        # Continue the agentic loop
        return await self._agentic_loop(new_request)

    def _get_tools_requiring_approval(
        self, tool_calls: list[ToolCall]
    ) -> list[ToolCall]:
        """Filter tool calls that require user approval."""
        return self._tool_handler.get_tools_requiring_approval(tool_calls)

    async def _execute_tools(self, tool_calls: list[ToolCall]) -> list[dict[str, Any]]:
        """Execute tool calls via MCP."""
        return await self._tool_handler.execute_tools(tool_calls)

    def _create_decision_response(
        self,
        response: ChatCompletionResponse,
        tool_calls: list[ToolCall],
        all_tool_calls: list[ToolCall],
    ) -> ChatCompletionResponse:
        """Create response with pending options for Canvas to display."""
        return self._tool_handler.create_decision_response(
            response, tool_calls, self.conversation_id, self.turn_count
        )

    def _generate_tool_description(
        self, tool_name: str, arguments: dict[str, Any]
    ) -> str:
        """Generate human-readable description for a tool call."""
        return generate_tool_description(tool_name, arguments)

    def _add_agentic_metadata(
        self, response: ChatCompletionResponse, state: AgenticState
    ) -> ChatCompletionResponse:
        """
        Add agentic metadata to response.
        """
        response.agentic_metadata = AgenticMetadata(
            state=state,
            conversation_id=self.conversation_id,
            turn_count=self.turn_count,
            message=self._get_state_message(state),
            pending_tool_calls=None,
            tool_activity=(
                self.tool_activity
                if self._track_tool_activity and self.tool_activity
                else None
            ),
        )
        return response

    def _create_error_response(self, error_message: str) -> ChatCompletionResponse:
        """
        Create error response.
        """
        return ChatCompletionResponse(
            id=f"chatcmpl-error-{uuid.uuid4().hex[:8]}",
            object="chat.completion",
            created=int(datetime.utcnow().timestamp()),
            model=self.tenant_config.litellm_proxy_url,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(
                        role="assistant", content=f"Error: {error_message}"
                    ),
                    finish_reason="stop",
                )
            ],
            agentic_metadata=AgenticMetadata(
                state=AgenticState.ERROR,
                conversation_id=self.conversation_id,
                turn_count=self.turn_count,
                message=error_message,
            ),
        )

    def _create_max_iterations_response(self) -> ChatCompletionResponse:
        """
        Create response when max iterations reached.
        """
        return ChatCompletionResponse(
            id=f"chatcmpl-max-{uuid.uuid4().hex[:8]}",
            object="chat.completion",
            created=int(datetime.utcnow().timestamp()),
            model=self.tenant_config.litellm_proxy_url,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(
                        role="assistant",
                        content="I've reached the maximum number of steps for this conversation. Please try breaking down your request into smaller tasks.",
                    ),
                    finish_reason="stop",
                )
            ],
            agentic_metadata=AgenticMetadata(
                state=AgenticState.COMPLETE,
                conversation_id=self.conversation_id,
                turn_count=self.turn_count,
                message="Maximum iterations reached",
            ),
        )

    def _get_state_message(self, state: AgenticState) -> str:
        """
        Get human-readable message for agentic state.
        """
        messages = {
            AgenticState.GATHERING: "Gathering information...",
            AgenticState.AWAITING_DECISION: "Waiting for your decision...",
            AgenticState.EXECUTING: "Executing tools...",
            AgenticState.COMPLETE: "Query complete",
            AgenticState.ERROR: "An error occurred while processing your request.",
        }
        return messages.get(state, "Processing...")

    def _ensure_system_prompt(self, messages: list[ChatMessage]) -> list[ChatMessage]:
        """
        Ensure the discovery system prompt is present in the messages.

        If the messages don't have a system prompt, inject the global
        discovery conversation system prompt at the beginning.

        This follows the Clarification Playbook pattern from the Canvas
        Discovery Conversation use case document.

        Args:
            messages: List of chat messages

        Returns:
            Messages with system prompt ensured at the beginning
        """
        # Check if there's already a system message
        has_system_prompt = any(msg.role == "system" for msg in messages)

        if has_system_prompt:
            logger.debug("System prompt already present, skipping injection")
            return messages

        # Get the discovery system prompt (global, not per-tenant)
        system_prompt = get_discovery_system_prompt()

        # Create system message
        system_message = ChatMessage(role="system", content=system_prompt)

        # Prepend system message to the conversation
        logger.info("Injected discovery system prompt into conversation")
        return [system_message] + messages
