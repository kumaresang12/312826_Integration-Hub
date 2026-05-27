"""Human-in-the-Loop (HITL) models - Custom A2A extension."""

from datetime import datetime
from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field

# HITL is a custom extension to A2A protocol
# These models extend the base protocol for human approval workflows


class HITLStep(str, Enum):
    """HITL approval step types (custom extension)."""
    
    SUMMARY = "summary"
    RESOLUTION = "resolution"
    INCIDENT_NOT_FOUND = "incident_not_found"


class HITLDecision(BaseModel):
    """User decision for HITL approval (custom extension)."""
    
    decision: Literal["approved", "rejected", "request_changes"]
    comment: Optional[str] = None
    decidedBy: str = "user"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "decision": "approved",
                "comment": "Looks good, proceed",
                "decidedBy": "user@example.com",
                "timestamp": "2026-05-27T10:00:00Z"
            }
        }


class HITLContext(BaseModel):
    """
    Context for Human-in-the-Loop approval (custom A2A extension).
    
    This extends the A2A protocol to support human approval workflows
    when humanInTheLoop capability is enabled in the agent card.
    """
    
    step: HITLStep
    prompt: str
    timeout: int = 300  # seconds
    decision: Optional[HITLDecision] = None
    iteration: int = 0  # Track number of change request iterations
    previousFeedback: Optional[str] = None  # Feedback from previous iteration
    
    class Config:
        use_enum_values = True
        json_schema_extra = {
            "description": "Custom HITL context for approval workflows",
            "example": {
                "step": "summary",
                "prompt": "Review incident summary. Approve/Reject/Request Changes?",
                "timeout": 300,
                "iteration": 0
            }
        }
