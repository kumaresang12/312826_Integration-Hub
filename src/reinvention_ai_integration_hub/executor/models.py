"""
Domain models for the journey executor
All Pydantic models for type safety and validation
"""

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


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
    # Dep-expansion notification: emitted when selected steps have unresolved deps
    # that were automatically included before execution started.
    EXECUTION_DEP_INFO = "execution_dep_info"
    # Execution control lifecycle
    EXECUTION_PAUSED = "execution_paused"
    EXECUTION_RESUMED = "execution_resumed"


class NormalizedStep(BaseModel):
    """
    A single normalized step ready for execution.
    Transformed from agent-matching payload.
    """

    step_id: str = Field(..., description="Step ID from plan (e.g., 'Step: 1', '1', 'Step 1')")
    step_number: str = Field(..., description="Step number from plan (same as step_id)")
    name: str = Field(..., description="Step name")
    description: str | None = Field(None, description="Step description if available")
    matched_agent_id: str | None = Field(None, description="Matched agent ID (None for MCP-only steps)")
    matched_agent_name: str | None = Field(None, description="Matched agent display name")
    matched_agent_provider: str | None = Field(None, description="Agent provider")
    justification: str | None = Field(None, description="Why this agent was matched")
    phase: str | None = Field(None, description="Phase this step belongs to")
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

    steps: list[NormalizedStep] = Field(..., description="Ordered list of steps to execute")
    strategy: str | None = Field(None, description="Matching strategy used")
    model: str | None = Field(None, description="Model used for agent matching")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional plan metadata")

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
    
    # Runtime configuration (includes http_config, input_schema, output_schema)
    runtime: dict[str, Any] | None = Field(None, description="Complete runtime configuration")
    
    # Legacy fields for backward compatibility
    api_base: str | None = Field(None, description="Base API URL (legacy)")
    api_endpoint: str | None = Field(None, description="Full API endpoint (legacy)")
    config: dict[str, Any] = Field(default_factory=dict, description="Agent-specific configuration (legacy)")
    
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


class StepResult(BaseModel):
    """
    Result of executing a single step.
    Returned by the Activity.
    """

    step_id: str = Field(..., description="Step ID that was executed")
    status: ExecutionStatus = Field(..., description="Execution status")
    output: str | None = Field(None, description="Agent output/response")
    error: str | None = Field(None, description="Error message if failed")
    output: str | None = Field(None, description="Agent output/response")
    error: str | None = Field(None, description="Error message if failed")
    duration_ms: int = Field(..., description="Execution duration in milliseconds")
    agent_used: str | None = Field(None, description="Agent ID that executed this step")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional result metadata")
    started_at: datetime | None = Field(None, description="When execution started")
    completed_at: datetime | None = Field(None, description="When execution completed")


class StepEvent(BaseModel):
    """
    Event emitted during step execution for SSE streaming.
    Sent to the client via StreamResponseBuilder.
    """

    type: StepEventType = Field(..., description="Event type")
    step: NormalizedStep | None = Field(None, description="Step being executed")
    result: StepResult | None = Field(None, description="Step result (for completed/failed events)")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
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
    workflow_id: str | None = Field(
        None,
        description="Execution / workflow ID (populated on EXECUTION_START events)",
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

    requires_approval: bool = Field(False, description="Whether this step requires human approval")
    approval_mode: Literal["pre", "post"] = Field(
        "pre",
        description="When to pause: 'pre' = before agent fires, 'post' = after agent completes",
    )
    approval_timeout_hours: int = Field(
        24, description="Hours to wait for human decision before auto-rejecting and continuing"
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
    approved_by: str | None = Field(None, description="Identifier of the approver (optional)")
    comment: str | None = Field(None, description="Optional reviewer comment")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Decision timestamp")


class ExecutionResult(BaseModel):
    """
    Final result of executing an entire plan.
    Returned by the StepExecutor.
    """

    status: ExecutionStatus = Field(..., description="Overall execution status")
    steps: list[StepResult] = Field(..., description="Results for each step")
    total_duration_ms: int = Field(..., description="Total execution time")
    steps_completed: int = Field(..., description="Number of steps completed successfully")
    steps_failed: int = Field(..., description="Number of steps failed")
    steps_skipped: int = Field(..., description="Number of steps skipped")
    error: str | None = Field(None, description="Overall error message if execution failed")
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
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional context metadata"
    )
