"""
Chat completion request and response models
"""

from enum import Enum
from typing import Any

from pydantic import AliasChoices, BaseModel, Field

# ============================================================================
# Agentic Workflow Enums and Models (RIAI-937)
# ============================================================================


class AgenticState(str, Enum):
    """State of the agentic conversation"""

    GATHERING = "gathering"  # LLM gathering context
    AWAITING_DECISION = "awaiting_decision"  # Waiting for Canvas to choose
    EXECUTING = "executing"  # Tool execution in progress
    COMPLETE = "complete"  # Final answer ready
    ERROR = "error"  # Transient or unexpected failure; caller may retry


class ToolOption(BaseModel):
    """Option presented to Canvas for selection"""

    tool_call_id: str = Field(..., description="ID of the tool call")
    tool_name: str = Field(..., description="Name of the tool")
    description: str = Field(..., description="Human-readable description")
    arguments: dict[str, Any] = Field(
        default_factory=dict, description="Tool arguments"
    )
    confidence: float | None = Field(None, description="Confidence score 0-1")
    requires_approval: bool = Field(
        default=True, description="Whether user approval is needed"
    )


class AgenticMetadata(BaseModel):
    """Metadata for agentic orchestration - included in response"""

    state: AgenticState = Field(..., description="Current agentic state")
    conversation_id: str | None = Field(None, description="Conversation/session ID")
    turn_count: int = Field(
        default=0, description="Number of turns in this conversation"
    )
    message: str | None = Field(
        None,
        description="Status message for user (e.g., 'Executing tools...', 'Waiting for decision...')",
    )
    pending_tool_calls: list[ToolOption] | None = Field(
        None, description="Tools awaiting user decision"
    )
    selected_tool_call_id: str | None = Field(
        None, description="ID of user-selected tool"
    )
    execution_payload: dict[str, Any] | None = Field(
        None, description="Execution payload for the executor (matches + strategy)"
    )
    tool_activity: list[dict[str, Any]] | None = Field(
        None,
        description="MCP tool calls made during this agentic turn (for UI visualisation)",
    )
    workflow_id: str | None = Field(
        None, description="Active planning workflow ID (Cluster 4 Stage A)"
    )


# ============================================================================
# Core Chat Completion Models
# ============================================================================


class ToolCall(BaseModel):
    """Tool call in message"""

    id: str = Field(..., description="Tool call ID")
    type: str = Field(default="function", description="Tool type")
    function: dict[str, Any] = Field(..., description="Function details")


class MCPToolCallResult(BaseModel):
    """MCP tool call result"""

    tool_call_id: str = Field(..., description="ID of the tool call")
    result: Any = Field(
        ..., description="Result from the MCP tool (can be string, list, or dict)"
    )
    name: str | None = Field(None, description="Name of the tool called")


class MCPProviderFields(BaseModel):
    """Provider-specific fields for MCP integration"""

    mcp_list_tools: list[dict[str, Any]] | None = Field(
        None, description="List of available MCP tools"
    )
    mcp_tool_calls: list[ToolCall] | None = Field(
        None, description="MCP tool calls made"
    )
    mcp_call_results: list[MCPToolCallResult] | None = Field(
        None, description="Results from MCP tool calls"
    )


class ChatMessage(BaseModel):
    """Chat message"""

    model_config = {"extra": "ignore"}

    role: str = Field(..., description="Role (system, user, assistant, tool)")
    content: str | list[dict[str, Any]] | None = Field(
        None,
        description="Message content - can be string, structured content blocks (for cache_control), or None for tool calls",
    )
    name: str | None = Field(None, description="Sender name")
    tool_calls: list[ToolCall] | None = Field(
        None, description="Tool calls made by assistant"
    )
    tool_call_id: str | None = Field(
        None, description="Tool call ID for tool result messages"
    )
    provider_specific_fields: MCPProviderFields | None = Field(
        None, description="MCP provider-specific fields"
    )

    @property
    def text_content(self) -> str:
        """Return content as a plain string, joining structured blocks if needed."""
        if self.content is None:
            return ""
        if isinstance(self.content, str):
            return self.content
        return " ".join(
            block.get("text", "") for block in self.content if isinstance(block, dict)
        )


class DocumentReference(BaseModel):
    """Reference to an uploaded document stored in third-party storage"""

    ingestion_id: str = Field(
        ..., description="Ingestion ID from third-party storage API"
    )
    document_name: str | None = Field(None, description="Original file name")
    document_type: str | None = Field(
        None,
        description="MIME type or file extension (e.g., application/pdf, text/plain)",
    )


class ConversationSummaryPrompt(BaseModel):
    """Current user prompt within the conversation summary payload."""

    role: str = Field(default="user", description="Message role")
    content: str = Field(default="", description="Current user prompt content")


class ConversationSummary(BaseModel):
    """UI-provided conversation summary with recent messages and current prompt."""

    summary: str = Field(
        default="",
        description="Summarized conversation context generated by the UI.",
    )
    recent_messages: list[dict] = Field(
        default_factory=list,
        description="Messages captured after the last summary was taken.",
    )
    current_prompt: ConversationSummaryPrompt | None = Field(
        default=None,
        description="The current user prompt being sent.",
    )

    def to_context_text(self) -> str | None:
        """Build a single context string from summary + recent_messages.

        Returns the combined text suitable for injection into LLM prompts,
        or None if no meaningful content is present.
        """
        parts: list[str] = []

        if self.summary:
            parts.append(f"[Conversation Summary]\n{self.summary}")

        if self.recent_messages:
            _role_map = {"user": "User", "assistant": "Assistant", "system": "System"}
            for msg in self.recent_messages:
                role = _role_map.get(msg.get("role", ""), msg.get("role", "").capitalize())
                content = msg.get("content") or ""
                if content:
                    parts.append(f"[Recent {role} Message]\n{content}")

        if not parts:
            return None

        return "\n".join(parts)


class ChatCompletionRequest(BaseModel):
    """Chat completion request"""

    model: str | None = Field(None, description="Model to use")
    messages: list[ChatMessage] = Field(..., description="Conversation messages")
    temperature: float | None = Field(default=0.7, description="Temperature")
    top_p: float | None = Field(default=1.0, description="Top P")
    n: int | None = Field(default=1, description="Number of completions")
    stream: bool | None = Field(default=False, description="Stream responses")
    stop: str | list[str] | None = Field(None, description="Stop sequences")
    max_tokens: int | None = Field(None, description="Max tokens")
    presence_penalty: float | None = Field(default=0.0, description="Presence penalty")
    frequency_penalty: float | None = Field(
        default=0.0, description="Frequency penalty"
    )
    user: str | None = Field(None, description="User identifier")
    # Internationalization (i18n) — user's preferred language for user-facing
    # text. Highest-priority locale source (over x-locale / Accept-Language
    # headers). Technical JSON/payload content stays English regardless.
    # Canvas sends this as ``preferredLanguage``; ``locale`` is also accepted
    # for backward compatibility. Both populate the ``locale`` attribute.
    locale: str | None = Field(
        None,
        validation_alias=AliasChoices("preferredLanguage", "locale"),
        serialization_alias="preferredLanguage",
        description=(
            "Preferred language for user-facing text. Canvas sends codes such "
            "as 'de', 'fr', 'pt', 'cs', 'hu', 'zh', 'it', 'ja' ('en' default). "
            "Falls back to the x-locale and Accept-Language headers, then 'en'. "
            "Does not affect technical JSON/payload content, which stays English."
        ),
    )
    # Document retrieval fields - triggers document content injection
    documents: list[DocumentReference] | None = Field(
        None,
        description="List of document references to retrieve from third-party API and inject into context",
    )

    # Agentic workflow fields (RIAI-937)
    chat_id: str | None = Field(None, description="Chat ID from client for tracking")
    conversation_id: str | None = Field(
        None, description="Conversation/session ID for multi-turn"
    )
    tool_choice: str | None = Field(
        None, description="User-selected tool_call_id from pending options"
    )
    agentic_mode: bool = Field(
        default=True, description="Enable agentic orchestration loop"
    )
    planning_mode: bool = Field(
        default=True,
        description="Enable governed planning shell (Cluster 4 Stage A): LLM drafts a Plan, user approves/rejects before execution",
    )

    # Presigned URL for fetching context data during execution
    presigned_urls: list[str] | None = Field(
        None,
        description="Presigned URLs to fetch file data from and attach to agent execution payloads",
    )

    # Journey Builder mode selection
    journey_builder_mode: str | None = Field(
        default="conversational",
        description="Journey Builder interaction mode: 'conversational' (default, uses journey_builder.md) or 'form' (uses journey_builder_form.md)",
    )

    # Ask Mode — simple Q&A from enterprise memory (no journey planning)
    ask_mode: bool = Field(
        default=False,
        description=(
            "When True, bypasses journey planning entirely and uses ask-mode "
            "context sources to answer the user's question directly."
        ),
    )

    # ITSM Mode — explicit flag to load the itsm_engineering journey skill
    itsm_mode: bool = Field(
        default=False,
        description=(
            "When True, loads the 'itsm_engineering' skill for incident "
            "remediation journey planning. Used when prompt-based routing "
            "is disabled (ENABLE_PROMPT_BASED_ROUTING=false) and the client "
            "wants to explicitly request an ITSM journey. Mutually exclusive "
            "with ask_mode."
        ),
    )

    # Workflow Ask Mode — Q&A on an executed workflow using its Temporal data
    workflow_ask_mode: bool = Field(
        default=False,
        description=(
            "When True, fetches the executed workflow's context (step results, plan, "
            "execution summary) from the configured source and uses it to answer "
            "the user's question. Requires workflow_journey_id."
        ),
    )
    workflow_journey_id: str | None = Field(
        default=None,
        description="Journey ID whose execution context should be used for Workflow Ask Mode.",
    )

    # Active skill name (set by the document_processor when it routes the
    # request to a domain-specific skill such as ``itsm_engineering``).
    # Downstream services (workflow plan parser / matcher) read this to
    # apply skill-specific behaviour like pinning every step's primary
    # agent to a known orchestrator (e.g. ``itsm-orchestrator-001``)
    # instead of letting the single-shot LLM matcher pick generic agents.
    active_skill: str | None = Field(
        default=None,
        description=(
            "Internal — name of the domain skill that was loaded for this "
            "request (e.g. 'itsm_engineering'). Set automatically by the "
            "skill loader; not intended to be supplied by external callers."
        ),
    )

    # Active workflow ID — frontend can supply this so mid-conversation
    # intent detection (PPT, status) works even when conversation markers
    # are not present in the message history.
    workflow_id: str | None = Field(
        default=None,
        description=(
            "Active journey/execution workflow ID. Supplied by the frontend "
            "so the backend can locate the running workflow for status queries "
            "and PPT generation without relying solely on conversation markers."
        ),
    )

    # Conversation summary — UI-provided summarization of the conversation
    # so far.  Used as supplemental context for classifiers, search query
    # generation, and ask-mode responses.
    conversation_summary: ConversationSummary | None = Field(
        default=None,
        description=(
            "Optional structured conversation summary provided by the UI. "
            "Contains: summary (text), recent_messages (post-summary messages), "
            "and current_prompt. When present, the summary text is used as "
            "additional context for intent classifiers, search query generation, "
            "and ask-mode/journey-mode response generation. Truncated to 2000 "
            "characters internally."
        ),
    )


class ChatCompletionChoice(BaseModel):
    """Chat completion choice"""

    index: int = Field(..., description="Choice index")
    message: ChatMessage = Field(..., description="Generated message")
    finish_reason: str | None = Field(None, description="Finish reason")


class ChatCompletionUsage(BaseModel):
    """Token usage"""

    prompt_tokens: int = Field(..., description="Prompt tokens")
    completion_tokens: int = Field(..., description="Completion tokens")
    total_tokens: int = Field(..., description="Total tokens")


class ChatCompletionResponse(BaseModel):
    """Chat completion response"""

    id: str = Field(..., description="Completion ID")
    object: str = Field(default="chat.completion", description="Object type")
    created: int = Field(..., description="Creation timestamp")
    model: str = Field(..., description="Model used")
    choices: list[ChatCompletionChoice] = Field(..., description="Completion choices")
    usage: ChatCompletionUsage | None = Field(None, description="Token usage")

    # Agentic workflow metadata (RIAI-937)
    agentic_metadata: AgenticMetadata | None = Field(
        None, description="Agentic orchestration state"
    )
