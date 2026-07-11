"""Pluggable memory backend layer.

The router code only ever talks to a :class:`MemoryBackend`. The concrete
implementation (Cognee today, anything else tomorrow) is selected at
startup by the ``EM_MEMORY_BACKEND`` setting and instantiated by
:func:`get_backend`.

To add a new backend (e.g. LightRAG, GraphRAG, your own service):

    1. Create ``server/backends/mything.py`` with a class that subclasses
       :class:`MemoryBackend` and implements every abstract method.
    2. Register it in :data:`_REGISTRY` below.
    3. Set ``EM_MEMORY_BACKEND=mything`` in ``.env``.

No router / store / UI changes required.
"""
from __future__ import annotations

import abc
import logging
from typing import Any, Iterable

logger = logging.getLogger(__name__)


class BackendError(RuntimeError):
    """Raised when the backend returns a non-retryable error.

    ``status`` is an HTTP-style code so the router can pass it straight
    through to the client. Backends that don't speak HTTP should still
    pick a sensible code (404 not-found, 502 transport, etc.).
    """

    def __init__(self, status: int, detail: str):
        super().__init__(f"backend HTTP {status}: {detail[:240]}")
        self.status = status
        self.detail = detail


class MemoryBackend(abc.ABC):
    """The minimum surface every graph-RAG / memory backend must expose.

    Method names are deliberately verb-agnostic of any one vendor.
    Cognee calls them ``add / cognify / improve / visualize``; another
    vendor might call them ``ingest / build / refine / explore``. The
    adapter is responsible for mapping these verbs to its native API.
    """

    name: str = "abstract"

    # ── Lifecycle ─────────────────────────────────────────────────────
    @abc.abstractmethod
    async def close(self) -> None: ...

    # ── Dataset / collection plane ───────────────────────────────────
    @abc.abstractmethod
    async def list_datasets(self) -> list[dict[str, Any]]:
        """Return [{'name': str, 'id': str, ...}, ...]."""

    @abc.abstractmethod
    async def delete_dataset(self, dataset_name: str) -> bool:
        """Idempotent. Return False if the dataset didn't exist."""

    async def delete_file(self, dataset_name: str, filename: str) -> dict[str, Any]:
        """Delete ONE document's vectors + graph from a dataset.

        Backends that support per-document deletion (Cognee-native ``delete_data``)
        remove the file's chunks + owned/orphaned entities/edges while preserving
        shared entities. Backends without this capability return
        ``{"status": "unsupported"}``.
        """
        return {"status": "unsupported", "dataset": dataset_name, "filename": filename}

    # ── Data plane ───────────────────────────────────────────────────
    @abc.abstractmethod
    async def add_files(
        self,
        dataset_name: str,
        files: Iterable[tuple[str, bytes, str]],
        node_set: list[str] | None = None,
    ) -> dict[str, Any]:
        """``files`` = iterable of (filename, content_bytes, content_type).

        ``node_set`` optionally tags every node ingested from this batch with
        one or more NodeSet names (e.g. an ``app_id``), so multiple apps can
        share one dataset and be scoped at query time via ``search(node_name=)``.
        """

    async def add_data_points(
        self,
        dataset_name: str,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
        *,
        run_summaries: bool = False,
    ) -> dict[str, Any]:
        """Write a pre-built structural graph (typed nodes + edges).

        Used by the ``/codify`` path: the caller parses a repo into JSON
        node/edge dicts and the backend persists them as a typed graph.
        Backends without a structural-write capability raise 501.
        """
        raise BackendError(
            501, f"{self.name} backend has no structural add_data_points"
        )

    # ── Graph-build plane ────────────────────────────────────────────
    @abc.abstractmethod
    async def cognify(self, dataset_name: str, *, incremental: bool = True) -> dict[str, Any]:
        """Long-running. Build / refresh the knowledge graph.

        ``incremental`` (default True) reprocesses only new/changed documents
        (Cognee-native ``incremental_loading``); already-built files are skipped.
        """

    async def cognify_routed(
        self,
        dataset_name: str,
        store_types: dict[str, str],
        *,
        default_store_type: str = "vector_graph",
        ontology: tuple[bytes, str | None] | None = None,
        custom_prompt: str | None = None,
        incremental: bool = True,
    ) -> dict[str, Any]:
        """Document structure-aware cognify.

        ``store_types`` maps ``filename -> 'vector' | 'vector_graph'``: ``vector``
        documents are embedded only (graph extraction skipped); ``vector_graph``
        documents run the full pipeline (optionally ontology-guided). Backends
        without routing support fall back to the plain :meth:`cognify`.
        """
        return await self.cognify(dataset_name, incremental=incremental)

    async def sample_dataset_texts(
        self, dataset_name: str, k: int
    ) -> list[tuple[str, bytes]]:
        """Return raw bytes for a random sample of a dataset's documents.

        Used by dataset-level store routing: EM classifies the returned sample
        (``[(filename, content_bytes), ...]``) and majority-votes one store_type
        for the whole dataset. Backends without sampling support return ``[]``
        (the caller then falls back to the configured default store_type).
        """
        return []

    async def improve(self, dataset_name: str) -> dict[str, Any]:
        """Optional refinement pass. Backends without this concept
        return ``{'status': 'skipped'}``."""
        return {"status": "skipped", "reason": f"{self.name} has no improve step"}

    # ── Retrieval plane ──────────────────────────────────────────────
    async def search(
        self,
        dataset_name: str,
        query: str,
        query_type: str = "GRAPH_COMPLETION",
        top_k: int = 10,
        node_name: list[str] | None = None,
        session_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Search a built dataset; return ``[{text, score, metadata}, ...]``.

        ``query_type`` maps to the backend's native retrieval mode
        (cognee: GRAPH_COMPLETION, CHUNKS, RAG_COMPLETION, ...). ``node_name``
        optionally scopes results to one or more NodeSets (e.g. an ``app_id``);
        when omitted the search spans the whole dataset. ``session_id``
        optionally enables conversational/short-term memory: reusing the same
        id across calls lets the backend answer follow-ups using prior turns
        (cognee: requires caching + a session-aware completion type). Backends
        without a retrieval surface raise 501.
        """
        raise BackendError(501, f"{self.name} backend has no search")

    async def code_impact(
        self,
        dataset_name: str,
        target: dict[str, Any],
        depth: int = 3,
        max_nodes: int = 50,
    ) -> dict[str, Any]:
        """Reverse-edge code-graph impact for a repo dataset.

        Backends without a code-graph wrapper raise 501.
        """
        raise BackendError(501, f"{self.name} backend has no code_impact")

    async def code_fix_plan(
        self,
        dataset_name: str,
        target: dict[str, Any] | None,
        intent: str,
        depth: int = 3,
        max_nodes: int = 50,
    ) -> dict[str, Any]:
        """Graph-evidenced fix plan for a repo dataset.

        Backends without a code-graph wrapper raise 501.
        """
        raise BackendError(501, f"{self.name} backend has no code_fix_plan")

    async def get_chunk_duplicates(
        self,
        dataset_name: str,
        *,
        threshold: float = 0.92,
        min_chars: int = 0,
        limit: int = 2000,
    ) -> dict[str, Any]:
        """Semantic near-duplicate chunk clusters for a dataset.

        The backend embeds + clusters chunks server-side and returns ONLY the
        clusters (not embeddings), so this scales to large datasets:
        ``{'count', 'compared', 'model', 'truncated', 'clusters': [{'max_score',
        'members': [{id, file_path, chunk_index, text}]}]}``. Powers the
        semantic near-duplicate detector. Backends without this surface raise
        501 (the detector then degrades to a no-op).
        """
        raise BackendError(501, f"{self.name} backend has no get_chunk_duplicates")

    @abc.abstractmethod
    async def get_graph_json(self, dataset_name: str) -> dict[str, Any]:
        """Return ``{'subgraph': {'nodes': [...], 'edges': [...]}}``."""

    async def get_graph_html(self, dataset_name: str) -> str:
        """Optional. Default: render a tiny HTML wrapping get_graph_json."""
        raise BackendError(501, f"{self.name} has no HTML visualizer")


# ── Backend registry & factory ───────────────────────────────────────
_REGISTRY: dict[str, str] = {
    # name → "module:ClassName" (lazy-imported so missing deps don't break startup)
    "cognee": "server.backends.cognee:CogneeBackend",
    # "lightrag": "server.backends.lightrag:LightRAGBackend",
    # "graphrag": "server.backends.graphrag:GraphRAGBackend",
}

_instance: MemoryBackend | None = None


def _resolve(name: str) -> type[MemoryBackend]:
    spec = _REGISTRY.get(name)
    if not spec:
        raise BackendError(
            500, f"unknown backend {name!r}; registered: {sorted(_REGISTRY)}"
        )
    mod_path, cls_name = spec.split(":", 1)
    import importlib
    mod = importlib.import_module(mod_path)
    return getattr(mod, cls_name)


def get_backend() -> MemoryBackend:
    """Process-wide singleton — selected by ``settings.memory_backend``."""
    global _instance
    if _instance is None:
        from ..config import settings
        cls = _resolve(settings.memory_backend)
        logger.info("instantiating memory backend: %s (%s)", settings.memory_backend, cls.__name__)
        _instance = cls()
    return _instance


async def shutdown_backend() -> None:
    global _instance
    if _instance is not None:
        await _instance.close()
        _instance = None
