"""
Pydantic models for Journey MCP server input/output validation.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum
from pydantic import BaseModel, Field, field_validator


# ============================================================================
# Input Models
# ============================================================================

class JourneyStep(BaseModel):
    """Single step in a journey definition."""
    id: str = Field(..., description="Unique step identifier")
    name: str = Field(..., description="Step name")
    description: Optional[str] = Field(None, description="Step description")
    action: str = Field(..., description="Action to perform (e.g., 'process', 'validate', 'transform')")
    config: Optional[Dict[str, Any]] = Field(None, description="Step-specific configuration")


class JourneyDefinition(BaseModel):
    """Journey definition input for journey.compile."""
    name: str = Field(..., description="Journey name")
    description: Optional[str] = Field(None, description="Journey description")
    steps: List[JourneyStep] = Field(..., description="List of journey steps", min_length=1)
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    @field_validator('steps')
    @classmethod
    def validate_steps(cls, v):
        if not v or len(v) == 0:
            raise ValueError("Journey must have at least one step")
        # Ensure step IDs are unique
        step_ids = [step.id for step in v]
        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Step IDs must be unique")
        return v


# ============================================================================
# Output Models - Tool Responses
# ============================================================================

class CompileResponse(BaseModel):
    """Response from journey.compile tool."""
    journeyId: str = Field(..., description="Unique journey identifier (UUID)")
    status: str = Field("compiled", description="Compilation status")
    message: str = Field(..., description="Status message")
    stepCount: int = Field(..., description="Number of steps in the journey")
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        if v != "compiled":
            raise ValueError("status must be 'compiled'")
        return v


class RunStatus(str, Enum):
    """Status of a journey run."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class RunResponse(BaseModel):
    """Response from journey.run tool."""
    runId: str = Field(..., description="Unique run identifier (UUID)")
    journeyId: str = Field(..., description="Journey identifier")
    status: RunStatus = Field(RunStatus.PENDING, description="Initial run status")
    message: str = Field(..., description="Status message")
    sessionId: Optional[str] = Field(None, description="Session identifier if provided")


class StatusResponse(BaseModel):
    """Response from journey.status tool."""
    runId: str = Field(..., description="Run identifier")
    journeyId: str = Field(..., description="Journey identifier")
    status: RunStatus = Field(..., description="Current run status")
    progress: float = Field(..., description="Progress percentage (0-100)", ge=0, le=100)
    currentStep: Optional[str] = Field(None, description="Current step ID being executed")
    currentStepName: Optional[str] = Field(None, description="Current step name")
    completedSteps: int = Field(..., description="Number of completed steps")
    totalSteps: int = Field(..., description="Total number of steps")
    error: Optional[str] = Field(None, description="Error message if status is 'failed'")
    startedAt: Optional[str] = Field(None, description="Run start time (ISO format)")
    completedAt: Optional[str] = Field(None, description="Run completion time (ISO format)")


# ============================================================================
# Progress Notification Models
# ============================================================================

class ProgressNotification(BaseModel):
    """Progress notification for streaming updates."""
    runId: str = Field(..., description="Run identifier")
    progress: float = Field(..., description="Progress percentage (0-100)", ge=0, le=100)
    currentStep: str = Field(..., description="Current step ID")
    currentStepName: str = Field(..., description="Current step name")
    message: str = Field(..., description="Progress message")
    timestamp: str = Field(..., description="Timestamp (ISO format)")
