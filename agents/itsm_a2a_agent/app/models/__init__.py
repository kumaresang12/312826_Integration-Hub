"""Data models for ITSM A2A Agent using SDK."""

# SDK-compatible task models
from .task import (
    TaskState,
    StateTransition,
    APILogEntry,
    A2ATask,
    TaskMessage,
    TaskArtifact,
)

# HITL models (custom A2A extension)
from .hitl import HITLContext, HITLDecision, HITLStep

# ServiceNow data models
from .servicenow import Incident, KBArticle, SimilarIncident

# Response models (SDK-based)
from .responses import A2AResponse, A2AError

__all__ = [
    # Task models
    "TaskState",
    "StateTransition",
    "APILogEntry",
    "A2ATask",
    "TaskMessage",
    "TaskArtifact",
    # HITL models
    "HITLContext",
    "HITLDecision",
    "HITLStep",
    # ServiceNow models
    "Incident",
    "KBArticle",
    "SimilarIncident",
    # Response models
    "A2AResponse",
    "A2AError",
]
