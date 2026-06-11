"""Request model for the direct execute endpoint."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ExecuteRequest(BaseModel):
    """
    Request body for POST /v1/execute/stream.

    workflow_id must reference a workflow in APPROVED state.

    step_selection restricts which subset of the plan to run.
    Accepted formats (all equivalent — the service normalises them):
      - { "phases": ["1"] }          — run Phase 1 by number
      - { "phases": ["Discovery"] }  — run a named phase
      - { "step_ids": ["18"] }       — run step 18 (plain number, preferred)
      - { "step_ids": ["Step: 18"] } — same step using raw stepNumber format
      - None                         — run the full plan
    """

    workflow_id: str
    step_selection: dict[str, Any] | None = None
