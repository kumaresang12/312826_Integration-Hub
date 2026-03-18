"""
Event schema definitions for Kafka event emission
All events include correlation IDs for observability
"""
from typing import Dict, Any, Literal, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class CorrelationIds(BaseModel):
    """Correlation IDs for event tracking and observability"""
    tenant_id: str = Field(..., description="Tenant identifier")
    journey_id: str = Field(..., description="Journey/plan identifier")
    workflow_run_id: str = Field(..., description="Temporal workflow execution ID")
    trace_id: str = Field(..., description="Distributed trace identifier")
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": "acme",
                "journey_id": "journey-123",
                "workflow_run_id": "workflow-abc-123",
                "trace_id": "trace-xyz-789"
            }
        }


EventType = Literal[
    "journey.started",
    "journey.completed",
    "journey.failed",
    "step.started",
    "step.completed",
    "step.failed"
]


class BaseEvent(BaseModel):
    """Base event structure with correlation IDs"""
    event_type: EventType = Field(..., description="Type of event")
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    correlation_ids: CorrelationIds = Field(..., description="Correlation IDs for tracking")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Event-specific payload")
    
    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "journey.started",
                "timestamp": "2025-01-08T10:00:00Z",
                "correlation_ids": {
                    "tenant_id": "acme",
                    "journey_id": "journey-123",
                    "workflow_run_id": "workflow-abc-123",
                    "trace_id": "trace-xyz-789"
                },
                "payload": {}
            }
        }


class JourneyEvent(BaseEvent):
    """Journey-level events (started, completed, failed)"""
    event_type: Literal["journey.started", "journey.completed", "journey.failed"] = Field(...)
    
    @classmethod
    def create_started(
        cls,
        correlation_ids: CorrelationIds,
        plan_name: str,
        plan_description: str,
        step_count: int
    ) -> "JourneyEvent":
        """Create a journey started event"""
        return cls(
            event_type="journey.started",
            timestamp=datetime.utcnow().isoformat() + "Z",
            correlation_ids=correlation_ids,
            payload={
                "plan_name": plan_name,
                "plan_description": plan_description,
                "step_count": step_count,
            }
        )
    
    @classmethod
    def create_completed(
        cls,
        correlation_ids: CorrelationIds,
        total_duration_ms: float,
        steps_completed: int
    ) -> "JourneyEvent":
        """Create a journey completed event"""
        return cls(
            event_type="journey.completed",
            timestamp=datetime.utcnow().isoformat() + "Z",
            correlation_ids=correlation_ids,
            payload={
                "total_duration_ms": total_duration_ms,
                "steps_completed": steps_completed,
            }
        )
    
    @classmethod
    def create_failed(
        cls,
        correlation_ids: CorrelationIds,
        error_message: str,
        failed_step_id: Optional[str] = None
    ) -> "JourneyEvent":
        """Create a journey failed event"""
        return cls(
            event_type="journey.failed",
            timestamp=datetime.utcnow().isoformat() + "Z",
            correlation_ids=correlation_ids,
            payload={
                "error_message": error_message,
                "failed_step_id": failed_step_id,
            }
        )


class StepEvent(BaseEvent):
    """Step-level events (started, completed, failed)"""
    event_type: Literal["step.started", "step.completed", "step.failed"] = Field(...)
    
    @classmethod
    def create_started(
        cls,
        correlation_ids: CorrelationIds,
        step_id: str,
        step_name: str,
        action: str,
        step_index: int
    ) -> "StepEvent":
        """Create a step started event"""
        return cls(
            event_type="step.started",
            timestamp=datetime.utcnow().isoformat() + "Z",
            correlation_ids=correlation_ids,
            payload={
                "step_id": step_id,
                "step_name": step_name,
                "action": action,
                "step_index": step_index,
            }
        )
    
    @classmethod
    def create_completed(
        cls,
        correlation_ids: CorrelationIds,
        step_id: str,
        step_name: str,
        action: str,
        duration_ms: float,
        result: Dict[str, Any]
    ) -> "StepEvent":
        """Create a step completed event"""
        return cls(
            event_type="step.completed",
            timestamp=datetime.utcnow().isoformat() + "Z",
            correlation_ids=correlation_ids,
            payload={
                "step_id": step_id,
                "step_name": step_name,
                "action": action,
                "duration_ms": duration_ms,
                "result": result,
            }
        )
    
    @classmethod
    def create_failed(
        cls,
        correlation_ids: CorrelationIds,
        step_id: str,
        step_name: str,
        action: str,
        error_message: str
    ) -> "StepEvent":
        """Create a step failed event"""
        return cls(
            event_type="step.failed",
            timestamp=datetime.utcnow().isoformat() + "Z",
            correlation_ids=correlation_ids,
            payload={
                "step_id": step_id,
                "step_name": step_name,
                "action": action,
                "error_message": error_message,
            }
        )

