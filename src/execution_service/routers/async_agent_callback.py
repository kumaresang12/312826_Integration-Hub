"""Webhook receiver for asynchronous agent progress and completion callbacks."""

import logging
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from execution_service.routers.execute import _get_execution_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/async-agent", tags=["async-agent"])


class AsyncAgentCallback(BaseModel):
    workflow_id: str = Field(min_length=1)
    run_id: str | None = None
    step_id: str = Field(min_length=1)
    agent_id: str = Field(min_length=1)
    tool_index: int = Field(default=0, ge=0)
    event_type: Literal["progress", "hitl"] = "progress"
    status: Literal["processing", "completed", "success", "failed", "error"]
    progress: int = Field(ge=0, le=100)
    message: str | None = None
    output: str | None = None
    output_data: dict[str, Any] = Field(default_factory=dict)
    data: dict[str, Any] = Field(default_factory=dict)


@router.post("/callback", status_code=status.HTTP_202_ACCEPTED)
async def receive_async_agent_callback(callback: AsyncAgentCallback) -> dict[str, Any]:
    """Store a callback event and resume its paused step when terminal."""
    client = _get_execution_client()
    payload = callback.model_dump(mode="json")
    try:
        await client.send_async_agent_callback(
            workflow_id=callback.workflow_id,
            run_id=callback.run_id,
            payload=payload,
        )
    except Exception as exc:
        logger.error(
            "Failed async callback for workflow=%s run=%s: %s",
            callback.workflow_id,
            callback.run_id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to deliver callback to the execution workflow.",
        ) from exc

    return {
        "accepted": True,
        "workflow_id": callback.workflow_id,
        "run_id": callback.run_id,
        "progress": callback.progress,
    }