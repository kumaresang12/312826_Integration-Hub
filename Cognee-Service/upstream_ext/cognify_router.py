"""HTTP wrapper for document structure-aware cognify (per-document routing).

Mounted onto the upstream cognee FastAPI app by ``run_upstream_cognee.py``
alongside the code/chunks wrappers. Enterprise-Memory classifies each uploaded
document at ingest (``vector`` for tabular/record/structured data, ``vector_graph``
for entity-rich prose) and POSTs that decision map here. This endpoint then runs
cognee's pipeline twice over disjoint subsets of the dataset's ``Data`` items:

* ``vector_graph`` documents  → the FULL default pipeline
                                (classify -> chunk -> extract_graph_and_summarize
                                 -> add_data_points), optionally ontology-guided.
* ``vector`` documents        → a REDUCED pipeline that drops the graph-extraction
                                (and dlt FK-edge) tasks AND swaps the loader for a
                                vector-only one, so chunks are embedded but NOTHING
                                (not even the Document/DocumentChunk skeleton) is
                                written to the graph store — strict zero-graph.

Because cognee always embeds chunks, ``vector`` documents stay fully retrievable by
vector/RAG/CHUNKS search; they just don't add entity-graph structure (which is the
point — it doesn't help tabular data and costs LLM calls). See
docs/document_routing_store_types.md.

Contract (POST /api/v1/cognify/routed)::

    {
      "dataset_name": "EM-DS-230301",
      "store_types": {"prices.csv": "vector", "charter.pdf": "vector_graph"},
      "default_store_type": "vector_graph",
      "ontology_b64": "<base64 RDF/OWL/TTL>" | null,
      "ontology_format": "xml" | "turtle" | "n3" | null,
      "custom_prompt": "..." | null,
      "incremental_loading": true
    }
"""

from __future__ import annotations

import asyncio
import base64
import logging
import os
import tempfile
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from cognee.modules.users.methods import get_authenticated_user

logger = logging.getLogger(__name__)

# rdflib auto-detects the parse format from a file's extension, so map the
# stored ontology_format hint to the right suffix for the temp file we hand it.
_ONTOLOGY_EXT = {
    "turtle": ".ttl", "ttl": ".ttl",
    "n3": ".n3", "nt": ".nt",
    "xml": ".owl", "rdf": ".rdf", "owl": ".owl", "application/rdf+xml": ".owl",
}

router = APIRouter(prefix="/api/v1/cognify", tags=["cognify"])

# Cognify mutates process-global DB context per dataset; serialize routed runs
# (each runs the pipeline twice) to avoid interleaving across requests.
_ROUTE_LOCK = asyncio.Lock()

# Tasks removed from the default pipeline for ``vector`` (embed-only) documents.
# extract_graph_and_summarize -> no LLM entity/relationship extraction.
# extract_dlt_fk_edges        -> no structured FK edges.
# add_data_points             -> REPLACED (not just dropped) with a vector-only
#                                loader so the Document/DocumentChunk skeleton is
#                                NOT written to the graph store (strict zero-graph).
_DROP_FOR_VECTOR = {"extract_graph_and_summarize", "extract_dlt_fk_edges"}
_ADD_DATA_POINTS = "add_data_points"

_VECTOR = "vector"
_VECTOR_GRAPH = "vector_graph"


def _build_vector_tasks(graph_tasks: list) -> list:
    """Derive the embed-only task list from the full graph task list.

    Drops the graph-extraction tasks and swaps ``add_data_points`` for the
    vector-only loader (same chunk embedding, zero graph writes). If the
    vector-only task can't be imported, falls back to merely dropping the graph
    tasks (chunks still embed; a minimal Document/DocumentChunk skeleton remains
    in the graph — the pre-strict behaviour).
    """
    from cognee.modules.pipelines.tasks.task import Task

    try:
        from upstream_ext.vector_only_storage import add_data_points_vector_only
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "[COGNIFY-ROUTED] vector-only loader unavailable (%s); vector docs "
            "keep the Document/DocumentChunk graph skeleton.", exc,
        )
        add_data_points_vector_only = None

    vector_tasks: list = []
    for t in graph_tasks:
        fname = getattr(getattr(t, "executable", None), "__name__", "")
        if fname in _DROP_FOR_VECTOR:
            continue
        if fname == _ADD_DATA_POINTS and add_data_points_vector_only is not None:
            # Preserve the original batch_size so embedding behaviour matches.
            batch = (getattr(t, "task_config", None) or {}).get("batch_size", 1)
            vector_tasks.append(
                Task(add_data_points_vector_only, task_config={"batch_size": batch})
            )
            continue
        vector_tasks.append(t)
    return vector_tasks


class RoutedCognifyRequest(BaseModel):
    dataset_name: str
    # filename -> "vector" | "vector_graph"
    store_types: dict[str, str] = Field(default_factory=dict)
    default_store_type: str = _VECTOR_GRAPH
    ontology_b64: str | None = None
    ontology_format: str | None = None
    custom_prompt: str | None = None
    incremental_loading: bool = True


def _norm_store_type(value: str | None, default: str) -> str:
    v = (value or "").strip().lower()
    if v in ("vector", "vector_only"):
        return _VECTOR
    if v in ("vector_graph", "graph", "both", "vector+graph"):
        return _VECTOR_GRAPH
    return default


def _data_keys(data: Any) -> set[str]:
    """Candidate filename keys for one cognee ``Data`` row (lower-cased)."""
    keys: set[str] = set()
    name = getattr(data, "name", None)
    ext = getattr(data, "extension", None)
    loc = getattr(data, "raw_data_location", None)
    if name:
        keys.add(str(name))
        if ext:
            keys.add(f"{name}.{str(ext).lstrip('.')}")
    if loc:
        base = os.path.basename(str(loc))
        keys.add(base)
        keys.add(os.path.splitext(base)[0])
    return {k.lower() for k in keys if k}


def _decision_for(data: Any, norm_map: dict[str, str], default: str) -> str:
    # Prefer the most specific (longest) matching key so an exact filename match
    # ("employee_salaries.csv") wins over a stem match ("employee_salaries").
    for k in sorted(_data_keys(data), key=len, reverse=True):
        if k in norm_map:
            return norm_map[k]
    return default


async def _run_group(tasks: list, data: list, dataset_id, user, incremental: bool) -> dict[str, Any]:
    """Run one pipeline pass over a data subset; collect terminal run info."""
    from cognee.modules.pipelines import run_pipeline

    if not data:
        return {"datasets": 0, "runs": []}
    runs: list[str] = []
    # Pass the explicit data subset so run_pipeline does NOT re-fetch the whole
    # dataset (run_pipeline_per_dataset only fetches when ``data`` is falsy).
    async for run_info in run_pipeline(
        tasks=tasks,
        data=data,
        datasets=[dataset_id],
        user=user,
        pipeline_name="cognify_pipeline",
        use_pipeline_cache=False,
        incremental_loading=incremental,
    ):
        runs.append(type(run_info).__name__)
    return {"datasets": 1, "runs": runs}


@router.post("/routed")
async def cognify_routed(
    payload: RoutedCognifyRequest,
    user=Depends(get_authenticated_user),
) -> dict[str, Any]:
    """Cognify a dataset with per-document vector vs vector+graph routing."""
    from cognee.api.v1.cognify.cognify import get_default_tasks
    from cognee.modules.data.methods import get_authorized_dataset_by_name
    from cognee.modules.data.methods.get_dataset_data import get_dataset_data

    default = _norm_store_type(payload.default_store_type, _VECTOR_GRAPH)
    # Map EM filenames -> decision. cognee stores Data.name WITHOUT the extension
    # (e.g. "employee_salaries.csv" -> name="employee_salaries"), so ALSO index
    # each decision by its extension-less stem so the per-file decision matches
    # even when Data.extension is unset (otherwise it falls back to `default`).
    norm_map: dict[str, str] = {}
    for fn, st in (payload.store_types or {}).items():
        decision = _norm_store_type(st, default)
        key = (fn or "").lower()
        if not key:
            continue
        norm_map[key] = decision
        stem = os.path.splitext(key)[0]
        if stem and stem not in norm_map:
            norm_map[stem] = decision

    # ── Build the ontology config (graph docs only) ────────────────────
    # IMPORTANT: RDFLibOntologyResolver hardcodes format="xml" when given a
    # file-like object, so a turtle/.ttl ontology fails to parse there. We write
    # the bytes to a temp file with the correct extension and pass the PATH —
    # rdflib then auto-detects the format from the extension.
    config_to_use = None
    onto_tmp_path: str | None = None
    if payload.ontology_b64:
        try:
            raw = base64.b64decode(payload.ontology_b64)
            fmt = (payload.ontology_format or "xml").strip().lower()
            suffix = _ONTOLOGY_EXT.get(fmt, ".owl")
            fd, onto_tmp_path = tempfile.mkstemp(suffix=suffix, prefix="em_ontology_")
            with os.fdopen(fd, "wb") as fh:
                fh.write(raw)
            from cognee.modules.ontology.rdf_xml.RDFLibOntologyResolver import (
                RDFLibOntologyResolver,
            )

            resolver = RDFLibOntologyResolver(ontology_file=onto_tmp_path)
            if getattr(resolver, "graph", None) is None:
                logger.warning(
                    "[COGNIFY-ROUTED] ontology parsed to an empty graph (format=%s); "
                    "skipping ontology guidance.", fmt,
                )
                config_to_use = None
            else:
                config_to_use = {"ontology_config": {"ontology_resolver": resolver}}
        except Exception as exc:  # noqa: BLE001 — ontology is best-effort
            logger.warning("[COGNIFY-ROUTED] ontology load failed: %s", exc)
            config_to_use = None
        finally:
            # The resolver parsed the file into memory in __init__; drop the temp.
            if onto_tmp_path:
                try:
                    os.unlink(onto_tmp_path)
                except OSError:
                    pass

    async with _ROUTE_LOCK:
        dataset = await get_authorized_dataset_by_name(payload.dataset_name, user, "write")
        if dataset is None:
            raise HTTPException(
                status_code=404,
                detail=f"dataset {payload.dataset_name!r} not found or not writable",
            )

        data_items = await get_dataset_data(dataset_id=dataset.id)
        if not data_items:
            return {
                "status": "ok",
                "dataset": payload.dataset_name,
                "documents": 0,
                "vector": 0,
                "vector_graph": 0,
            }

        # Partition the dataset's documents by their routing decision.
        logger.info(
            "[COGNIFY-ROUTED] store_type map keys=%s default=%s",
            sorted(norm_map.keys()), default,
        )
        graph_group: list = []
        vector_group: list = []
        for d in data_items:
            decision = _decision_for(d, norm_map, default)
            logger.info(
                "[COGNIFY-ROUTED] doc name=%r ext=%r keys=%s -> %s",
                getattr(d, "name", None), getattr(d, "extension", None),
                sorted(_data_keys(d)), decision,
            )
            if decision == _VECTOR:
                vector_group.append(d)
            else:
                graph_group.append(d)

        # Build the two task lists. The reduced list reuses the default tasks'
        # configs (chunk size, batch size, embedder) minus graph extraction, so
        # vector docs are embedded identically — just without the entity graph.
        graph_tasks = await get_default_tasks(
            user=user, config=config_to_use, custom_prompt=payload.custom_prompt
        )
        # vector docs: embed chunks only, ZERO graph writes (strict vector-only).
        vector_tasks = _build_vector_tasks(graph_tasks)

        graph_run = await _run_group(
            graph_tasks, graph_group, dataset.id, user, payload.incremental_loading
        )
        vector_run = await _run_group(
            vector_tasks, vector_group, dataset.id, user, payload.incremental_loading
        )

    logger.info(
        "[COGNIFY-ROUTED] dataset=%s documents=%d vector=%d vector_graph=%d ontology=%s",
        payload.dataset_name,
        len(data_items),
        len(vector_group),
        len(graph_group),
        bool(config_to_use),
    )
    return {
        "status": "ok",
        "dataset": payload.dataset_name,
        "documents": len(data_items),
        "vector": len(vector_group),
        "vector_graph": len(graph_group),
        "ontology_applied": bool(config_to_use),
        "graph_run": graph_run,
        "vector_run": vector_run,
    }
