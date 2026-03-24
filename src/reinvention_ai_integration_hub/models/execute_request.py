"""Request model for the direct execute endpoint."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ExecuteRequest(BaseModel):
    """
    Request body for POST /v1/execute/stream.

    workflow_id must reference a workflow in APPROVED state.

    step_selection restricts which subset of the plan to run:
      - { "phases": [1] }           — run a single phase by 1-based number
      - { "step_ids": ["Step: 1"] } — run a single step by its raw stepNumber string
      - None                        — run the full plan

    The step_ids format uses the raw stepNumber string exactly as stored in the
    agent-matching payload (e.g. "Step: 1"), which maps 1-to-1 to the step_id
    the normalizer assigns — no translation needed.
    """

    workflow_id: str
    step_selection: dict[str, Any] | None = None
