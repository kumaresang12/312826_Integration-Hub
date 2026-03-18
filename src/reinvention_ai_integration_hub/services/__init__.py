"""
Services package

Note: JourneyBuilderService and WorkflowMatchingService are intentionally NOT
imported here to avoid a circular import chain:
  services/__init__ -> journey_builder_service -> core.mcp_connector
  -> core/__init__ -> core.agentic_orchestrator -> services.agent_registry_service
  -> services/__init__ (re-entered, partially initialised) -> journey_builder_service
  -> core.agentic_orchestrator (still loading) -> ImportError

All callers already import those services directly from their module paths.
"""

from .agent_registry_service import AgentRegistryService, get_agent_registry_service
from .document_retrieval_service import (
    DocumentRetrievalService,
    DocumentContent,
    get_document_retrieval_service,
)

__all__ = [
    "AgentRegistryService",
    "get_agent_registry_service",
    "DocumentRetrievalService",
    "DocumentContent",
    "get_document_retrieval_service",
]
