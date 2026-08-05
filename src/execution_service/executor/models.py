"""
Domain models for the journey executor
All Pydantic models for type safety and validation
"""

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field

# AgentProtocol is defined in the shared models layer and re-exported here
# so the execution service can resolve protocols without circular imports.
try:
    from models.agent_registry import AgentProtocol
except ImportError:
    from enum import Enum as _Enum

    class AgentProtocol(str, _Enum):  # type: ignore[no-redef]
        HTTP = "http"
        A2A = "a2a"


class ExecutionStatus(str, Enum):
    """Execution status values"""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"


class StepEventType(str, Enum):
    """Step event types for SSE streaming"""

    EXECUTION_START = "execution_start"
    STEP_STARTED = "step_started"
    STEP_COMPLETED = "step_completed"
    STEP_FAILED = "step_failed"
    STEP_SKIPPED = "step_skipped"
    EXECUTION_COMPLETE = "execution_complete"
    EXECUTION_FAILED = "execution_failed"
    # HITL event types
    EXECUTION_AWAITING_SELECTION = "execution_awaiting_selection"
    STEP_AWAITING_APPROVAL = "step_awaiting_approval"
    # Fine-grained HITL tool-level events
    TOOL_AWAITING_LIST_SELECTION = "tool_awaiting_list_selection"
    TOOL_AWAITING_MISSING_INPUT = "tool_awaiting_missing_input"
    TOOL_AWAITING_FILE_UPLOAD = "tool_awaiting_file_upload"
    TOOL_AWAITING_CONVERSATIONAL = "tool_awaiting_conversational"
    TOOL_AWAITING_APPROVAL = "tool_awaiting_approval"
    TOOL_AWAITING_FAILURE_ACTION = "tool_awaiting_failure_action"
    TOOL_AWAITING_ASYNC_AGENT = "tool_awaiting_async_agent"
    TOOL_AWAITING_AGENT_RESPONSE = "tool_awaiting_agent_response"
    # Per-tool real-time result event
    TOOL_RESULT = "tool_result"
    # Manual pause/resume events
    EXECUTION_PAUSED = "execution_paused"
    EXECUTION_RESUMED = "execution_resumed"


class NormalizedStep(BaseModel):
    """
    A single normalized step ready for execution.
    Transformed from agent-matching payload.
    """

    step_id: str = Field(
        ..., description="Step ID from plan (e.g., 'Step: 1', '1', 'Step 1')"
    )
    step_number: str = Field(..., description="Step number from plan (same as step_id)")
    name: str = Field(..., description="Step name")
    description: str | None = Field(None, description="Step description if available")
    matched_agent_id: str | None = Field(
        None, description="Matched agent ID (None for MCP-only steps)"
    )
    matched_agent_name: str | None = Field(
        None, description="Matched agent display name"
    )
    matched_agent_provider: str | None = Field(None, description="Agent provider")
    justification: str | None = Field(None, description="Why this agent was matched")
    phase: str | None = Field(None, description="Phase this step belongs to")
    phase_description: str | None = Field(None, description="Description of the phase")
    sub_phase: str | None = Field(None, description="Sub-phase this step belongs to")
    sub_phase_description: str | None = Field(None, description="Description of the sub-phase")
    depends_on: list[str] = Field(
        default_factory=list,
        description="Step IDs this step depends on (must complete before this step starts)",
    )
    is_parallelizable: bool = Field(
        True,
        description="Whether this step can run concurrently with peer steps in the same wave",
    )

    # TODO - Market Research UMP - Demo (Not product due to scripted flow)
    # MCP tool resolution metadata (populated when a registered MCP tool matches this step)
    tool_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="MCP tool resolution data: tool_name, tool_schema, match_score, tool_chain, etc.",
    )

    agent_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Full agent metadata from matching payload (runtime, url, "
        "skills, etc.). Carried through to avoid redundant DB lookups during execution.",
    )

    # TODO - Market Research UMP - Demo (Not product due to scripted flow)
    # Execution mode determined by resolution cascade: tool_metadata → agent_metadata → llm-fallback
    execution_mode: str | None = Field(
        None,
        description="Resolved execution mode: 'mcp' (tool), 'agent', or 'llm-fallback'",
    )
    mcp_tool_name: str | None = Field(
        None,
        description="Primary MCP tool to invoke (first entry of tool_chain), e.g. 'tavily_search'",
    )
    tool_chain: list[str] = Field(
        default_factory=list,
        description="Ordered list of MCP tools for this step, e.g. ['tavily_search', 'fetch']",
    )

    class Config:
        use_enum_values = True


class NormalizedPlan(BaseModel):
    """
    A normalized execution plan with ordered steps.
    Transformed from agent-matching payload.
    """

    steps: list[NormalizedStep] = Field(
        ..., description="Ordered list of steps to execute"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional plan metadata"
    )

    def get_step_by_id(self, step_id: str) -> NormalizedStep | None:
        """Get a step by its ID"""
        for step in self.steps:
            if step.step_id == step_id:
                return step
        return None


class ResolvedAgent(BaseModel):
    """
    Agent configuration resolved from agent_registry database.
    Contains all info needed to invoke the agent.
    """

    agent_id: str = Field(..., description="Agent ID from registry")
    agent_name: str = Field(..., description="Agent display name")
    agent_type: str = Field(..., description="Agent type (e.g., 'hyperscalar')")
    provider: str = Field(..., description="Provider identifier")

    # Agent URL and A2A card
    url: str | None = Field(None, description="Agent base URL")
    agent_card: dict[str, Any] | None = Field(
        None, description="A2A Agent Card with capabilities"
    )

    # Runtime configuration (includes http_config, input_schema, output_schema)
    runtime: dict[str, Any] | None = Field(
        None, description="Complete runtime configuration"
    )

    # Marketplace metadata (carries contribution_id for secret fetch when runtime
    # auth has type but no inline credentials). Not used for auth type itself.
    marketplace_info: dict[str, Any] = Field(
        default_factory=dict, description="Marketplace manifest (view/reference only)"
    )
    agent_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Registry metadata (contribution_id reference for marketplace fetch)",
    )

    # Legacy fields for backward compatibility
    api_base: str | None = Field(None, description="Base API URL (legacy)")
    api_endpoint: str | None = Field(None, description="Full API endpoint (legacy)")
    config: dict[str, Any] = Field(
        default_factory=dict, description="Agent-specific configuration (legacy)"
    )

    skills: list[dict[str, Any]] = Field(
        default_factory=list, description="Agent capabilities/skills"
    )
    supported_input_modes: list[str] = Field(
        default_factory=list, description="Supported input modes"
    )
    supported_output_modes: list[str] = Field(
        default_factory=list, description="Supported output modes"
    )
    description: str | None = Field(None, description="Agent description")
    version: str = Field(default="1.0.0", description="Agent version")
    is_active: bool = Field(default=True, description="Whether agent is active")

    def get_protocol(self) -> AgentProtocol:
        """Resolve agent communication protocol from runtime config.

        Reads ``runtime.protocol`` (case-insensitive).  Returns
        ``AgentProtocol.HTTP`` when the value is blank, missing, or
        not a recognised protocol.
        """
        raw = ""
        if self.runtime and isinstance(self.runtime, dict):
            raw = str(self.runtime.get("protocol", "")).strip()
        if raw.upper() == AgentProtocol.A2A.value.upper():
            return AgentProtocol.A2A
        return AgentProtocol.HTTP


class StepResult(BaseModel):
    """
    Result of executing a single step.
    Returned by the Activity.
    """

    step_id: str = Field(..., description="Step ID that was executed")
    status: ExecutionStatus = Field(..., description="Execution status")
    output: str | None = Field(None, description="Agent output/response")
    error: str | None = Field(None, description="Error message if failed")
    output_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Structured key-value data parsed from agent output. "
        "Used by downstream dependent steps to populate their input_schema fields.",
    )
    duration_ms: int = Field(0, description="Execution duration in milliseconds")
    agent_used: str | None = Field(None, description="Agent ID that executed this step")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional result metadata"
    )
    verbose: dict[str, Any] | None = Field(
        None,
        description="Verbose response marker. When set, the full agent output is "
        "stored externally (MinIO for stream-collect, or the agent's own store) "
        "and should be fetched via verbose['url']. Mirrored into "
        "metadata['verbose'] so it is promoted to a top-level SSE field.",
    )
    started_at: datetime | None = Field(None, description="When execution started")
    completed_at: datetime | None = Field(None, description="When execution completed")


class StepEvent(BaseModel):
    """
    Event emitted during step execution for SSE streaming.
    Sent to the client via StreamResponseBuilder.
    """

    type: StepEventType = Field(..., description="Event type")
    step: NormalizedStep | None = Field(None, description="Step being executed")
    result: StepResult | None = Field(
        None, description="Step result (for completed/failed events)"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Event timestamp"
    )
    message: str | None = Field(None, description="Human-readable message")
    # Carries execution-level summary counts on EXECUTION_COMPLETE/EXECUTION_FAILED events
    execution_summary: dict[str, Any] | None = Field(
        None,
        description="Execution summary (steps_completed, steps_failed, steps_skipped, total_steps)",
    )
    # Carries total step count + execution ID for the EXECUTION_START event
    total_steps: int | None = Field(
        None,
        description="Total steps in this execution run (populated on EXECUTION_START events)",
    )
    max_concurrent: int | None = Field(
        None,
        description="Maximum concurrent steps for this execution run (populated on EXECUTION_START events)",
    )
    workflow_id: str | None = Field(
        None,
        description="Execution / workflow ID (populated on EXECUTION_START events)",
    )
    locale: str | None = Field(
        None,
        description="Resolved user locale (e.g. 'fr', 'de') used to translate event messages",
    )
    hitl_context: dict[str, Any] | None = Field(
        None,
        description="HITL-specific context data (approval config, phase/step summary, etc.)",
    )

    class Config:
        use_enum_values = True


# ---------------------------------------------------------------------------
# HITL (Human-in-the-Loop) models
# ---------------------------------------------------------------------------
# To enable HITL for a step, add the following to the step's
# agentMetadata.runtime.http_config in the agent-matching payload:
#
#   "hitl": {
#       "requires_approval": true,
#       "approval_mode": "pre",          # "pre" | "post"
#       "approval_timeout_hours": 24,    # default 24 h; auto-reject on timeout
#       "prompt": "Please review before execution begins."  # optional
#   }
#
# approval_mode="pre"  → step is gated until approved before its agent fires.
# approval_mode="post" → step runs, then pauses for human review before the
#                        workflow moves to the next step.  Rejection is soft
#                        (marks step failed but does NOT abort the workflow).
# ---------------------------------------------------------------------------


class HITLStepConfig(BaseModel):
    """HITL configuration embedded in a step's agent_metadata.runtime.http_config.hitl."""

    requires_approval: bool = Field(
        False, description="Whether this step requires human approval"
    )
    approval_mode: Literal["pre", "post"] = Field(
        "pre",
        description="When to pause: 'pre' = before agent fires, 'post' = after agent completes",
    )
    approval_timeout_hours: int = Field(
        24,
        description="Hours to wait for human decision before auto-rejecting and continuing",
    )
    prompt: str | None = Field(
        None, description="Optional message shown to the approver in the Canvas UI"
    )


class HITLDecision(BaseModel):
    """Decision recorded when a human responds to an approval request."""

    step_id: str = Field(..., description="Step ID this decision applies to")
    decision: Literal["approved", "rejected", "timeout"] = Field(
        ..., description="Human decision or 'timeout' if approval window expired"
    )
    approved_by: str | None = Field(
        None, description="Identifier of the approver (optional)"
    )
    comment: str | None = Field(None, description="Optional reviewer comment")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Decision timestamp"
    )


class HITLToolResponse(BaseModel):
    """
    Human response to a tool-level HITL pause event.
    Submitted via ExecutionOrchestrator.submit_hitl_response() and placed into
    the per-execution HITL queue consumed by StepExecutor.

    The ``scenario`` field identifies which kind of HITL pause this answers:

    - list_selection:   ``selected_value`` contains the chosen item from the list.
    - missing_input:    ``provided_inputs`` contains {param_name: value} pairs.
    - file_upload:      ``file_content`` (bytes) + ``file_name`` + ``content_type``.
    - conversational:   ``user_message`` contains the free-text reply.
    - approval:         ``decision`` is "approved" | "rejected" | "abort".
    - tool_failure:     ``decision`` is "retry" | "skip" | "abort".
    """

    execution_id: str = Field(..., description="Execution ID this response belongs to")
    step_id: str = Field(..., description="Step ID currently paused")
    tool_name: str = Field(..., description="Tool name that triggered the pause")
    tool_index: int | None = Field(
        None, description="Zero-based tool index within the step tool chain"
    )
    scenario: str = Field(
        ..., description="HITL scenario (matches HITLScenario enum value)"
    )

    # List selection
    selected_value: Any | None = Field(
        None, description="Selected item for list_selection scenario"
    )

    # Missing input
    provided_inputs: dict[str, Any] = Field(
        default_factory=dict,
        description="Provided values for missing_input scenario {param: value}",
    )

    # File upload
    file_content: bytes | None = Field(
        None, description="Raw file bytes for file_upload scenario"
    )
    file_name: str | None = Field(None, description="Filename for file_upload scenario")
    content_type: str | None = Field(
        None, description="MIME type for file_upload scenario"
    )

    # Conversational
    user_message: str | None = Field(
        None, description="User message for conversational scenario"
    )

    # Approval / failure action
    decision: str | None = Field(
        None,
        description=(
            "Decision for approval/tool_failure scenarios: "
            "'approved'|'rejected'|'retry'|'skip'|'abort'"
        ),
    )

    comment: str | None = Field(None, description="Optional human comment")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Response timestamp"
    )

    class Config:
        arbitrary_types_allowed = True


class ExecutionResult(BaseModel):
    """
    Final result of executing an entire plan.
    Returned by the StepExecutor.
    """

    status: ExecutionStatus = Field(..., description="Overall execution status")
    steps: list[StepResult] = Field(..., description="Results for each step")
    total_duration_ms: int = Field(..., description="Total execution time")
    steps_completed: int = Field(
        ..., description="Number of steps completed successfully"
    )
    steps_failed: int = Field(..., description="Number of steps failed")
    steps_skipped: int = Field(..., description="Number of steps skipped")
    error: str | None = Field(
        None, description="Overall error message if execution failed"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional execution metadata"
    )
    started_at: datetime | None = Field(None, description="When execution started")
    completed_at: datetime | None = Field(None, description="When execution completed")

    class Config:
        use_enum_values = True


class StepContext(BaseModel):
    """
    Context passed to an Activity for step execution.
    Contains everything needed to execute one step.
    """

    step: NormalizedStep = Field(..., description="Step to execute")
    agent: ResolvedAgent = Field(..., description="Resolved agent configuration")
    tenant_id: str = Field(..., description="Tenant ID for this execution")
    execution_id: str = Field(..., description="Unique execution ID")
    previous_results: list[StepResult] = Field(
        default_factory=list, description="Results from previous steps"
    )
    caller_token: str | None = Field(
        None,
        description="Caller's bearer token, used for on-behalf-of token exchange "
        "when resolving marketplace agent credentials at runtime.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional context metadata"
    )
