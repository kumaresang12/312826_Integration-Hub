"""
Chat completion request and response models
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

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


class FileAttachment(BaseModel):
    """Small file attached directly to a chat request.

    Either ``content`` (inline text, Phase 1 fallback) or ``s3_key`` + ``s3_bucket``
    (Phase 2, fetched from S3 by IH) must be present.
    """

    filename: str = Field(..., description="Original file name (e.g. 'instructions.txt')")
    content_type: str = Field(
        default="text/plain",
        description="MIME type of the file (e.g. 'text/plain', 'text/markdown')",
    )
    content: str | None = Field(default=None, description="Raw text content (Phase 1 fallback)")
    s3_key: str | None = Field(default=None, description="S3 object key (Phase 2)")
    s3_bucket: str | None = Field(default=None, description="S3 bucket name (Phase 2)")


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
    presigned_url: str | None = Field(
        None,
        description="Presigned URL to fetch text data from and attach to agent execution payloads",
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

    # TEMPORARY: client engagement context injected by IH after scope gate passes.
    # Prepended to the system prompt so the LLM is aware of the active client.
    # Remove when real BFF layer handles tenant context injection.
    client_context: str | None = Field(
        default=None,
        description="Client engagement context block prepended to the system prompt.",
    )

    # TEMPORARY: allowed context source names for the active client, set by the router
    # after the client entitlement lookup. Passed to context_builder_service so it can
    # block routing to a source the tenant is not licensed for.
    # Remove when entitlement is managed by EM / a real org-DB.
    allowed_context_sources: list[str] | None = Field(
        default=None,
        description="Context source names the active client is allowed to use.",
    )

    # Plan version selection — frontend sends this to execute a specific historical
    # plan version (1-based) instead of the latest one.  When present the backend
    # will look up that snapshot from Workflow.plan_versions and use it directly,
    # bypassing the conversation-history extraction heuristic.
    target_plan_version: int | None = Field(
        None,
        description="1-based plan version to execute.  If supplied the backend fetches that snapshot from the workflow's plan_versions list.",
    )

    # Source code uploaded by the frontend for GenWizardProxy (migration/evolve)
    # workflows.  Keyed by relative file path, values are raw file text.
    # e.g. { "src/App.jsx": "...", "package.json": "..." }
    source_code: dict[str, str] | None = Field(
        None,
        description="Map of relative file paths to file contents for the existing codebase. Used by the GWP planner agent as the 'files' input.",
    )

    # Small in-memory file attachment sent directly via the chat payload.
    # When present, the journey builder injects the file content as a system
    # message so the model can use it as authoritative context.
    # No external storage involved — content lives only for this request.
    file_attachment: FileAttachment | None = Field(
        default=None,
        description="Optional small text file (<4 KB) attached to the chat request for the model to use as context.",
    )

    # Codegen agent tool-response / approval signal.
    # Set by the Canvas extension when replying to a gwp_tool_request or
    # gwp_await_approval SSE event.  When present, IH routes this turn
    # directly into the suspended codegen session queue and skips the normal
    # planning pipeline.
    #
    # For tool responses:       { "tool_call_id": "<id>", "result": <any> }
    # For plan approval:         { "tool_call_id": "approval",
    #                              "result": { "decision": "approve" } }
    # For plan feedback/refine:  { "tool_call_id": "approval",
    #                              "result": { "decision": "feedback",
    #                                          "feedback": "<user feedback text>" } }
    gwp_tool_result: dict[str, Any] | None = Field(
        None,
        description=(
            "Codegen session tool-response payload sent by the extension after "
            "executing a gwp_tool_request, approving, or providing feedback on a "
            "gwp_await_approval event. When set, IH bypasses planning and routes "
            "the result to the active codegen session queue keyed by conversation_id. "
            "The `result` field for approval decisions must be "
            "{\"decision\": \"approve\"} or "
            "{\"decision\": \"feedback\", \"feedback\": \"<text>\"} for plan refinement."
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
