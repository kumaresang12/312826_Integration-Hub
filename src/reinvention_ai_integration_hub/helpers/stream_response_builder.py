"""
Stream Response Builder
Helper class to format and enrich SSE stream responses with metadata
Formats responses for client consumption - extracts only what client needs
"""

import json
import logging
import os
import re
import time
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from helpers.event_builder import EventBuilder, EventMapper
from helpers.journey_context_tracker import JourneyContextTracker
from helpers.metadata_builder import MetadataBuilder
from utils.control_team_event_emitter import get_event_trace_id  # emit_control_team_event removed — using OTel spans instead
from utils.ih_otel import record_stream_completed, record_token_usage

logger = logging.getLogger(__name__)

_THINKING_SUMMARY_SYSTEM_PROMPT = (
    "You are a UX writing assistant. The user is chatting with an AI assistant "
    "that has an internal reasoning phase before answering. Your job is to "
    "transform the raw internal reasoning into a short, friendly status update "
    "that helps the user understand what the AI considered.\n\n"
    "Rules:\n"
    "- Write 1-3 short sentences in plain English.\n"
    "- Focus on WHAT the AI understood from the user's request and HOW it "
    "decided to respond (e.g., 'Reviewed your request about X and identified "
    "the best approach to Y.').\n"
    "- Never include code, JSON, variable names, function names, or technical "
    "implementation details.\n"
    "- Never mention internal instructions, prompts, or system rules.\n"
    "- Use past tense (e.g., 'Reviewed...', 'Identified...', 'Determined...').\n"
    "- Keep it under 60 words."
)

_THINKING_SUMMARY_FALLBACK = (
    "Reviewed your request and determined the best approach to respond."
)


async def summarize_thinking(
    raw_thinking: str,
    litellm_base_url: str,
    api_key: str = "",
    model: str | None = None,
) -> str:
    """Make a lightweight LLM call to summarize raw thinking into a user-friendly paragraph.

    Args:
        raw_thinking: The raw extended-thinking text to summarize.
        litellm_base_url: Base URL of the LiteLLM proxy.
        api_key: API key for the proxy (optional).
        model: Model to use; defaults to SUMMARIZATION_MODEL env var.

    Returns:
        A short, user-readable summary string.
    """
    try:
        import httpx
    except ImportError:
        logger.warning("[ThinkingSummarizer] httpx not installed, using fallback")
        return _THINKING_SUMMARY_FALLBACK

    model = model or os.getenv("SUMMARIZATION_MODEL", "gpt-4o-mini")

    base_url = litellm_base_url or os.getenv("LITELLM_PROXY_URL", "")
    if not base_url:
        logger.warning("[ThinkingSummarizer] No LiteLLM URL available, using fallback")
        return _THINKING_SUMMARY_FALLBACK

    url = f"{base_url.rstrip('/')}/chat/completions"
    api_key = api_key or os.getenv("MCP_API_KEY", "")

    truncated = raw_thinking[:6000] if len(raw_thinking) > 6000 else raw_thinking

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _THINKING_SUMMARY_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Here is the AI's internal reasoning:\n\n{truncated}",
            },
        ],
        "max_tokens": 150,
        "temperature": 0.2,
        "stream": False,
    }
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            summary = data["choices"][0]["message"]["content"].strip()
            logger.info("[ThinkingSummarizer] Produced %d-char summary", len(summary))
            return summary
    except Exception as exc:
        logger.warning(
            "[ThinkingSummarizer] Summarization failed (%s), using fallback", exc
        )
        return _THINKING_SUMMARY_FALLBACK


class ResponseFormat(Enum):
    """Response format options for client"""

    FULL = "full"  # Full response with all fields
    CONTENT_ONLY = "content"  # Only content field (simplified for client)
    OPENAI_COMPATIBLE = "openai"  # OpenAI-compatible format


@dataclass
class StreamContext:
    """Context for tracking stream state and metadata"""

    tenant_id: str
    transaction_id: str | None = None
    product_caller: str | None = None
    model: str = ""
    chat_id: str | None = None
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    start_time: float = field(default_factory=time.time)
    chunk_index: int = 0
    total_content: str = ""  # Accumulated content for summary

    # Tool call buffering - accumulate until complete
    tool_call_buffer: dict[int, dict[str, Any]] = field(default_factory=dict)
    tool_call_complete: bool = False

    # Journey/Tool result buffering - accumulate content after tool call
    tool_call_happened: bool = False  # Flag to track if a tool call occurred
    journey_content: str = ""  # Accumulated content after tool call (the workflow JSON)
    last_tool_call: list[dict[str, Any]] | None = None  # Store last tool call(s)

    # Custom metadata that can be added by the caller
    custom_metadata: dict[str, Any] = field(default_factory=dict)

    # Line-based SSE batching buffer
    content_line_buffer: str = ""
    thinking_line_buffer: str = ""

    # Anthropic content-block tracking (index -> block type: thinking/text)
    content_block_types: dict[int, str] = field(default_factory=dict)

    # Resolved model name captured from first LLM response chunk
    resolved_model: str = ""

    # Token usage + cost — populated from LiteLLM's final usage chunk / injected header
    usage_prompt_tokens: int = 0
    usage_completion_tokens: int = 0
    usage_total_tokens: int = 0
    usage_cost_usd: float = 0.0

    # Extended thinking summarization (IH_EXTENDED_THINKING_DISPLAY)
    thinking_display_mode: str = "raw"
    raw_thinking_buffer: str = ""
    thinking_complete: bool = False
    thinking_status_emitted: bool = False
    conversation_title_emitted: str | None = None


class StreamResponseBuilder:
    """
    Helper class to build and format SSE stream responses with metadata
    Formats responses for client consumption - extracts only what client needs

    Usage:
        builder = StreamResponseBuilder(
            tenant_id="tenant1",
            transaction_id="txn-123",
            model="gpt-4o",
            response_format=ResponseFormat.CONTENT_ONLY  # Simplified for client
        )

        async for chunk in builder.wrap_stream(raw_stream):
            yield chunk
    """

    def __init__(
        self,
        tenant_id: str,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        model: str = "",
        chat_id: str | None = None,
        custom_metadata: dict[str, Any] | None = None,
        response_format: ResponseFormat = ResponseFormat.CONTENT_ONLY,
        enable_journey_context_tracking: bool = True,
        conversation_messages: list[dict[str, Any]] | None = None,
    ):
        """
        Initialize the stream response builder

        Args:
            tenant_id: Tenant identifier
            transaction_id: Transaction ID for tracking
            product_caller: Product caller identifier
            model: Model name being used
            chat_id: Chat ID from client for tracking
            custom_metadata: Additional custom metadata to include
            response_format: How to format the response for client
            enable_journey_context_tracking: Enable journey building context events
            conversation_messages: Conversation history for stateless step tracking
        """
        effective_custom_metadata = dict(custom_metadata or {})
        if not effective_custom_metadata.get("trace_id"):
            seeded_trace_id = get_event_trace_id()
            if seeded_trace_id:
                effective_custom_metadata["trace_id"] = seeded_trace_id

        self.context = StreamContext(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            model=model,
            chat_id=chat_id,
            custom_metadata=effective_custom_metadata,
            thinking_display_mode=os.getenv("IH_EXTENDED_THINKING_DISPLAY", "raw")
            .strip()
            .lower(),
        )
        self.response_format = response_format

        # Store conversation messages for stateless step tracking
        self.conversation_messages = conversation_messages or []

        # Initialize journey context tracker
        self.journey_tracker = (
            JourneyContextTracker() if enable_journey_context_tracking else None
        )

    def add_custom_metadata(self, key: str, value: Any) -> None:
        """Add custom metadata that will be included in all events"""
        self.context.custom_metadata[key] = value

    def get_resolved_model(self) -> str:
        """Return the actual model name resolved from LLM response chunks.

        Falls back to the model passed at construction time if no chunk
        has been processed yet.
        """
        return self.context.resolved_model or self.context.model

    def _build_base_metadata(self) -> dict[str, Any]:
        """Build base metadata object included in all events"""
        return MetadataBuilder.create_base_metadata(
            tenant_id=self.context.tenant_id,
            transaction_id=self.context.transaction_id,
            product_caller=self.context.product_caller,
            model=self.context.model,
            session_id=self.context.session_id,
            **self.context.custom_metadata,
        )

    def _build_chunk_metadata(self) -> dict[str, Any]:
        """Build metadata object for content chunks"""
        return MetadataBuilder.create_streaming_metadata(
            tenant_id=self.context.tenant_id,
            transaction_id=self.context.transaction_id,
            product_caller=self.context.product_caller,
            model=self.context.model,
            session_id=self.context.session_id,
            chunk_index=self.context.chunk_index,
            start_time=self.context.start_time,
            **self.context.custom_metadata,
        )

    def build_stream_start_event(self) -> str:
        """Build the initial stream_start event using EventBuilder for lifecycle consistency"""
        event = EventBuilder.create_stream_start_event(
            tenant_id=self.context.tenant_id,
            transaction_id=self.context.transaction_id,
            product_caller=self.context.product_caller,
            session_id=self.context.session_id,
            model=self.context.model,
            chat_id=self.context.chat_id,
            timestamp=self.context.start_time,
            **self.context.custom_metadata,
        )
        # emit_control_team_event(event)  # Kafka event removed — OTel auto-instruments HTTP span
        return self.format_sse_event(event)

    def build_stream_end_event(self) -> str:
        """Build the final stream_end event with summary, task info and journey flags"""
        # Intelligently determine task type and response source
        is_journey = self.context.tool_call_happened
        task_type = EventMapper.determine_task_type(
            tool_call_happened=is_journey,
            execution_happened=False,  # This is set by ExecutionOrchestrator
        )
        task_response = EventMapper.determine_task_response(
            tool_call_happened=is_journey, execution_happened=False
        )

        # Build tool details if MCP
        tool_details = None
        if is_journey and self.context.last_tool_call:
            tool_details = {
                "tool_name": (
                    self.context.last_tool_call[0]["function"]["name"]
                    if self.context.last_tool_call
                    else None
                ),
                "tool_id": (
                    self.context.last_tool_call[0].get("id")
                    if self.context.last_tool_call
                    else None
                ),
                "tool_calls": self.context.last_tool_call,
            }

        # Use EventBuilder for consistent structure
        event = EventBuilder.create_stream_end_event(
            tenant_id=self.context.tenant_id,
            transaction_id=self.context.transaction_id,
            product_caller=self.context.product_caller,
            session_id=self.context.session_id,
            is_task_complete=True,
            task_name=task_type,
            task_response=task_response,
            tool_details=tool_details,
            total_chunks=self.context.chunk_index,
            total_time_ms=int((time.time() - self.context.start_time) * 1000),
            total_characters=len(self.context.total_content),
            **self.context.custom_metadata,
        )
        # emit_control_team_event(event)  # Kafka event removed — OTel span emitted below
        _latency_ms = int((time.time() - self.context.start_time) * 1000)
        record_stream_completed(
            latency_ms=_latency_ms,
            total_chunks=self.context.chunk_index,
            total_characters=len(self.context.total_content),
            task_name=task_type,
            model=self.context.model,
        )
        if self.context.usage_total_tokens:
            try:
                record_token_usage(
                    purpose="answer_generation",
                    model=self.get_resolved_model() or self.context.model,
                    prompt_tokens=self.context.usage_prompt_tokens,
                    completion_tokens=self.context.usage_completion_tokens,
                    total_tokens=self.context.usage_total_tokens,
                    cost_usd=self.context.usage_cost_usd,
                    latency_ms=_latency_ms,
                    tenant_id=self.context.tenant_id,
                    user_id="",
                )
            except Exception:
                pass
        return self.format_sse_event(event)

    def build_journey_detected_event(self) -> str:
        """
        Build a lightweight event when journey/tool call is detected
        Client uses this to know content from here is journey data
        """
        event = {
            "type": "journey_start",
            "is_journey": True,
            "tool_call": self.context.last_tool_call,
            "tool_name": (
                self.context.last_tool_call[0]["function"]["name"]
                if self.context.last_tool_call
                else None
            ),
            "metadata": MetadataBuilder(
                tenant_id=self.context.tenant_id, session_id=self.context.session_id
            )
            .with_field("timestamp", time.time())
            .build(),
        }
        return self.format_sse_event(event)

    def get_full_content(self) -> str:
        """Get the full accumulated content from the stream"""
        return self.context.total_content

    def build_conversation_title_event(self, content: str | None = None) -> str | None:
        """Build a conversation_title SSE event from hidden LLM metadata."""
        content_to_scan = content if content is not None else self.context.total_content
        if not content_to_scan:
            return None

        from services.form_metadata_extractor import FormMetadataExtractor

        title_block = self._extract_conversation_title_block_for_log(content_to_scan)
        if title_block:
            logger.info(
                "[TITLE_DEBUG] ConversationTitle metadata block found: %s",
                title_block,
            )

        try:
            title_event = FormMetadataExtractor().extract_conversation_title(
                content_to_scan
            )
        except Exception as exc:  # noqa: BLE001 - metadata must never break stream
            logger.warning(
                "[TITLE_DEBUG] ConversationTitle extraction failed: %s",
                exc,
                exc_info=True,
            )
            return None
        if not title_event:
            logger.info(
                "[TITLE_DEBUG] No ConversationTitle extracted from response "
                "(content_len=%d, contains_marker=%s)",
                len(content_to_scan),
                "ConversationTitle" in content_to_scan,
            )
            return None

        title = title_event.get("title")
        if not title or self.context.conversation_title_emitted == title:
            return None

        self.context.conversation_title_emitted = title
        logger.info("Emitted conversation_title event: %s", title)
        return self.format_sse_event(title_event)

    @staticmethod
    def _extract_conversation_title_block_for_log(content: str) -> str | None:
        """Return a compact ConversationTitle metadata block for diagnostics."""
        json_block_match = re.search(
            r"```\s*json\s*\n?([\s\S]*?ConversationTitle[\s\S]*?)```",
            content,
            re.IGNORECASE,
        )
        if json_block_match:
            return json_block_match.group(0).strip()[:800]

        inline_match = re.search(
            r'\{"metadata"\s*:\s*\{"fields"\s*:\s*\[[\s\S]{0,800}?'
            r'"ConversationTitle"[\s\S]{0,800}?\]\s*\}\s*\}',
            content,
            re.IGNORECASE,
        )
        if inline_match:
            return inline_match.group(0).strip()[:800]

        xml_match = re.search(
            r"<metadata[\s\S]{0,800}?ConversationTitle[\s\S]{0,800}?</metadata>",
            content,
            re.IGNORECASE,
        )
        if xml_match:
            return xml_match.group(0).strip()[:800]

        if "ConversationTitle" in content:
            idx = content.find("ConversationTitle")
            return content[max(0, idx - 120) : idx + 240].strip()

        return None

    def get_pending_thinking_summary(self) -> str | None:
        """Return buffered raw thinking text if it is ready for summarization.

        Returns the raw text exactly once (clears the buffer), or None if
        summarization is not needed or thinking has not completed yet.
        """
        if (
            self.context.thinking_display_mode == "summarized"
            and self.context.thinking_complete
            and self.context.raw_thinking_buffer
        ):
            text = self.context.raw_thinking_buffer
            self.context.raw_thinking_buffer = ""
            return text
        return None

    def get_journey_content(self) -> str:
        """Get the accumulated journey/workflow content"""
        return self.context.journey_content

    def has_journey(self) -> bool:
        """Check if a journey/workflow was generated"""
        return self.context.tool_call_happened and len(self.context.journey_content) > 0

    def has_journey_approach_cta(self) -> bool:
        """
        Check if the streamed response contains the Journey Approach CTA
        (MethodOne / Custom BUTTON_GROUP shown at Stage 3).

        Used by the service layer to trigger the proactive proven_journey_preview
        MCP call immediately after Stage 3 streaming completes.
        """
        content = self.context.total_content
        return "JourneyApproach" in content and "BUTTON_GROUP" in content

    def build_error_event(self, error: str) -> str:
        """Build an error event"""
        event = {
            "type": "stream_error",
            "error": error,
            "tenant_id": self.context.tenant_id,
            "transaction_id": self.context.transaction_id,
            "session_id": self.context.session_id,
            "timestamp": time.time(),
        }
        return self.format_sse_event(event)

    def _extract_content_from_chunk(self, data: dict[str, Any]) -> str | None:
        """
        Extract content from LLM response chunk

        Handles both streaming (delta.content) and non-streaming (message.content) formats

        Args:
            data: The parsed JSON chunk data

        Returns:
            The extracted content string or None
        """
        # Try streaming format: choices[0].delta.content
        try:
            choices = data.get("choices", [])
            if choices:
                delta = choices[0].get("delta", {})
                if "content" in delta:
                    return delta["content"]

                # Non-streaming format: choices[0].message.content
                message = choices[0].get("message", {})
                if "content" in message:
                    return message["content"]
        except (IndexError, KeyError, TypeError):
            pass

        # Direct content field
        if "content" in data:
            return data["content"]

        return None

    def _extract_block_content_from_chunk(
        self, data: dict[str, Any]
    ) -> dict[str, str] | None:
        """
        Extract stream content from Anthropic-style content blocks.

        Returns:
            {"type": "reasoning_content"|"content", "content": "..."} when a renderable
            delta exists, otherwise None.
        """
        import logging

        logger = logging.getLogger(__name__)

        event_type = data.get("type")

        if event_type == "content_block_start":
            idx = data.get("index")
            block = data.get("content_block", {})
            block_type = block.get("type")
            if isinstance(idx, int) and block_type in {"thinking", "text"}:
                self.context.content_block_types[idx] = block_type
                logger.debug(
                    f"[StreamBlock] content_block_start: idx={idx}, type={block_type}"
                )
            return None

        if event_type == "content_block_stop":
            idx = data.get("index")
            if isinstance(idx, int):
                block_type = self.context.content_block_types.pop(idx, None)
                logger.debug(
                    f"[StreamBlock] content_block_stop: idx={idx}, was_type={block_type}"
                )
            return None

        if event_type != "content_block_delta":
            return None

        idx = data.get("index")
        delta = data.get("delta", {})
        delta_type = delta.get("type")
        block_type = (
            self.context.content_block_types.get(idx) if isinstance(idx, int) else None
        )

        # Thinking chunks (show in separate UI channel)
        if delta_type == "thinking_delta" or block_type == "thinking":
            thinking_text = delta.get("thinking")
            if thinking_text:
                logger.debug(
                    f"[StreamBlock] Emitting thinking chunk: {len(thinking_text)} chars"
                )
                return {"type": "reasoning_content", "content": thinking_text}
            return None

        # signature_delta carries encrypted verifier, not user-renderable text
        if delta_type == "signature_delta":
            return None

        # Final answer chunks
        if delta_type == "text_delta" or block_type == "text":
            text = delta.get("text")
            if text:
                logger.debug(f"[StreamBlock] Emitting text chunk: {len(text)} chars")
                return {"type": "content", "content": text}

        return None

    def _extract_openai_compat_thinking(
        self, data: dict[str, Any]
    ) -> dict[str, str] | None:
        """
        Extract thinking content from LiteLLM's OpenAI-compatible translation.

        When using Claude extended thinking through LiteLLM proxy, the proxy
        translates Anthropic-native content_block_delta events into OpenAI-compat
        streaming format. Thinking blocks appear in:
          - choices[0].delta.thinking          (primary translation path)
          - choices[0].delta.provider_specific_fields.thinking_blocks (fallback)

        Returns {"type": "reasoning_content", "content": "..."} when found, else None.
        """
        import logging

        _log = logging.getLogger(__name__)
        try:
            choices = data.get("choices", [])
            if not choices:
                return None
            delta = choices[0].get("delta", {})

            # Primary: delta.reasoning_content — LiteLLM's translation of
            # Anthropic thinking blocks through Bedrock cross-region inference
            thinking_text = delta.get("reasoning_content")
            if thinking_text and isinstance(thinking_text, str):
                _log.debug(
                    "[OpenAICompatThinking] Found thinking in delta.reasoning_content (%d chars)",
                    len(thinking_text),
                )
                return {"type": "reasoning_content", "content": thinking_text}

            # Fallback: delta.thinking (direct Anthropic API path)
            thinking_text = delta.get("thinking")
            if thinking_text and isinstance(thinking_text, str):
                _log.debug(
                    "[OpenAICompatThinking] Found thinking in delta.thinking (%d chars)",
                    len(thinking_text),
                )
                return {"type": "reasoning_content", "content": thinking_text}

        except (IndexError, KeyError, TypeError):
            pass
        return None

    def _extract_tool_calls(self, data: dict[str, Any]) -> list[dict] | None:
        """Extract tool calls from LLM response if present (streaming chunks)"""
        try:
            choices = data.get("choices", [])
            if choices:
                # Try streaming format: delta.tool_calls
                delta = choices[0].get("delta", {})
                if delta.get("tool_calls"):
                    return delta["tool_calls"]

                # Try non-streaming format: message.tool_calls
                message = choices[0].get("message", {})
                if message.get("tool_calls"):
                    return message["tool_calls"]
        except (IndexError, KeyError, TypeError):
            pass
        return None

    def _accumulate_tool_call(self, tool_call_chunk: dict) -> None:
        """
        Accumulate tool call chunks into buffer

        Streaming tool calls come as:
        {"function": {"name": "func_name"}, "type": "function", "index": 0, "id": "call_xxx"}  # First chunk
        {"function": {"arguments": "{\""}, "type": "function", "index": 0}  # Subsequent chunks
        {"function": {"arguments": "query"}, "type": "function", "index": 0}
        {"function": {"arguments": "\": \""}, "type": "function", "index": 0}
        ...
        """
        index = tool_call_chunk.get("index", 0)

        if index not in self.context.tool_call_buffer:
            # Initialize new tool call
            self.context.tool_call_buffer[index] = {
                "id": tool_call_chunk.get("id", ""),
                "type": tool_call_chunk.get("type", "function"),
                "function": {"name": "", "arguments": ""},
            }

        # Get the buffered tool call
        buffered = self.context.tool_call_buffer[index]
        func_chunk = tool_call_chunk.get("function", {})

        # Accumulate function name (usually comes in first chunk)
        if func_chunk.get("name"):
            buffered["function"]["name"] = func_chunk["name"]

        # Accumulate function arguments (comes in multiple chunks)
        if "arguments" in func_chunk:
            buffered["function"]["arguments"] += func_chunk["arguments"]

        # Update id if present
        if tool_call_chunk.get("id"):
            buffered["id"] = tool_call_chunk["id"]

    def _get_complete_tool_calls(self) -> list[dict] | None:
        """Get the accumulated complete tool calls"""
        if not self.context.tool_call_buffer:
            return None

        # Return sorted by index
        complete_calls = [
            self.context.tool_call_buffer[idx]
            for idx in sorted(self.context.tool_call_buffer.keys())
        ]
        return complete_calls

    def _clear_tool_call_buffer(self) -> None:
        """Clear the tool call buffer after emitting"""
        self.context.tool_call_buffer = {}
        self.context.tool_call_complete = False

    def _extract_mcp_tool_results(self, data: dict[str, Any]) -> dict | None:
        """Extract MCP tool results from provider_specific_fields"""
        try:
            choices = data.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                provider_fields = message.get("provider_specific_fields", {})
                if provider_fields:
                    return {
                        "mcp_list_tools": provider_fields.get("mcp_list_tools"),
                        "mcp_tool_calls": provider_fields.get("mcp_tool_calls"),
                        "mcp_call_results": provider_fields.get("mcp_call_results"),
                    }
        except (IndexError, KeyError, TypeError):
            pass
        return None

    def _extract_finish_reason(self, data: dict[str, Any]) -> str | None:
        """Extract finish reason from LLM response"""
        try:
            choices = data.get("choices", [])
            if choices:
                return choices[0].get("finish_reason")
        except (IndexError, KeyError, TypeError):
            pass
        return None

    def format_for_client(self, data: dict[str, Any]) -> dict[str, Any] | str | None:
        """
        Format the LLM response for client consumption

        Transforms verbose LLM response to simplified client format:

        Input (full LLM response):
        {
            "id": "chatcmpl-xxx",
            "object": "chat.completion",
            "choices": [{
                "message": {"role": "assistant", "content": "Hello..."},
                "finish_reason": "stop"
            }],
            "usage": {...}
        }

        Output (simplified for client):
        {
            "type": "content",
            "content": "Hello...",
            "finish_reason": "stop",
            "_metadata": {...}
        }

        Args:
            data: The full LLM response data

        Returns:
            Formatted response for client
        """
        # Capture the actual model name from the first LLM response chunk
        if not self.context.resolved_model and data.get("model"):
            self.context.resolved_model = data["model"]

        # Token usage — from LiteLLM's final usage chunk (stream_options.include_usage)
        usage = data.get("usage")
        if usage and isinstance(usage, dict):
            self.context.usage_prompt_tokens = usage.get("prompt_tokens") or 0
            self.context.usage_completion_tokens = usage.get("completion_tokens") or 0
            self.context.usage_total_tokens = usage.get("total_tokens") or 0
        # Cost — from the injected __litellm_cost synthetic event (captured from
        # the x-litellm-response-cost header by mcp_connector before [DONE]).
        # This works for all models including router models like 'auto'.
        if self.context.usage_cost_usd == 0.0:
            _chunk_cost = data.get("__litellm_cost") or data.get("_response_cost")
            if _chunk_cost is not None:
                try:
                    self.context.usage_cost_usd = float(_chunk_cost)
                except (TypeError, ValueError):
                    pass

        block_chunk = self._extract_block_content_from_chunk(data)

        # ── Fallback: LiteLLM proxy translates Anthropic thinking to OpenAI-compat
        # format and exposes it as choices[0].delta.thinking rather than emitting
        # native content_block_delta events. Check that path if native blocks missed.
        if block_chunk is None:
            block_chunk = self._extract_openai_compat_thinking(data)

        if block_chunk:
            content_type = block_chunk["type"]
            content_text = block_chunk["content"]

            # ── Summarized thinking mode: buffer raw thinking instead of emitting
            if (
                self.context.thinking_display_mode == "summarized"
                and content_type == "reasoning_content"
            ):
                self.context.raw_thinking_buffer += content_text

                # LiteLLM sends BOTH reasoning_content AND content keys in the
                # same delta. During thinking, content is typically None/"".
                # On the transition chunk, content may have real text.  Detect
                # that here so thinking_complete fires on the same iteration.
                if not self.context.thinking_complete:
                    _co = self._extract_content_from_chunk(data)
                    _tc = self._extract_tool_calls(data)
                    _fr = self._extract_finish_reason(data)
                    if _co or _tc or _fr:
                        self.context.thinking_complete = True

                if not self.context.thinking_status_emitted:
                    self.context.thinking_status_emitted = True
                    self.context.chunk_index += 1
                    return {
                        "type": "thinking_status",
                        "content": "Analyzing your request...",
                        "metadata": self._build_chunk_metadata(),
                    }
                return None

            if content_type == "content":
                self.context.total_content += content_text
                if self.context.tool_call_happened:
                    self.context.journey_content += content_text
                if self.journey_tracker:
                    self._last_content_chunk = content_text
                # Mark thinking complete when first content arrives after buffered thinking
                if (
                    self.context.thinking_display_mode == "summarized"
                    and self.context.raw_thinking_buffer
                    and not self.context.thinking_complete
                ):
                    self.context.thinking_complete = True

            formatted = {
                "type": content_type,
                "content": content_text,
                "metadata": self._build_chunk_metadata(),
            }
            self.context.chunk_index += 1
            return formatted

        content = self._extract_content_from_chunk(data)
        finish_reason = self._extract_finish_reason(data)
        tool_calls = self._extract_tool_calls(data)

        # Mark thinking complete when ANY non-thinking data arrives after
        # buffered thinking.  Thinking always comes first; once we see
        # content, tool_calls, or a finish_reason the thinking phase is over.
        # NOTE: use `content is not None` (not truthiness) because LiteLLM
        # often sends delta.content="" as the first post-thinking chunk.
        if (
            self.context.thinking_display_mode == "summarized"
            and self.context.raw_thinking_buffer
            and not self.context.thinking_complete
            and (content is not None or tool_calls or finish_reason)
        ):
            self.context.thinking_complete = True

        # Accumulate content for summary
        if content:
            self.context.total_content += content

        if self.response_format == ResponseFormat.FULL:
            # Return full response with metadata added
            data["metadata"] = self._build_chunk_metadata()
            self.context.chunk_index += 1
            return data

        if self.response_format == ResponseFormat.OPENAI_COMPATIBLE:
            # Keep OpenAI format but add metadata
            data["metadata"] = self._build_chunk_metadata()
            self.context.chunk_index += 1
            return data

        # CONTENT_ONLY (default)
        # Extract MCP tool results if present
        mcp_results = self._extract_mcp_tool_results(data)

        # Handle tool call chunks - buffer silently (no tool_call event emitted)
        if tool_calls:
            # Accumulate tool call chunks
            for tc in tool_calls:
                self._accumulate_tool_call(tc)

            # Check if tool call is complete (finish_reason = "tool_calls")
            if finish_reason == "tool_calls":
                self.context.tool_call_complete = True
                complete_tool_calls = self._get_complete_tool_calls()
                self._clear_tool_call_buffer()

                # Mark that tool call happened
                self.context.tool_call_happened = True
                self.context.last_tool_call = complete_tool_calls

                # Emit journey_start event - client knows to start buffering for JSON
                return self.build_journey_detected_event()

            # Buffer silently - no event emitted for partial tool calls
            return None

        # If we have buffered tool calls and content is starting
        if self.context.tool_call_buffer and content is not None:
            complete_tool_calls = self._get_complete_tool_calls()
            self._clear_tool_call_buffer()

            # Mark tool call happened, store for journey event
            self.context.tool_call_happened = True
            self.context.last_tool_call = complete_tool_calls

            # Buffer content for journey AND emit content event
            self.context.journey_content += content

            formatted = {
                "type": "content",
                "content": content,
                "_metadata": self._build_chunk_metadata(),
            }
            self.context.chunk_index += 1
            return formatted

        # Handle MCP results
        if mcp_results and any(mcp_results.values()):
            formatted = {
                "type": "mcp_result",
                "mcp_data": {k: v for k, v in mcp_results.items() if v is not None},
                "metadata": self._build_chunk_metadata(),
            }
            if content:
                formatted["content"] = content
                # Buffer for journey if tool call happened
                if self.context.tool_call_happened:
                    self.context.journey_content += content
            self.context.chunk_index += 1
            return formatted

        if content is not None:
            # Regular content event - ALWAYS stream for chat UI
            formatted = {
                "type": "content",
                "content": content,
                "metadata": self._build_chunk_metadata(),
            }

            # If tool call happened, ALSO buffer content for journey event
            if self.context.tool_call_happened:
                self.context.journey_content += content

            # Include finish_reason if present
            if finish_reason:
                formatted["finish_reason"] = finish_reason

            self.context.chunk_index += 1

            # ✅ Track journey building context (metadata fields, workflow phases)
            # This will be returned as a separate event by wrap_stream_with_context_tracking
            if self.journey_tracker:
                self._last_content_chunk = content

            return formatted
        # Skip chunks with no content and no tool calls
        return None

    def enrich_chunk(self, data: dict[str, Any]) -> dict[str, Any] | str | None:
        """
        Enrich a chunk with metadata and format for client

        Args:
            data: The parsed JSON chunk data

        Returns:
            Formatted and enriched data for client
        """
        return self.format_for_client(data)

    async def wrap_stream_with_context_tracking(
        self,
        raw_stream: AsyncIterator[str],
        litellm_base_url: str = "",
        litellm_api_key: str = "",
    ) -> AsyncIterator[str]:
        """
        Wrap a raw SSE stream and inject journey building context events

        This method:
        1. Emits journey context event at START (based on conversation history)
        2. Parses each SSE chunk
        3. Formats it with format_for_client()
        4. Accumulates LLM response content
        5. At END, checks if LLM moved to a new step and emits updated event

        Args:
            raw_stream: Raw SSE stream from LLM
            litellm_base_url: LiteLLM proxy URL for thinking summarization
            litellm_api_key: API key for the proxy

        Yields:
            Formatted SSE events including journey context events
        """
        # Yield stream start
        yield self.build_stream_start_event()

        # ✅ Emit journey context event at START (stateless - based on conversation history)
        initial_step = None
        if self.journey_tracker:
            context_event = JourneyContextTracker.get_current_step_from_conversation(
                self.conversation_messages
            )
            if context_event:
                initial_step = context_event.get("current_step")
                logger.info(
                    f"Emitting journey context at start: Step {context_event.get('current_step')} - "
                    f"{context_event.get('step_name')}"
                )
                yield self.format_sse_event(context_event)

        # ✅ Accumulate LLM response to detect step changes
        accumulated_content = ""

        try:
            async for chunk in raw_stream:
                if not chunk or chunk.strip() == "":
                    continue

                # Parse SSE format
                if chunk.startswith("data: "):
                    data_str = chunk[6:].strip()

                    if data_str == "[DONE]":
                        continue

                    try:
                        data = json.loads(data_str)

                        # Format chunk for client
                        formatted = self.format_for_client(data)

                        # Inject thinking summary as soon as thinking phase
                        # completes (may happen on a chunk where formatted is
                        # None, e.g. partial tool-call buffering).
                        _pending = self.get_pending_thinking_summary()
                        if _pending and litellm_base_url:
                            _summary = await summarize_thinking(
                                _pending,
                                litellm_base_url=litellm_base_url,
                                api_key=litellm_api_key,
                            )
                            yield self.format_sse_event(
                                {
                                    "type": "reasoning_content",
                                    "content": _summary,
                                }
                            )

                        if formatted:
                            # ✅ Accumulate content for step detection
                            if formatted.get("type") == "content" and formatted.get(
                                "content"
                            ):
                                accumulated_content += formatted.get("content", "")

                            # Yield line-buffered content events
                            for sse_event in self.buffer_content_event(formatted):
                                yield sse_event

                            # ✅ Stop journey tracking if workflow generation complete
                            if (
                                formatted.get("type")
                                == "workflow_step_generation_complete"
                            ):
                                self.journey_tracker = None  # Stop tracking
                                logger.info(
                                    "Journey context tracking stopped (workflow generation complete)"
                                )

                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse SSE chunk: {data_str[:100]}")
                        continue

        finally:
            # Safety net: force-complete thinking if stream ended with buffered thinking
            if (
                self.context.thinking_display_mode == "summarized"
                and self.context.raw_thinking_buffer
                and not self.context.thinking_complete
            ):
                self.context.thinking_complete = True

            _pending_final = self.get_pending_thinking_summary()
            if _pending_final and litellm_base_url:
                _summary_final = await summarize_thinking(
                    _pending_final,
                    litellm_base_url=litellm_base_url,
                    api_key=litellm_api_key,
                )
                yield self.format_sse_event(
                    {
                        "type": "reasoning_content",
                        "content": _summary_final,
                    }
                )

            # Flush any remaining buffered content
            _flush_events = self.flush_content_buffer()
            for _flush_event in _flush_events:
                yield _flush_event

            # ✅ At stream end, check if LLM moved to a new step
            if self.journey_tracker and accumulated_content:
                final_step_event = JourneyContextTracker._find_latest_step_in_text(
                    accumulated_content
                )
                if final_step_event:
                    final_step_num = final_step_event.get("step_num")
                    # Only emit if step changed from initial
                    if final_step_num and final_step_num != initial_step:
                        updated_event = {
                            "type": "journey_building_context",
                            "current_step": final_step_num,
                            "step_name": final_step_event.get("step_name"),
                            "step_full_name": f"Step {final_step_num}: {final_step_event.get('step_name')}",
                        }
                        # Add description if available
                        if final_step_event.get("step_description"):
                            updated_event["step_description"] = final_step_event.get(
                                "step_description"
                            )

                        logger.info(
                            f"LLM moved to new step - emitting updated context: Step {final_step_num} - "
                            f"{final_step_event.get('step_name')}"
                        )
                        yield self.format_sse_event(updated_event)

            # ── Extract and emit CONVERSATION_TITLE if present in accumulated content ──
            if accumulated_content:
                from services.form_metadata_extractor import FormMetadataExtractor
                _title_extractor = FormMetadataExtractor()
                # Debug: check if ConversationTitle text exists anywhere in the response
                _has_title_text = "ConversationTitle" in accumulated_content
                logger.info(
                    f"[TITLE_DEBUG] accumulated_content length={len(accumulated_content)}, "
                    f"contains 'ConversationTitle'={_has_title_text}"
                )
                if _has_title_text:
                    # Log the surrounding context for debugging
                    _idx = accumulated_content.find("ConversationTitle")
                    _snippet = accumulated_content[max(0, _idx-50):_idx+100]
                    logger.info(f"[TITLE_DEBUG] snippet around ConversationTitle: {_snippet!r}")
                conversation_title_event = _title_extractor.extract_conversation_title(accumulated_content)
                if conversation_title_event:
                    yield self.format_sse_event(conversation_title_event)
                    logger.info(
                        f"Emitted conversation_title event: {conversation_title_event.get('title')}"
                    )
                else:
                    logger.warning("[TITLE_DEBUG] No ConversationTitle extracted from LLM response")

            # Yield stream end
            yield self.build_stream_end_event()

    # Maximum characters to buffer before flushing even without a newline
    _LINE_BUFFER_MAX_CHARS = 200

    def buffer_content_event(self, formatted: dict[str, Any]) -> list[str]:
        """
        Buffer content events and flush on line boundaries or size cap.
        Non-content events pass through immediately.

        Returns:
            List of SSE event strings to yield (may be empty if still buffering)
        """
        event_type = formatted.get("type")
        if (
            event_type not in {"content", "reasoning_content"}
            or formatted.get("content") is None
        ):
            return [self.format_sse_event(formatted)]

        if event_type == "content":
            self.context.content_line_buffer += formatted["content"]
            active_buffer = self.context.content_line_buffer
        else:
            self.context.thinking_line_buffer += formatted[
                "content"
            ]  # reasoning_content
            active_buffer = self.context.thinking_line_buffer

        events: list[str] = []
        # Flush complete lines
        while "\n" in active_buffer:
            line, active_buffer = active_buffer.split("\n", 1)
            events.append(
                self.format_sse_event({"type": event_type, "content": line + "\n"})
            )

        # Flush if buffer exceeds max chars (handles very long lines without newlines)
        if len(active_buffer) >= self._LINE_BUFFER_MAX_CHARS:
            events.append(
                self.format_sse_event({"type": event_type, "content": active_buffer})
            )
            active_buffer = ""

        if event_type == "content":
            self.context.content_line_buffer = active_buffer
        else:
            self.context.thinking_line_buffer = active_buffer

        return events

    def flush_content_buffer(self) -> list[str]:
        """Flush any remaining buffered content/thinking chunks.

        In summarized mode the thinking_line_buffer stays empty (raw thinking is
        accumulated in raw_thinking_buffer and emitted via the summary path),
        so we skip it to avoid emitting stale data.
        """
        events: list[str] = []
        if self.context.content_line_buffer:
            remaining = self.context.content_line_buffer
            self.context.content_line_buffer = ""
            events.append(
                self.format_sse_event({"type": "content", "content": remaining})
            )
        if (
            self.context.thinking_display_mode != "summarized"
            and self.context.thinking_line_buffer
        ):
            remaining = self.context.thinking_line_buffer
            self.context.thinking_line_buffer = ""
            events.append(
                self.format_sse_event(
                    {"type": "reasoning_content", "content": remaining}
                )
            )
        return events

    @staticmethod
    def format_sse_event(data: Any) -> str:
        """Format data as an SSE event"""
        if isinstance(data, str):
            return f"data: {data}\n\n"
        return f"data: {json.dumps(data)}\n\n"

    @staticmethod
    def format_sse_done() -> str:
        """Format the [DONE] signal"""
        return "data: [DONE]\n\n"

    async def wrap_stream(
        self,
        raw_stream: AsyncIterator[str],
        include_start_event: bool = True,
        include_end_event: bool = True,
    ) -> AsyncIterator[str]:
        """
        Wrap a raw SSE stream with metadata events

        Args:
            raw_stream: The raw SSE stream from MCP connector
            include_start_event: Whether to include stream_start event
            include_end_event: Whether to include stream_end event

        Yields:
            Enriched SSE events
        """
        try:
            # Send initial metadata event
            if include_start_event:
                yield self.build_stream_start_event()

            # Process each chunk from the raw stream
            async for chunk in raw_stream:
                enriched = self._process_chunk(chunk, include_end_event)
                if enriched:
                    yield enriched

        except Exception as e:
            logger.error(f"Error in stream wrapper: {e!s}", exc_info=True)
            yield self.build_error_event(str(e))
            raise

    def _process_chunk(self, chunk: str, include_end_event: bool = True) -> str | None:
        """
        Process a single chunk from the raw stream

        Args:
            chunk: Raw SSE chunk string
            include_end_event: Whether to include stream_end before [DONE]

        Returns:
            Processed chunk string or None
        """
        if not chunk.startswith("data: "):
            # Pass through non-data lines (like empty lines)
            return chunk if chunk.strip() else None

        data_content = chunk[6:].strip()

        # Handle [DONE] signal
        if data_content == "[DONE]":
            result = ""

            # stream_end contains journey flags - client builds JSON from accumulated content
            if include_end_event:
                result += self.build_stream_end_event()
            result += self.format_sse_done()
            return result

        # Try to parse and enrich JSON content
        try:
            data = json.loads(data_content)
            enriched_data = self.enrich_chunk(data)

            # If enriched_data is None, skip this chunk (empty content/no tool calls)
            if enriched_data is None:
                return None

            return self.format_sse_event(enriched_data)
        except json.JSONDecodeError:
            # If not valid JSON, pass through as-is
            logger.warning(f"Non-JSON chunk received: {data_content[:100]}")
            return chunk

    def get_session_id(self) -> str:
        """Get the session ID for this stream"""
        return self.context.session_id

    def get_stats(self) -> dict[str, Any]:
        """Get current stream statistics"""
        return {
            "session_id": self.context.session_id,
            "chunk_count": self.context.chunk_index,
            "elapsed_ms": int((time.time() - self.context.start_time) * 1000),
            "tenant_id": self.context.tenant_id,
            "total_characters": len(self.context.total_content),
            "response_format": self.response_format.value,
        }
