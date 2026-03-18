"""
Pydantic models for journey manifest in-memory representation.
"""

from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field, field_validator


class StepParams(BaseModel):
    """Step parameters - flexible object."""
    model_config = {"extra": "allow"}


class StepConditions(BaseModel):
    """Conditional transitions for branching."""
    on_success: Optional[str] = Field(None, description="Step ID to go to on success")
    on_failure: Optional[str] = Field(None, description="Step ID to go to on failure")
    switch: Optional[List[Dict[str, str]]] = Field(None, description="Switch/case conditions")


class StepLoop(BaseModel):
    """Loop configuration."""
    mode: Literal["while", "forEach"] = Field(..., description="Loop mode")
    condition: Optional[str] = Field(None, description="Condition for while loops")
    collection: Optional[str] = Field(None, description="Collection path for forEach loops")
    maxIterations: int = Field(..., ge=1, description="Maximum iterations")


class StepHuman(BaseModel):
    """Human-in-the-loop configuration."""
    role: str = Field(..., description="Role required for approval")
    approvalType: str = Field(..., description="Type of approval (e.g., 'manual-approval')")
    timeout: Optional[str] = Field(None, description="Timeout duration")
    fallback: Optional[str] = Field(None, description="Step ID for timeout/rejection fallback")
    formSchema: Optional[Dict[str, Any]] = Field(None, description="Form schema for approval")


class JourneyStep(BaseModel):
    """A single step in a journey."""
    id: str = Field(..., min_length=1, description="Unique step identifier")
    name: str = Field(..., min_length=1, description="Step name")
    kind: Literal["task", "human"] = Field(..., description="Step kind")
    tool: Optional[str] = Field(None, description="Tool/operation identifier")
    params: Optional[Dict[str, Any]] = Field(None, description="Step parameters")
    next: Optional[str] = Field(None, description="Default next step ID")
    on_error: Optional[str] = Field(None, description="Step ID for error handling")
    conditions: Optional[StepConditions] = Field(None, description="Conditional transitions")
    loop: Optional[StepLoop] = Field(None, description="Loop configuration")
    human: Optional[StepHuman] = Field(None, description="Human-in-the-loop config")


class JourneyManifest(BaseModel):
    """Complete journey manifest."""
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    version: str = Field(..., min_length=1)
    description: Optional[str] = None
    type: Literal["linear", "branching", "looping", "hitl"] = Field(...)
    inputs: Optional[Dict[str, Any]] = None
    outputs: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    entry: Optional[str] = Field(None, description="Explicit entry step ID")
    steps: List[JourneyStep] = Field(..., min_length=1)
    
    @field_validator('steps')
    @classmethod
    def validate_steps(cls, v):
        """Ensure step IDs are unique."""
        step_ids = [step.id for step in v]
        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Step IDs must be unique")
        return v


class Edge(BaseModel):
    """An edge/transition in the journey graph."""
    source: str = Field(..., description="Source step ID")
    target: str = Field(..., description="Target step ID")
    condition: Optional[str] = Field(None, description="Condition label (e.g., 'success', 'failure', 'default')")
    label: Optional[str] = Field(None, description="Human-readable label")


class CompiledJourney(BaseModel):
    """Normalized compiled journey representation."""
    id: str
    name: str
    version: str
    type: str
    description: Optional[str] = None
    entry_step_id: Optional[str] = Field(None, description="Entry step ID (first step or explicit entry)")
    steps_by_id: Dict[str, JourneyStep] = Field(..., description="Map of step ID to step details")
    edges: List[Edge] = Field(default_factory=list, description="List of transitions/edges")
    metadata: Optional[Dict[str, Any]] = None
    
    def get_step(self, step_id: str) -> Optional[JourneyStep]:
        """Get a step by ID."""
        return self.steps_by_id.get(step_id)
    
    def get_outgoing_edges(self, step_id: str) -> List[Edge]:
        """Get all outgoing edges from a step."""
        return [e for e in self.edges if e.source == step_id]
    
    def get_incoming_edges(self, step_id: str) -> List[Edge]:
        """Get all incoming edges to a step."""
        return [e for e in self.edges if e.target == step_id]