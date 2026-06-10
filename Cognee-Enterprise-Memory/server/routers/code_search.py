"""Repo code-graph retrieval for a collection — via the upstream proxy.

Two synchronous request/response endpoints over a collection's code
graph (built by ``/codify``):

* ``POST /collections/{id}/impact``    — reverse-edge impact traversal
  ("who depends on this symbol/file?"). Fast, graph-only.
* ``POST /collections/{id}/fix-plan``  — impact analysis + one LLM call
  to produce a graph-evidenced, step-by-step fix plan.

EM stays SDK-free: both forward to the upstream cognee server's
``upstream_ext`` wrapper (``/api/v1/code/impact`` and ``/fix-plan``),
which owns all SDK access. The dataset is always the collection's
``name`` (resolved from the public ``EM-DS-NNNNNN`` id), so the caller
never passes it.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from .. import store
from ..upstream import UpstreamError, get_upstream

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["code-search"])


# ── Schemas ───────────────────────────────────────────────────────────
class ImpactTarget(BaseModel):
    """How to identify the seed node(s) for an impact / fix-plan query.

    Resolution priority: exact (file+symbol) → file-only → symbol-only →
    description (CodeSummary vector search). Whether a seed is *required*
    is enforced at the request level (``/impact`` needs one; ``/fix-plan``
    falls back to ``intent``), not on this shared field model.
    """

    file: str | None = Field(
        default=None,
        description="Repo-relative file path (e.g. ``src/auth/login.py``).",
    )
    symbol: str | None = Field(
        default=None,
        description="Function or class name; combined with ``file`` for exact lookup.",
    )
    description: str | None = Field(
        default=None,
        description="Free-text seed hint; used when no file/symbol pair resolves.",
    )

    def has_seed(self) -> bool:
        return bool(self.file or self.symbol or self.description)


class ImpactRequestBody(BaseModel):
    """Body for ``POST /collections/{id}/impact``.

    ``target`` is optional in shape, but impact has no ``intent`` to fall
    back on, so the request is rejected (422) unless ``target`` carries at
    least one of ``file`` / ``symbol`` / ``description``.
    """

    target: ImpactTarget | None = Field(
        default=None,
        description="Seed locator; must set at least one of file/symbol/description.",
    )
    depth: int = Field(default=3, ge=1, le=8, description="Max BFS depth from each seed.")
    max_nodes: int = Field(
        default=50, ge=5, le=200, description="Hard cap on traversed subgraph size."
    )

    @model_validator(mode="after")
    def _need_seed(self) -> "ImpactRequestBody":
        if self.target is None or not self.target.has_seed():
            raise ValueError(
                "impact requires `target` with at least one of "
                "`file`, `symbol`, or `description`."
            )
        return self


class FixPlanRequestBody(BaseModel):
    """Body for ``POST /collections/{id}/fix-plan``.

    ``target`` is optional — when omitted, the planner seeds the impact
    traversal from ``intent`` itself, so a problem statement alone is
    enough to get a plan.
    """

    target: ImpactTarget | None = Field(
        default=None,
        description="Optional seed locator; falls back to `intent` when omitted.",
    )
    intent: str = Field(
        ...,
        min_length=3,
        max_length=4000,
        description="What the user wants to do — drives the generated plan.",
    )
    depth: int = Field(default=3, ge=1, le=8)
    max_nodes: int = Field(default=50, ge=5, le=200)


async def _require_by_id(collection_id: str) -> dict[str, Any]:
    rec = await store.get_by_id(collection_id)
    if not rec:
        raise HTTPException(
            status_code=404, detail=f"collection id {collection_id!r} not found"
        )
    return rec


# ── Impact ────────────────────────────────────────────────────────────
@router.post("/collections/{collection_id}/impact")
async def impact(
    collection_id: str, payload: ImpactRequestBody
) -> dict[str, Any]:
    """Reverse-edge impact analysis over the collection's code graph.

    Returns ``{id, collection, seeds, impacted_files, subgraph}`` — the
    upstream response with the collection identity stamped on top.
    """
    rec = await _require_by_id(collection_id)
    name = rec["name"]

    try:
        result = await get_upstream().code_impact(
            dataset_name=name,
            target=payload.target.model_dump(exclude_none=True),
            depth=payload.depth,
            max_nodes=payload.max_nodes,
        )
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc

    return {"id": collection_id, "collection": name, **result}


# ── Fix plan ──────────────────────────────────────────────────────────
@router.post("/collections/{collection_id}/fix-plan")
async def fix_plan(
    collection_id: str, payload: FixPlanRequestBody
) -> dict[str, Any]:
    """Graph-evidenced fix plan for the collection's code graph.

    Runs impact analysis upstream, then one LLM call to produce a
    structured plan. Returns ``{id, collection, intent, seeds, plan,
    subgraph}``.
    """
    rec = await _require_by_id(collection_id)
    name = rec["name"]

    try:
        result = await get_upstream().code_fix_plan(
            dataset_name=name,
            target=(
                payload.target.model_dump(exclude_none=True)
                if payload.target is not None
                else None
            ),
            intent=payload.intent,
            depth=payload.depth,
            max_nodes=payload.max_nodes,
        )
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc

    return {"id": collection_id, "collection": name, **result}
