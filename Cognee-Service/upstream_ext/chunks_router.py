"""HTTP wrapper over cognee's SDK-only chunk access — semantic near-dup.

Mounted onto the upstream cognee FastAPI app by ``run_upstream_cognee.py``
(alongside the structural code-graph wrapper). This is the SINGLE place the
chunk path touches the cognee SDK; Enterprise-Memory (and any sibling) reaches
it over plain HTTP and stays SDK-free.

Purpose: find near-duplicate CONTENT in a dataset — chunks whose embeddings are
highly similar (cosine >= threshold), within or across files. This catches
paraphrased / re-formatted / lightly-edited copies that Cognee's content-hash
dedup (byte-identical only) leaves in the graph.

Design (important for scale): the similarity is computed HERE and only the
resulting clusters are returned — NOT the embeddings. Embeddings for a large
dataset are 100s of MB; shipping them to EM and re-computing there does not
scale to a multi-dataset scan. We embed (cognee's own engine, same model as
cognify) and cluster server-side, returning a few KB of clusters.

Why re-embed instead of reading stored vectors: cognee's ``VectorDBInterface``
has no exhaustive "scan all vectors" API (``search`` is ANN/top-k; Milvus
``retrieve`` omits the vector), so we re-embed the chunk texts. Identical text →
identical vector, so the result matches the cognify-time index.

Contract (POST /api/v1/chunks/duplicates)::

    { "dataset_name": "EM-DS-230301", "threshold": 0.92,
      "min_chars": 80, "limit": 2000, "snippet_chars": 200 }

Response::

    { "dataset": "...", "count": N, "compared": M, "dim": 3072,
      "model": "openai/...", "threshold": 0.92, "truncated": false,
      "clusters": [ { "max_score": 0.97,
                      "members": [ {"id","file_path","chunk_index","text"} ] } ] }
"""

from __future__ import annotations

import asyncio
import logging
import math
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from cognee.modules.users.methods import get_authenticated_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/chunks", tags=["chunks"])

# Same rationale as the code wrapper: ``set_database_global_context_variables``
# mutates a process-global ContextVar + cognee's cached engine factories, so
# reads through it must be serialized.
_READ_LOCK = asyncio.Lock()


class ChunkDuplicatesRequest(BaseModel):
    dataset_name: str
    # Cosine similarity at/above which two chunks are near-duplicates.
    threshold: float = Field(default=0.92, ge=0.0, le=1.0)
    # Skip chunks shorter than this many characters (headers / boilerplate).
    min_chars: int = Field(default=0, ge=0)
    # Hard cap on chunks compared (pairwise cosine is O(n²)). 0 = no cap.
    limit: int = Field(default=2000, ge=0)
    # Per-member text length returned for evidence (keeps payload small).
    snippet_chars: int = Field(default=200, ge=0)


def _coerce_node(raw: Any) -> tuple[str | None, dict[str, Any]]:
    """Normalise a per-adapter graph node into ``(id, properties)``."""
    if isinstance(raw, tuple) and len(raw) >= 2:
        node_id, props = raw[0], raw[1]
        props = props if isinstance(props, dict) else {}
    elif isinstance(raw, dict):
        node_id = raw.get("id") or raw.get("node_id")
        props = raw
    else:
        node_id = getattr(raw, "id", None)
        if hasattr(raw, "model_dump"):
            try:
                props = raw.model_dump()
            except Exception:  # noqa: BLE001
                props = {}
        else:
            props = getattr(raw, "__dict__", {}) or {}
    if node_id is None:
        return None, {}
    return str(node_id), props if isinstance(props, dict) else {}


async def _document_chunk_nodes(dataset_name: str, user: Any) -> list[dict[str, Any]]:
    """Return every DocumentChunk's ``{id, text, file_path, chunk_index}``.

    Uses ``get_filtered_graph_data`` (cognee's LexicalRetriever path); falls
    back to a full ``get_graph_data`` + type filter for adapters lacking it.
    """
    from cognee.context_global_variables import set_database_global_context_variables
    from cognee.infrastructure.databases.graph import get_graph_engine
    from cognee.modules.data.methods import get_authorized_dataset_by_name

    async with _READ_LOCK:
        dataset = await get_authorized_dataset_by_name(dataset_name, user, "read")
        if dataset is None:
            raise LookupError(f"Dataset {dataset_name!r} not found or not readable.")
        async with set_database_global_context_variables(dataset.id, user.id):
            graph = await get_graph_engine()
            try:
                raw_nodes, _ = await graph.get_filtered_graph_data(
                    [{"type": ["DocumentChunk"]}]
                )
            except (AttributeError, NotImplementedError):
                raw_nodes, _ = await graph.get_graph_data()

    out: list[dict[str, Any]] = []
    for raw in raw_nodes:
        nid, props = _coerce_node(raw)
        if not nid:
            continue
        ntype = str(props.get("type") or props.get("node_type") or "")
        if ntype and ntype != "DocumentChunk":
            continue
        text = props.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        out.append({
            "id": nid,
            "text": text,
            "file_path": props.get("file_path") or props.get("source_file"),
            "chunk_index": props.get("chunk_index"),
        })
    return out


async def _embed(texts: list[str]) -> tuple[list[list[float]], str, int]:
    """Embed texts with cognee's configured engine. Returns (vectors, model, dim)."""
    try:
        from cognee.infrastructure.databases.vector.embeddings import (
            get_embedding_engine,
        )
        engine = get_embedding_engine()
    except Exception:  # noqa: BLE001 — fall back to the vector engine's embedder
        from cognee.infrastructure.databases.vector import get_vector_engine
        engine = get_vector_engine().embedding_engine

    raw = await engine.embed_text(texts)
    vectors = [[float(x) for x in vec] for vec in raw]
    model = str(getattr(engine, "model", "") or "")
    dim = len(vectors[0]) if vectors else int(getattr(engine, "dimensions", 0) or 0)
    return vectors, model, dim


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _pairs_above(vectors: list[list[float]], threshold: float) -> list[tuple[int, int, float]]:
    """All (i<j, score) pairs with cosine >= threshold (numpy, pure-Python fallback)."""
    n = len(vectors)
    if n < 2:
        return []
    try:
        import numpy as np

        M = np.asarray(vectors, dtype="float32")
        norms = np.linalg.norm(M, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        M = M / norms
        sims = M @ M.T
        iu = np.triu_indices(n, k=1)
        scores = sims[iu]
        keep = np.nonzero(scores >= threshold)[0]
        return [(int(iu[0][k]), int(iu[1][k]), float(scores[k])) for k in keep]
    except Exception:  # noqa: BLE001
        normed: list[list[float]] = []
        for v in vectors:
            s = math.sqrt(sum(x * x for x in v))
            normed.append([x / s for x in v] if s else list(v))
        pairs: list[tuple[int, int, float]] = []
        for i in range(n):
            for j in range(i + 1, n):
                score = sum(a * b for a, b in zip(normed[i], normed[j]))
                if score >= threshold:
                    pairs.append((i, j, score))
        return pairs


def _cluster(
    chunks: list[dict[str, Any]],
    vectors: list[list[float]],
    threshold: float,
    snippet_chars: int,
) -> list[dict[str, Any]]:
    """Transitively group near-duplicate chunks → compact cluster dicts."""
    pairs = _pairs_above(vectors, threshold)
    if not pairs:
        return []
    uf = _UnionFind(len(chunks))
    score_by_root: dict[int, float] = {}
    for i, j, s in pairs:
        uf.union(i, j)
    for i, j, s in pairs:
        r = uf.find(i)
        score_by_root[r] = max(score_by_root.get(r, 0.0), s)
    by_root: dict[int, list[int]] = {}
    for idx in range(len(chunks)):
        by_root.setdefault(uf.find(idx), []).append(idx)

    clusters: list[dict[str, Any]] = []
    for root, members in by_root.items():
        if len(members) < 2:
            continue
        clusters.append({
            "max_score": round(score_by_root.get(root, 0.0), 4),
            "members": [{
                "id": chunks[i]["id"],
                "file_path": chunks[i].get("file_path"),
                "chunk_index": chunks[i].get("chunk_index"),
                "text": (chunks[i]["text"][:snippet_chars] if snippet_chars else ""),
            } for i in members],
        })
    clusters.sort(key=lambda c: (len(c["members"]), c["max_score"]), reverse=True)
    return clusters


@router.post("/duplicates")
async def chunk_duplicates(
    payload: ChunkDuplicatesRequest,
    user=Depends(get_authenticated_user),
) -> dict[str, Any]:
    """Semantic near-duplicate clusters for a dataset's DocumentChunks.

    Embeds + clusters server-side; returns only the clusters (no vectors).

    Status mapping mirrors the code wrapper:
      * 404 — dataset not found / not readable.
      * 502 — graph fetch or embedding failed.
    """
    try:
        chunks = await _document_chunk_nodes(payload.dataset_name, user)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("[CHUNKS] graph fetch failed for %s", payload.dataset_name)
        raise HTTPException(status_code=502, detail=f"chunk fetch failed: {exc}") from exc

    total = len(chunks)
    if payload.min_chars > 0:
        chunks = [c for c in chunks if len(c["text"].strip()) >= payload.min_chars]

    truncated = False
    if payload.limit and len(chunks) > payload.limit:
        chunks = chunks[: payload.limit]
        truncated = True

    clusters: list[dict[str, Any]] = []
    model, dim = "", 0
    if len(chunks) >= 2:
        try:
            vectors, model, dim = await _embed([c["text"] for c in chunks])
        except Exception as exc:  # noqa: BLE001
            logger.exception("[CHUNKS] embedding failed for %s", payload.dataset_name)
            raise HTTPException(status_code=502, detail=f"embedding failed: {exc}") from exc
        clusters = _cluster(chunks, vectors, payload.threshold, payload.snippet_chars)

    logger.info(
        "[CHUNKS] dataset=%s total=%d compared=%d clusters=%d dim=%d truncated=%s",
        payload.dataset_name, total, len(chunks), len(clusters), dim, truncated,
    )
    return {
        "dataset": payload.dataset_name,
        "count": total,
        "compared": len(chunks),
        "dim": dim,
        "model": model,
        "threshold": payload.threshold,
        "truncated": truncated,
        "clusters": clusters,
    }
