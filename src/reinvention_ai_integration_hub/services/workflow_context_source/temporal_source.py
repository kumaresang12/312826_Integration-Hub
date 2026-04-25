"""
Temporal workflow context source.

Fetches workflow context by calling the execution service's
GET /v1/journeys/{journey_id}/context endpoint via the shared
ExecutionServiceClient.  This is the default source_type="temporal".

To add a different source (PostgreSQL, S3, …) create a new module
in this package, subclass WorkflowContextSource, and register it in
factory.py — no changes needed here.
"""

from __future__ import annotations

import logging
from typing import Any

from services.execution_service_client import get_execution_service_client

from .base import WorkflowContextSource

logger = logging.getLogger(__name__)


class TemporalWorkflowContextSource(WorkflowContextSource):
    """Fetches workflow context from the execution service (Temporal-backed)."""

    async def get_workflow_context(
        self,
        tenant_id: str,
        journey_id: str,
        source_config: dict[str, Any],
        token: str | None = None,
    ) -> dict[str, Any]:
        client = get_execution_service_client()
        try:
            ctx = await client.get_journey_context(
                tenant_id=tenant_id,
                journey_id=journey_id,
                token=token,
            )
            logger.info(
                "[WORKFLOW_CTX] Temporal context fetched for journey=%s status=%s steps=%d/%d",
                journey_id,
                ctx.get("status"),
                ctx.get("steps_completed", 0),
                ctx.get("total_steps", 0),
            )
            return ctx
        except Exception as e:
            logger.error(
                "[WORKFLOW_CTX] Failed to fetch Temporal context for journey=%s: %s",
                journey_id,
                e,
            )
            return {}
