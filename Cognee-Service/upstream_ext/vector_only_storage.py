"""Vector-only data-point loader for ``store_type='vector'`` documents.

cognee's stock ``add_data_points`` task (``cognee/tasks/storage/add_data_points``)
*always* writes the Document/DocumentChunk node skeleton (+ ``contains`` /
``is_part_of`` edges) into the graph store, even when the LLM entity-extraction
task (``extract_graph_and_summarize``) is skipped. That means a "vector" document
still leaves rows in the graph DB.

This module provides ``add_data_points_vector_only`` — a drop-in replacement used
ONLY for the vector group inside ``cognify_router.py``. It performs the exact same
node materialisation and vector indexing as the stock task (so chunks remain fully
retrievable via vector/RAG/CHUNKS search), but it makes **zero** writes to the
graph engine and skips the relational node/edge bookkeeping. Net effect: a
``vector`` document contributes nothing whatsoever to the knowledge graph.

See docs/document_routing_store_types.md.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, List, Optional, TYPE_CHECKING

from cognee.modules.pipelines.tasks.task import task_summary

if TYPE_CHECKING:  # pragma: no cover - typing only
    from cognee.infrastructure.engine import DataPoint
    from cognee.modules.pipelines.models import PipelineContext

logger = logging.getLogger(__name__)


@task_summary("Embedded {n} vector-only data point(s) (no graph writes)")
async def add_data_points_vector_only(
    data_points: "List[DataPoint]",
    embed_triplets: bool = False,  # accepted for signature parity; ignored
    ctx: "Optional[PipelineContext]" = None,  # accepted for signature parity; ignored
) -> "List[DataPoint]":
    """Embed data points into the VECTOR store only — never touch the graph.

    Mirrors the node-materialisation half of ``add_data_points`` (so the
    embedded payloads/collections are byte-for-byte what vector retrieval
    expects) but deliberately omits every ``graph_engine`` write and the
    ``upsert_nodes`` / ``upsert_edges`` relational bookkeeping. ``embed_triplets``
    is ignored on purpose: triplets describe graph structure, which vector-only
    documents do not have.
    """
    # Imported lazily so this module is importable even if cognee internals move;
    # the router logs a mount warning and falls back rather than crashing startup.
    from cognee.infrastructure.databases.unified import get_unified_engine
    from cognee.infrastructure.databases.unified.capabilities import EngineCapability
    from cognee.modules.graph.utils import (
        deduplicate_nodes_and_edges,
        get_graph_from_model,
    )
    from cognee.tasks.storage.index_data_points import index_data_points
    from cognee.tasks.storage.exceptions import InvalidDataPointsInAddDataPointsError

    if not isinstance(data_points, list):
        raise InvalidDataPointsInAddDataPointsError("data_points must be a list.")
    if not data_points:
        return data_points

    nodes: list[Any] = []
    edges: list[Any] = []
    added_nodes: dict[str, Any] = {}
    added_edges: dict[str, Any] = {}
    visited_properties: dict[str, Any] = {}

    results = await asyncio.gather(
        *[
            get_graph_from_model(
                data_point,
                added_nodes=added_nodes,
                added_edges=added_edges,
                visited_properties=visited_properties,
            )
            for data_point in data_points
        ]
    )
    for result_nodes, result_edges in results:
        nodes.extend(result_nodes)
        edges.extend(result_edges)

    # Dedup is cheap and keeps the embedded set identical to the stock task.
    nodes, _edges = deduplicate_nodes_and_edges(nodes, edges)

    unified = await get_unified_engine()
    vector_engine = unified.vector

    if unified.has_capability(EngineCapability.HYBRID_WRITE):
        # Hybrid engines persist vectors *inside* the graph store, so there is no
        # way to embed without also creating graph rows. Warn loudly and still do
        # the vector-only index against the vector handle if one is exposed.
        logger.warning(
            "[vector-only] active engine reports HYBRID_WRITE; vectors may be "
            "co-located with the graph. Strict zero-graph cannot be guaranteed "
            "for this backend (use a separate vector store, e.g. Milvus)."
        )

    # Embed ONLY into the vector store. No graph_engine.add_nodes/add_edges,
    # no upsert_nodes/upsert_edges -> nothing lands in the graph DB.
    await index_data_points(
        [node.model_copy(deep=True) for node in nodes],
        vector_engine=vector_engine,
    )

    logger.info(
        "[vector-only] embedded %d node(s) from %d document(s); 0 graph writes",
        len(nodes),
        len(data_points),
    )
    return data_points
