"""Collections + knowledge-graph HTTP API.

Talks DIRECTLY to upstream Cognee — no proxy hop. Local JSON store
holds the rich collection metadata (description, visibility, etc.)
that upstream Cognee doesn't track natively.
"""
from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Literal

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, field_validator

from .. import store
from ..upstream import UpstreamError, get_upstream

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["collections"])

_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


# ── Schemas ───────────────────────────────────────────────────────────
class MetadataField(BaseModel):
    key: str
    required: bool = False
    source: Literal["system", "tenant"] = "tenant"


class CollectionCreate(BaseModel):
    name: str = Field(..., description="Permanent collection identifier")
    description: str = ""
    visibility: Literal["private", "public"] = "private"
    document_types: list[str] = Field(default_factory=list)
    metadata_fields: list[MetadataField] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _valid_name(cls, v: str) -> str:
        if not _NAME_RE.match(v):
            raise ValueError(
                "name must be 1-80 chars of letters, digits, hyphen, or underscore"
            )
        return v


class CollectionOut(BaseModel):
    name: str
    description: str = ""
    visibility: Literal["private", "public"] = "private"
    document_types: list[str] = Field(default_factory=list)
    metadata_fields: list[MetadataField] = Field(default_factory=list)
    created_at: str | None = None
    updated_at: str | None = None
    upstream_id: str | None = None
    upstream_status: Literal["registered", "pending"] = "pending"


# ── Helpers ───────────────────────────────────────────────────────────
async def _index_upstream() -> dict[str, str]:
    """name -> upstream UUID."""
    try:
        rows = await get_upstream().list_datasets()
    except UpstreamError as exc:
        logger.warning("upstream list_datasets failed: %s", exc)
        return {}
    return {str(r["name"]): str(r["id"]) for r in rows if r.get("name") and r.get("id")}


def _merge(record: dict[str, Any], upstream_id: str | None) -> CollectionOut:
    return CollectionOut(
        **record,
        upstream_id=upstream_id,
        upstream_status="registered" if upstream_id else "pending",
    )


# ── Endpoints ─────────────────────────────────────────────────────────
@router.post("/collections", response_model=CollectionOut, status_code=201)
async def create_collection(payload: CollectionCreate) -> CollectionOut:
    """Create a new collection (local metadata only — upstream dataset
    is materialised on the first file upload)."""
    try:
        rec = await store.create(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _merge(rec, None)


@router.get("/collections", response_model=list[CollectionOut])
async def list_collections() -> list[CollectionOut]:
    """List all collections (local) joined with upstream dataset status."""
    upstream_ids = await _index_upstream()
    return [_merge(r, upstream_ids.get(r["name"])) for r in await store.list_all()]


@router.get("/collections/{name}", response_model=CollectionOut)
async def read_collection(name: str) -> CollectionOut:
    rec = await store.get(name)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection {name!r} not found")
    upstream_ids = await _index_upstream()
    return _merge(rec, upstream_ids.get(name))


@router.delete("/collections/{name}")
async def delete_collection(
    background: BackgroundTasks,
    name: str,
    purge_upstream: bool = Query(
        True,
        description="Also delete the dataset (files, chunks, graph) from upstream Cognee.",
    ),
    wait_upstream: bool = Query(
        False,
        description="Block until upstream delete completes. Default false — upstream cleanup runs in background.",
    ),
) -> dict[str, Any]:
    rec = await store.get(name)
    if not rec and not purge_upstream:
        raise HTTPException(status_code=404, detail=f"collection {name!r} not found")

    upstream_deleted: bool | None = False
    upstream_queued = False

    if purge_upstream:
        if wait_upstream:
            try:
                upstream_deleted = await get_upstream().delete_dataset(name)
            except UpstreamError as exc:
                raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
        else:
            async def _bg_delete(n: str) -> None:
                try:
                    ok = await get_upstream().delete_dataset(n)
                    logger.info("background upstream delete %s -> %s", n, ok)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("background upstream delete %s failed: %s", n, exc)
            background.add_task(_bg_delete, name)
            upstream_queued = True
            upstream_deleted = None

    local_deleted = await store.delete(name)
    return {
        "collection": name,
        "local_deleted": local_deleted,
        "upstream_deleted": upstream_deleted,
        "upstream_queued": upstream_queued,
    }


@router.post("/collections/{name}/files")
async def upload_files(
    name: str,
    files: list[UploadFile] = File(...),
) -> dict[str, Any]:
    """Upload one or more files to a collection (proxies upstream /add)."""
    rec = await store.get(name)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection {name!r} not found")
    payload = [
        (f.filename or "upload.bin", await f.read(), f.content_type or "application/octet-stream")
        for f in files
    ]
    try:
        result = await get_upstream().add_files(name, payload)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    return {"collection": name, "uploaded": len(payload), "upstream": result}


@router.post("/collections/{name}/cognify")
async def cognify_collection(name: str) -> dict[str, Any]:
    """Trigger upstream to build/refresh the knowledge graph for this collection."""
    rec = await store.get(name)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection {name!r} not found")
    try:
        result = await get_upstream().cognify(name)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    return {"collection": name, "upstream": result}


@router.get("/collections/{name}/graph")
async def load_graph(
    name: str,
    max_nodes: int = Query(500, ge=1, le=5000),
) -> dict[str, Any]:
    """Return the knowledge graph for the collection as {subgraph:{nodes,edges}}."""
    rec = await store.get(name)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection {name!r} not found")
    try:
        data = await get_upstream().get_graph_json(name)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    sub = data["subgraph"]
    if len(sub["nodes"]) > max_nodes:
        keep = {n["id"] for n in sub["nodes"][:max_nodes]}
        sub["nodes"] = sub["nodes"][:max_nodes]
        sub["edges"] = [e for e in sub["edges"] if e["source"] in keep and e["target"] in keep]
    return data


@router.get("/collections/{name}/graph/html")
async def load_graph_html(name: str) -> Any:
    """Raw upstream visualize HTML (iframe fallback if JSON extraction failed)."""
    from fastapi.responses import HTMLResponse

    rec = await store.get(name)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection {name!r} not found")
    try:
        html = await get_upstream().get_graph_html(name)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    return HTMLResponse(html)
