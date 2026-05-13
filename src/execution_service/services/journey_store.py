"""
Journey Store Service
=====================

Thin facade over the Temporal client for journey CRUD operations.
Provides a clean API for routers without exposing Temporal internals.
"""

import logging
from typing import Any

from execution_service.core.temporal_client import ExecutionServiceTemporalClient

logger = logging.getLogger(__name__)


class JourneyStoreService:
    """
    Service layer for journey lifecycle management.

    All state is persisted in Temporal workflow state — no external DB.
    """

    def __init__(self, temporal_client: ExecutionServiceTemporalClient) -> None:
        self._client = temporal_client

    async def create_journey(
        self,
        tenant_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a new journey and return journey_id + metadata."""
        journey_id = await self._client.create_journey(
            tenant_id=tenant_id,
            payload=payload,
        )
        logger.info(f"Journey created: {journey_id} for tenant {tenant_id}")
        return {"journey_id": journey_id}

    async def update_journey(
        self,
        tenant_id: str,
        journey_id: str,
        payload: dict[str, Any],
    ) -> None:
        """Update an existing journey's payload."""
        await self._client.update_journey_payload(
            tenant_id=tenant_id,
            journey_id=journey_id,
            payload=payload,
        )
        logger.info(f"Journey updated: {journey_id}")

    async def get_journey_state(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> dict[str, Any]:
        """Get current journey execution state."""
        return await self._client.get_journey_state(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )

    async def get_journey_payload(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> dict[str, Any]:
        """Get the stored journey payload."""
        return await self._client.get_journey_payload(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )

    async def cancel_journey(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> None:
        """Cancel a journey and its execution workflow."""
        await self._client.cancel_journey(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )
        logger.info(f"Journey cancelled: {journey_id}")

    async def get_all_step_results(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> dict[str, dict[str, Any]]:
        """Get all step results for a journey."""
        return await self._client.get_all_step_results(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )

    async def get_step_result(
        self,
        tenant_id: str,
        journey_id: str,
        step_id: str,
    ) -> dict[str, Any] | None:
        """Get result for a specific step."""
        return await self._client.get_step_result(
            tenant_id=tenant_id,
            journey_id=journey_id,
            step_id=step_id,
        )

    async def update_step_output(
        self,
        tenant_id: str,
        journey_id: str,
        step_id: str,
        output: str,
    ) -> None:
        """Update a completed step's output text in Temporal workflows."""
        await self._client.update_step_output(
            tenant_id=tenant_id,
            journey_id=journey_id,
            step_id=step_id,
            output=output,
        )
