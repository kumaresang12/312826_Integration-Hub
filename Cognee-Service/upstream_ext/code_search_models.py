"""Pydantic request/response models for the code-retrieval wrapper.

Ported from ``Cognee-CodeGraph/app/models`` (requests.py + responses.py),
trimmed to just the impact + fix-plan surface used by the upstream_ext
endpoints. The required ``visualization_url`` field is intentionally
dropped — there is no subgraph-viz endpoint upstream, so callers get the
subgraph inline (``subgraph.nodes`` / ``subgraph.edges``) instead.
"""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


# ── Requests ───────────────────────────────────────────────────────────
class ImpactTarget(BaseModel):
    """How to identify the seed node(s) for an impact query.

    Three modes, in priority order:

    1. ``file`` + ``symbol`` — exact match against the symbol table.
    2. ``file`` only — all symbols defined in that file become seeds.
    3. ``description`` — free-text hint, resolved via vector search over
       ``CodeSummary_text``.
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


class ImpactRequest(BaseModel):
    """Body for ``POST /api/v1/code/impact``.

    ``target`` is optional in shape; the route rejects (400) a request
    that carries no seed (no ``file`` / ``symbol`` / ``description``),
    since impact has no free-text fallback.
    """

    dataset_name: str = Field(..., min_length=1)
    target: ImpactTarget | None = None
    depth: int = Field(default=3, ge=1, le=8)
    max_nodes: int = Field(default=50, ge=5, le=200)


class FixPlanRequest(BaseModel):
    """Body for ``POST /api/v1/code/fix-plan``.

    ``target`` is optional: when omitted (or empty) the planner seeds the
    impact traversal from ``intent`` itself (free-text, resolved via the
    ``CodeSummary`` vector index), so callers can ask for a plan with just
    a problem statement.
    """

    dataset_name: str = Field(..., min_length=1)
    target: ImpactTarget | None = Field(
        default=None,
        description=(
            "Optional seed locator. If omitted, `intent` is used as the "
            "free-text seed description."
        ),
    )
    intent: str = Field(..., min_length=3, max_length=4000)
    depth: int = Field(default=3, ge=1, le=8)
    max_nodes: int = Field(default=50, ge=5, le=200)


# ── Subgraph shape (shared by /impact and /fix-plan) ───────────────────
class SubgraphNode(BaseModel):
    id: str
    type: str
    name: str
    file_path: str | None = None
    language: str | None = None
    role: str = "impacted"  # "seed" | "impacted"
    distance: int = 0
    source_preview: str | None = None


class SubgraphEdge(BaseModel):
    source: str
    target: str
    type: str  # calls | imports | inherits | references | defines | ...
    ambiguous: bool = False


class Subgraph(BaseModel):
    nodes: List[SubgraphNode] = Field(default_factory=list)
    edges: List[SubgraphEdge] = Field(default_factory=list)


class ImpactedFile(BaseModel):
    file_path: str
    language: str | None = None
    hit_count: int = 1
    min_distance: int = 1


class ImpactResponse(BaseModel):
    """Body of ``POST /api/v1/code/impact`` (subgraph returned inline)."""

    dataset_name: str
    seeds: List[SubgraphNode] = Field(default_factory=list)
    impacted_files: List[ImpactedFile] = Field(default_factory=list)
    subgraph: Subgraph


# ── Fix plan ───────────────────────────────────────────────────────────
class FixStep(BaseModel):
    file: str
    symbol: str | None = None
    edit_description: str
    rationale: str
    impact_edge_path: List[str] = Field(
        default_factory=list,
        description="Chain of node IDs from a seed to this step's file.",
    )


class FixPlan(BaseModel):
    summary: str
    steps: List[FixStep] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    test_strategy: str = ""


class FixPlanResponse(BaseModel):
    """Body of ``POST /api/v1/code/fix-plan`` (subgraph returned inline)."""

    dataset_name: str
    intent: str
    seeds: List[SubgraphNode] = Field(default_factory=list)
    plan: FixPlan
    subgraph: Subgraph
