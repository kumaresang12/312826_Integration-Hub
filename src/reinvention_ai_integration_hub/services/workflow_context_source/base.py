"""
Abstract base class for Workflow Ask Mode context sources.

A context source knows how to fetch the execution data for a specific journey
so the LLM can answer user questions about that workflow run.

Standard returned dict shape:
  {
    "journey_id":       str,
    "status":           str,                        # COMPLETE / running / failed / ...
    "plan":             dict | None,                # plan with phase/step definitions
    "payload":          dict,                       # full stored execution payload
    "step_results":     dict[step_id, result_dict], # per-step outputs/errors
    "steps_completed":  int,
    "steps_failed":     int,
    "steps_skipped":    int,
    "total_steps":      int,
    "current_step":     str | None,
    "created_at":       str | None,
    "updated_at":       str | None,
  }

To add a new source (e.g. PostgreSQL, S3, Elasticsearch), subclass this,
implement get_workflow_context(), and register the source_type string in
factory.py.  No other code changes are required.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class WorkflowContextSource(ABC):
    """Fetches workflow execution data for Workflow Ask Mode."""

    @abstractmethod
    async def get_workflow_context(
        self,
        tenant_id: str,
        journey_id: str,
        source_config: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        """
        Return a standardised workflow context dict for the given journey.

        Args:
            tenant_id:     Tenant identifier.
            journey_id:    Journey identifier.
            source_config: Source-specific settings from the tenant config.
            token:         Optional bearer token for authenticated upstream calls.
        """
        ...
