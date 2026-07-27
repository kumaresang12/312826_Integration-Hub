"""Collections + knowledge-graph HTTP API.

Talks DIRECTLY to upstream Cognee — no proxy hop. Local JSON store
holds the rich collection metadata (description, visibility, etc.)
that upstream Cognee doesn't track natively.
"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, field_validator

STORE_TYPE_VALUES = ("vector", "vector_graph")

from .. import metrics as M
from .. import store
from ..config import settings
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
    tenant_id: str = Field(
        ...,
        description="EM tenant registry id for policy binding (e.g. em_tenant_1)",
    )
    policy_ids: list[str] = Field(
        default_factory=list,
        description="Policy template IDs chosen from Common Policy Engine (all stages)",
    )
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

    @field_validator("tenant_id")
    @classmethod
    def _valid_tenant(cls, v: str) -> str:
        tid = (v or "").strip()
        if not tid:
            raise ValueError("tenant_id is required")
        return tid


class ApplicablePolicySummary(BaseModel):
    policy_id: str
    stage: str
    name: str
    description: str = ""
    rule_type: str
    enforcement: dict[str, Any] = Field(default_factory=dict)
    signal_class: str = "raw"
    enabled: bool = True


class PolicyTemplateOption(BaseModel):
    """One row for the collection-create policy picker dropdown."""
    policy_id: str
    tenant_id: str
    stage: str
    name: str
    description: str = ""
    rule_type: str
    signal_class: str = "raw"
    policy_type: str = "Security"
    category: str = "policy"
    enabled: bool = True


class CollectionOut(BaseModel):
    id: str | None = None  # public identifier: ``EM-DS-NNNNNN``
    name: str
    tenant_id: str | None = None
    description: str = ""
    visibility: Literal["private", "public"] = "private"
    document_types: list[str] = Field(default_factory=list)
    metadata_fields: list[MetadataField] = Field(default_factory=list)
    policy_bindings: list[dict[str, Any]] = Field(default_factory=list)
    applicable_policies: list[ApplicablePolicySummary] = Field(default_factory=list)
    created_at: str | None = None
    updated_at: str | None = None
    upstream_id: str | None = None
    upstream_status: Literal["registered", "pending"] = "pending"
    cognify_status: Literal["running", "succeeded", "failed"] | None = None
    cognify_started_at: str | None = None
    cognify_finished_at: str | None = None
    cognify_error: str | None = None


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
    bindings = record.get("policy_bindings") or []
    applicable = [
        ApplicablePolicySummary(
            policy_id=b.get("policy_id", ""),
            stage=b.get("stage", ""),
            name=b.get("name", ""),
            description=b.get("description", ""),
            rule_type=b.get("rule_type", ""),
            enforcement=b.get("enforcement", {}),
            signal_class=b.get("signal_class", "raw"),
            enabled=bool(b.get("enabled", True)),
        )
        for b in bindings
        if b.get("policy_id")
    ]
    return CollectionOut(
        id=record.get("id"),
        name=record["name"],
        tenant_id=record.get("tenant_id"),
        description=record.get("description", ""),
        visibility=record.get("visibility", "private"),
        document_types=record.get("document_types") or [],
        metadata_fields=record.get("metadata_fields") or [],
        policy_bindings=bindings,
        applicable_policies=applicable,
        created_at=record.get("created_at"),
        updated_at=record.get("updated_at"),
        upstream_id=upstream_id,
        upstream_status="registered" if upstream_id else "pending",
        cognify_status=record.get("cognify_status"),
        cognify_started_at=record.get("cognify_started_at"),
        cognify_finished_at=record.get("cognify_finished_at"),
        cognify_error=record.get("cognify_error"),
    )


async def _require_by_id(collection_id: str) -> dict[str, Any]:
    """Resolve the public ``EM-DS-NNNNNN`` id to the stored record or 404."""
    rec = await store.get_by_id(collection_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection id {collection_id!r} not found")
    return rec


async def _store_composition(collection_name: str) -> dict[str, Any]:
    """Per-collection store-type breakdown from ``em_files``.

    Returns ``{vector_documents, graph_documents, store_mode}`` where
    ``store_mode`` is one of ``vector`` (all docs embed-only), ``vector_graph``
    (all docs build the graph), ``mixed``, or ``none`` (no routing metadata).
    Used so the UI can explain why a vector-only collection has an empty graph.
    """
    try:
        st = await store.get_file_store_types(collection_name)
    except Exception as exc:  # noqa: BLE001
        logger.debug("composition: store_type lookup failed for %s: %s", collection_name, exc)
        st = {}
    vec = sum(1 for v in st.values() if v == "vector")
    graph = sum(1 for v in st.values() if v == "vector_graph")
    if not st:
        mode = "none"
    elif graph and not vec:
        mode = "vector_graph"
    elif vec and not graph:
        mode = "vector"
    else:
        mode = "mixed"
    from ..config import settings as _s
    out: dict[str, Any] = {
        "vector_documents": vec, "graph_documents": graph, "store_mode": mode,
        "routing_granularity": _s.store_routing_granularity,
    }
    # In dataset mode, surface HOW the single decision was taken (decision +
    # sample/vote counts) so the UI can explain it. Persisted at cognify time
    # under classifier_config["dataset_routing"]; see _run_cognify_dataset.
    if _s.store_routing_granularity == "dataset":
        try:
            prof = await store.get_collection_profile(collection_name)
            cfg = prof.get("classifier_config") if isinstance(prof, dict) else None
            ds = cfg.get("dataset_routing") if isinstance(cfg, dict) else None
            if isinstance(ds, dict):
                out["dataset_routing"] = ds
        except Exception as exc:  # noqa: BLE001
            logger.debug("composition: dataset_routing lookup failed for %s: %s", collection_name, exc)
    return out


async def _collect_stats(dataset_name: str) -> dict[str, int]:
    """Derive {documents, chunks, entities, edges} from the upstream graph,
    plus the store-type composition (vector/graph doc counts + store_mode).

    Returns zeros (not an error) when the graph hasn't been built yet or
    the upstream call fails — stats are advisory, not authoritative. Node
    classification uses the backend-configurable ``EM_METRICS_*_TYPES`` sets
    via the shared :func:`server.metrics.derive_stats`. For vector-only
    collections the graph is intentionally empty, so the composition fields
    let the caller render a "graph not applicable" message instead of "0".
    """
    comp = await _store_composition(dataset_name)
    try:
        data = await get_upstream().get_graph_json(dataset_name)
    except Exception as exc:  # noqa: BLE001
        logger.debug("stats: get_graph_json(%s) failed: %s", dataset_name, exc)
        return {"documents": 0, "chunks": 0, "entities": 0, "edges": 0, "nodes": 0, **comp}
    base = M.derive_stats(
        data,
        chunk_types=settings.metrics_chunk_types,
        document_types=settings.metrics_document_types,
    ).as_dict()
    return {**base, **comp}


async def _list_stats(rec: dict[str, Any]) -> dict[str, Any]:
    """Stats for the datasets LIST without re-reading the graph.

    Graph-derived counts (documents/chunks/entities/edges/nodes) come from the
    snapshot cached on the collection row at cognify completion (see ``_run``),
    so listing N collections no longer fans out N upstream ``/visualize`` graph
    reads against the shared Neptune graph. Store composition stays live because
    it is a cheap local Postgres lookup (``em_files``) with no graph hit. A
    collection cognified before this cache existed shows zero graph counts until
    its next cognify; composition still reflects reality.
    """
    graph = {"documents": 0, "chunks": 0, "entities": 0, "edges": 0, "nodes": 0}
    cached = rec.get("cognify_stats") or {}
    for k in graph:
        try:
            graph[k] = int(cached.get(k, 0) or 0)
        except (TypeError, ValueError):
            graph[k] = 0
    comp = await _store_composition(rec["name"])
    return {**graph, **comp}


# ── Endpoints ─────────────────────────────────────────────────────────
@router.get("/policy-templates", response_model=list[PolicyTemplateOption])
async def list_policy_templates(
    tenant_id: str = Query(..., description="EM tenant id, e.g. em_tenant_1"),
) -> list[PolicyTemplateOption]:
    """List CPE policy templates for the tenant (all stages) — powers create UI dropdown."""
    if not settings.policy_engine_enabled:
        raise HTTPException(
            status_code=503,
            detail="policy engine not enabled (set EM_POLICY_ENGINE_ENABLED=true)",
        )
    from ..policy_client import PolicyEngineError, list_policies

    try:
        listed = await list_policies(tenant_id)
    except PolicyEngineError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    # Tenant rows override platform (*) — list_policies already merges.
    return [
        PolicyTemplateOption(
            policy_id=p.policy_id,
            tenant_id=p.tenant_id,
            stage=p.stage,
            name=p.name,
            description=p.description,
            rule_type=p.rule_type,
            signal_class=getattr(p, "signal_class", "raw") or "raw",
            policy_type=getattr(p, "policy_type", "Security") or "Security",
            category=getattr(p, "category", "policy") or "policy",
            enabled=p.enabled,
        )
        for p in listed.policies
        if p.enabled
    ]


@router.post("/collections", response_model=CollectionOut, status_code=201)
async def create_collection(payload: CollectionCreate) -> CollectionOut:
    """Create a new collection (local metadata only — upstream dataset
    is materialised on the first file upload).

    When the Common Policy Engine is enabled, ``policy_ids`` selects which
    templates to snapshot on the collection (user choice from dropdown).
    """
    bindings: list[dict[str, Any]] = []
    applicable: list[ApplicablePolicySummary] = []

    if settings.policy_engine_enabled and payload.policy_ids:
        from ..policy_client import (
            PolicyEngineError,
            bindings_for_selected,
            list_policies,
        )

        try:
            listed = await list_policies(payload.tenant_id)
        except PolicyEngineError as exc:
            raise HTTPException(
                status_code=503,
                detail=f"policy engine unavailable: {exc}",
            ) from exc
        bindings = bindings_for_selected(listed.policies, payload.policy_ids)
        unknown = set(payload.policy_ids) - {b["policy_id"] for b in bindings}
        if unknown:
            raise HTTPException(
                status_code=400,
                detail=f"unknown or disabled policy_ids: {sorted(unknown)}",
            )
        applicable = [
            ApplicablePolicySummary(
                policy_id=b["policy_id"],
                stage=b["stage"],
                name=b["name"],
                description=b.get("description", ""),
                rule_type=b["rule_type"],
                enforcement=b.get("enforcement", {}),
                signal_class=b.get("signal_class", "raw"),
                enabled=b.get("enabled", True),
            )
            for b in bindings
        ]

    record_data = payload.model_dump(exclude={"policy_ids"})
    record_data["policy_bindings"] = bindings
    try:
        rec = await store.create(record_data)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    out = _merge(rec, None)
    if applicable:
        out.applicable_policies = applicable
    return out


class PolicyScanRequest(BaseModel):
    stages: list[str] | None = Field(
        default=None,
        description="upload|ingestion|retrieval|generation — default: stages from collection policy_bindings",
    )
    incremental: bool = True
    force: bool = False


@router.post("/collections/{collection_id}/policy-scan")
async def policy_scan_collection(
    collection_id: str,
    body: PolicyScanRequest | None = None,
) -> dict[str, Any]:
    """Run staged policy scan via Common Policy Engine → persist alerts in EM."""
    from ..policy_client import PolicyEngineError
    from ..policy_scan.orchestrator import run_collection_policy_scan

    if not settings.policy_scan_enabled:
        raise HTTPException(status_code=503, detail="policy scan disabled (EM_POLICY_SCAN_ENABLED=false)")
    if not settings.policy_engine_enabled:
        raise HTTPException(
            status_code=503,
            detail="policy engine not enabled (set EM_POLICY_ENGINE_ENABLED=true)",
        )

    rec = await _require_by_id(collection_id)
    name = rec["name"]
    req = body or PolicyScanRequest()
    valid_stages = {"upload", "ingestion", "retrieval", "generation"}
    stages = [s for s in (req.stages or []) if s in valid_stages] or None

    try:
        result = await run_collection_policy_scan(
            name,
            rec,
            stages=stages,  # type: ignore[arg-type]
            incremental=req.incremental,
            force=req.force,
        )
    except PolicyEngineError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {"id": collection_id, **result}


@router.get("/collections", response_model=list[CollectionOut])
async def list_collections() -> list[CollectionOut]:
    """List all collections (local) joined with upstream dataset status."""
    upstream_ids = await _index_upstream()
    return [_merge(r, upstream_ids.get(r["name"])) for r in await store.list_all()]


class DatasetStats(BaseModel):
    documents: int = 0
    chunks: int = 0
    entities: int = 0
    edges: int = 0
    nodes: int = 0
    # Store-type composition (from em_files); explains an intentionally empty
    # graph for vector-only collections.
    vector_documents: int = 0
    graph_documents: int = 0
    store_mode: str = "none"  # vector | vector_graph | mixed | none


class DatasetOut(CollectionOut):
    stats: DatasetStats = Field(default_factory=DatasetStats)
    # Heuristic 0–100 score derived from cognify state + graph density.
    # Replace with a real signal when one becomes available.
    trust: int = 0
    health: Literal["active", "review", "pending", "failed"] = "pending"


def _derive_trust(status: str | None, s: dict[str, int]) -> int:
    if status != "succeeded" or s.get("documents", 0) == 0:
        return 0
    base = 70
    density = s["entities"] / max(1, s["documents"])
    return max(0, min(99, base + int(min(25, density * 1.5))))


def _derive_health(status: str | None, s: dict[str, int]) -> str:
    if status == "failed":
        return "failed"
    if status == "succeeded":
        return "active" if s.get("entities", 0) > 0 else "review"
    return "pending"


@router.get("/datasets", response_model=list[DatasetOut])
async def list_datasets() -> list[DatasetOut]:
    """List collections enriched with cached graph stats and a derived trust score.

    Graph counts are served from the per-collection snapshot cached at cognify
    completion (see ``_run``), NOT by reading each dataset's graph on every list.
    This keeps the list cheap and, crucially, stops N collections from fanning
    out N upstream ``/visualize`` reads against the shared Neptune graph while a
    cognify is in flight. Store composition stays live (cheap local lookup).
    """
    upstream_ids = await _index_upstream()
    records = await store.list_all()
    sem = asyncio.Semaphore(5)

    async def _one(rec: dict[str, Any]) -> DatasetOut:
        base = _merge(rec, upstream_ids.get(rec["name"]))
        if rec.get("cognify_status") == "succeeded":
            async with sem:
                stats = await _list_stats(rec)
        else:
            stats = {"documents": 0, "chunks": 0, "entities": 0, "edges": 0, "nodes": 0}
        return DatasetOut(
            **base.model_dump(),
            stats=DatasetStats(**stats),
            trust=_derive_trust(rec.get("cognify_status"), stats),
            health=_derive_health(rec.get("cognify_status"), stats),
        )

    return await asyncio.gather(*[_one(r) for r in records])


@router.get("/collections/{collection_id}", response_model=CollectionOut)
async def read_collection(collection_id: str) -> CollectionOut:
    rec = await _require_by_id(collection_id)
    upstream_ids = await _index_upstream()
    return _merge(rec, upstream_ids.get(rec["name"]))


@router.get("/collections/{collection_id}/alerts")
async def collection_alerts_rollup(
    collection_id: str,
    status: str | None = Query(None, description="open|acknowledged|resolved|dismissed"),
) -> dict[str, Any]:
    """Collection-level alert rollup with a per-document drill-down.

    Aggregates the per-document alert rows (GROUP BY collection) so the UI can
    show one collection-level action that expands to per-document alerts.
    """
    rec = await _require_by_id(collection_id)
    from ..alerts import store as alerts_store

    return await alerts_store.aggregate_for_collection(
        rec["name"], dataset_id=rec.get("id"), status=status,
    )


@router.delete("/collections/{collection_id}")
async def delete_collection(
    background: BackgroundTasks,
    collection_id: str,
    purge_upstream: bool = Query(
        True,
        description="Also delete the dataset (files, chunks, graph) from upstream Cognee.",
    ),
    wait_upstream: bool = Query(
        False,
        description="Block until upstream delete completes. Default false; cleanup runs in background.",
    ),
) -> dict[str, Any]:
    rec = await _require_by_id(collection_id)
    name = rec["name"]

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
        "id": collection_id,
        "collection": name,
        "local_deleted": local_deleted,
        "upstream_deleted": upstream_deleted,
        "upstream_queued": upstream_queued,
    }


@router.post("/collections/{collection_id}/files")
async def upload_files(
    collection_id: str,
    files: list[UploadFile] = File(...),
    app_id: str | None = Query(
        default=None,
        description=(
            "Optional NodeSet tag for this upload. Lets multiple apps share one "
            "dataset; every node from this batch is tagged with app_id so search "
            "can be scoped to it. Omit to ingest untagged (whole-dataset) data."
        ),
    ),
) -> dict[str, Any]:
    """Stage-1 upload: store raw files in MinIO draft only — scan on Policy scan."""
    rec = await _require_by_id(collection_id)
    name = rec["name"]
    payload = [
        (f.filename or "upload.bin", await f.read(), f.content_type or "application/octet-stream")
        for f in files
    ]

    from ..config import settings as _s
    draft_meta: dict[str, dict[str, Any]] = {}

    if _s.policy_engine_enabled and _s.draft_store_enabled:
        from ..policy_pipeline import store_drafts_only
        from ..draft_store import DraftStoreError

        try:
            draft_meta = await store_drafts_only(name, rec, payload)
        except DraftStoreError as dexc:
            # Loud, actionable failure instead of silently recording files with a
            # NULL draft_uri that can never be policy-scanned (alerts would then
            # silently disappear). 503 = draft store is a required dependency.
            logger.error("upload aborted for %s: %s", name, dexc)
            raise HTTPException(
                status_code=503,
                detail={"error": "draft store unavailable", "message": str(dexc)},
            ) from dexc
        # Assign a stable per-document handle (docset_id) at upload time so alerts
        # raised during Policy Scan (before cognify) already carry it. record_files
        # preserves an existing docset_id on re-upload, so it stays stable.
        upload_routing = {fn: {"docset_id": _new_docset_id()} for (fn, _c, _t) in payload}
        try:
            await store.record_files(
                name,
                app_id,
                [(fn, len(content or b""), ctype) for (fn, content, ctype) in payload],
                routing=upload_routing,
                deferred=False,
                draft_meta=draft_meta,
            )
            # Re-upload must re-scan: clear any prior scan state for these files
            # so the next Policy Scan re-evaluates them (even if bytes are the
            # same). Files not in this batch keep their state -> stay incremental.
            from ..policy_scan import store as _scan_store
            await _scan_store.clear_scan_state(name, [fn for (fn, _c, _t) in payload])
        except Exception as rexc:  # noqa: BLE001
            logger.warning("failed to record draft metadata for %s: %s", name, rexc)

        return {
            "id": collection_id,
            "collection": name,
            "uploaded": len(payload),
            "app_id": app_id,
            "draft": True,
            "upstream": None,
            "alerts": [],
            "message": f"Stored {len(payload)} file(s) in draft store — run Policy scan to evaluate policies.",
            "routing": {},
        }

    # Legacy path (policy engine off): ingest guard + upstream
    guard_alerts: list[str] = []
    bindings = rec.get("policy_bindings") or []
    if _s.alerts_enabled and _s.alerts_scan_on_upload:
        from ..alerts import ingest_guard as _guard, service as _alerts
        scan = await _guard.scan_upload(
            name,
            payload,
            tenant_id=rec.get("tenant_id"),
            policy_bindings=bindings,
            app_id=app_id,
        )
        for draft in scan.alerts:
            try:
                row = await _alerts.create_alert(draft)
                guard_alerts.append(row["uid"])
            except Exception as gexc:  # noqa: BLE001
                logger.warning("ingest-guard alert failed for %s: %s", name, gexc)
        if scan.blocked:
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "upload blocked by ingest policy",
                    "violations": scan.block_detail,
                    "alerts": guard_alerts,
                },
            )

    # Document structure-aware store routing: classify each file (tabular ->
    # vector; entity-rich prose -> vector_graph; ontology-guided when a template
    # is attached) so the routed cognify can build the graph only where it helps.
    # Best-effort: any failure leaves the file at the default store_type.
    # Granularity: in ``document`` mode classify each file now; in ``dataset``
    # mode defer classification to cognify (sample + majority vote over the whole
    # dataset), so files are recorded as ``pending`` here.
    routing: dict[str, dict[str, Any]] = {}
    dataset_mode = _s.store_routing_granularity == "dataset"
    if _s.store_routing_enabled and not dataset_mode:
        routing = await _classify_uploads(name, payload)

    node_set = [app_id] if app_id else None
    try:
        result = await get_upstream().add_files(name, payload, node_set=node_set)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc

    # Record the upload (filename + app tag + routing decision) so the per-app
    # file dashboard can list it and the routed cognify can read each file's
    # store_type. cognee does not attribute an app to its Data items, so EM is
    # the only place that knows the app_id at upload time. Non-fatal.
    try:
        await store.record_files(
            name,
            app_id,
            [(fn, len(content or b""), ctype) for (fn, content, ctype) in payload],
            routing=routing,
            deferred=_s.store_routing_enabled and dataset_mode,
            draft_meta=draft_meta,
        )
    except Exception as rexc:  # noqa: BLE001 — bookkeeping must not break upload
        logger.warning("failed to record file metadata for %s: %s", name, rexc)

    return {
        "id": collection_id, "collection": name, "uploaded": len(payload),
        "app_id": app_id, "upstream": result, "alerts": guard_alerts,
        "draft": False,
        "routing": {
            fn: {
                "store_type": info["store_type"],
                "source": info["classify_source"],
                "confidence": info.get("classify_confidence"),
                "detail": info.get("classify_detail") or {},
            }
            for fn, info in routing.items()
        },
    }


async def _classify_uploads(
    collection_name: str, payload: list[tuple[str, bytes, str | None]]
) -> dict[str, dict[str, Any]]:
    """Classify a batch of uploads into per-file store-routing records.

    Returns ``{filename: {docset_id, store_type, classify_source,
    classify_confidence}}``. Never raises — classification is advisory and must
    not block ingestion.
    """
    from ..ingest import classify_document

    # Load the collection's ontology template + default policy once per batch.
    ontology: tuple[bytes, str | None] | None = None
    default_store_type: str | None = None
    try:
        tpl = await store.get_ontology_template(collection_name)
        if tpl is not None:
            ontology = (tpl[0], tpl[2])
        prof = await store.get_collection_profile(collection_name)
        if prof:
            default_store_type = prof.get("default_store_type")
    except Exception as exc:  # noqa: BLE001
        logger.warning("store-routing: profile load failed for %s: %s", collection_name, exc)

    out: dict[str, dict[str, Any]] = {}
    for (fn, content, ctype) in payload:
        try:
            cls = await classify_document(
                fn, content, ctype,
                ontology=ontology,
                default_store_type=default_store_type,
            )
            rec = cls.as_record()
        except Exception as exc:  # noqa: BLE001
            logger.warning("store-routing: classify failed for %s/%s: %s", collection_name, fn, exc)
            rec = {
                "store_type": store.normalize_store_type(default_store_type),
                "classify_source": "default",
                "classify_confidence": 0.0,
            }
        rec["docset_id"] = _new_docset_id()
        out[fn] = rec
    return out


def _new_docset_id() -> str:
    """Stable, opaque per-document handle (docset_id)."""
    import secrets as _secrets

    return f"DOC-{_secrets.token_hex(8)}"


@router.get("/collections/{collection_id}/files")
async def list_collection_files(
    collection_id: str,
    app_id: str | None = Query(
        default=None,
        description="Filter to one app's uploads. Omit for all files in the collection.",
    ),
) -> dict[str, Any]:
    """List uploaded files for a collection, grouped by app.

    Returns the per-app summary (``apps``: ``[{app_id, count}]``) plus the file
    rows (``files``), optionally scoped to a single ``app_id``. Powers the
    per-app file dashboard in the UI.
    """
    rec = await _require_by_id(collection_id)
    name = rec["name"]
    files = await store.list_files(name, app_id=app_id)
    apps = await store.list_apps(name)
    return {
        "id": collection_id,
        "collection": name,
        "app_id": app_id,
        "apps": apps,
        "files": files,
        "total": sum(a["count"] for a in apps),
    }


async def _run_cognify(name: str, *, incremental: bool | None = None) -> dict[str, Any]:
    """Build the graph for a dataset, routing per document when enabled.

    This is the SINGLE common cognify entry point used by BOTH the direct
    cognify endpoint and the policy-scan flow (``cognify_with_policy_flow``).
    Incremental cognification (Cognee-native state sync) is applied uniformly:
    ``incremental=True`` tells upstream to reprocess only new/changed documents,
    so surviving files keep their vectors/graph and only added files are built.

    When store routing is on, each document is cognified to its recorded
    ``store_type`` (``vector`` -> embed only; ``vector_graph`` -> embed + graph),
    with the collection's ontology template forwarded for graph documents. Falls
    back to the plain whole-dataset cognify when routing is disabled or no
    per-file decisions exist.
    """
    from ..config import settings as _s

    if incremental is None:
        incremental = _s.cognify_incremental

    if not _s.store_routing_enabled:
        return await get_upstream().cognify(name, incremental=incremental)

    # Dataset granularity: decide ONE store_type for the whole dataset by
    # sampling + majority vote (see _run_cognify_dataset), instead of per file.
    if _s.store_routing_granularity == "dataset":
        return await _run_cognify_dataset(name, incremental=incremental)

    try:
        store_types = await store.get_file_store_types(name)
    except Exception as exc:  # noqa: BLE001
        logger.warning("store-routing: store_type lookup failed for %s: %s", name, exc)
        store_types = {}

    if not store_types:
        return await get_upstream().cognify(name, incremental=incremental)

    ontology: tuple[bytes, str | None] | None = None
    default_store_type = _s.store_routing_default
    try:
        tpl = await store.get_ontology_template(name)
        if tpl is not None:
            ontology = (tpl[0], tpl[2])
        prof = await store.get_collection_profile(name)
        if prof and prof.get("default_store_type"):
            default_store_type = prof["default_store_type"]
    except Exception as exc:  # noqa: BLE001
        logger.warning("store-routing: profile load failed for %s: %s", name, exc)

    return await get_upstream().cognify_routed(
        name,
        store_types,
        default_store_type=store.normalize_store_type(default_store_type),
        ontology=ontology,
        incremental=incremental,
    )


async def _run_cognify_dataset(name: str, *, incremental: bool | None = None) -> dict[str, Any]:
    """Dataset-level routing: sample, majority-vote ONE store_type, apply to all.

    Pulls a random SAMPLE of the dataset's documents from upstream, classifies
    the sample with the same cascade used per-file, takes a majority vote
    (``prose_fraction >= dataset_graph_min_fraction`` -> ``vector_graph``, else
    ``vector``), stamps every file with that decision, and cognifies the whole
    dataset accordingly. Empty/failed sample -> the configured default.
    """
    from ..config import settings as _s
    from ..ingest import classify_document

    if incremental is None:
        incremental = _s.cognify_incremental

    try:
        files = await store.get_file_store_types(name)
    except Exception as exc:  # noqa: BLE001
        logger.warning("store-routing(dataset): file list failed for %s: %s", name, exc)
        files = {}
    n = len(files)

    # Ontology template + default policy (shared by classification + cognify).
    ontology: tuple[bytes, str | None] | None = None
    default_store_type = _s.store_routing_default
    prof: dict[str, Any] | None = None
    try:
        tpl = await store.get_ontology_template(name)
        if tpl is not None:
            ontology = (tpl[0], tpl[2])
        prof = await store.get_collection_profile(name)
        if prof and prof.get("default_store_type"):
            default_store_type = prof["default_store_type"]
    except Exception as exc:  # noqa: BLE001
        logger.warning("store-routing(dataset): profile load failed for %s: %s", name, exc)
    default_store_type = store.normalize_store_type(default_store_type)

    # ── Decide store type: original-extension filetype rule + sample vote ─
    # Classify by the ORIGINAL uploaded filenames first (em_files keeps the real
    # extension, e.g. ``.csv``). Sampling pulls the doc back from upstream cognee,
    # but cognee may have CONVERTED a structured file into a prose-style text doc
    # (e.g. CSV -> ``Row N: key: value, ...`` stored as ``.txt``), which defeats
    # the cheap tabular short-circuit and skews the vote toward ``vector_graph``.
    # Honoring the original extension makes a tabular-only dataset route to
    # ``vector`` exactly like document mode does.
    from ..ingest.document_classifier import _ext

    tabular_exts = set(_s.store_routing_tabular_extensions)
    n_tabular = sum(1 for fn in files if _ext(fn) in tabular_exts)
    n_prose_candidate = n - n_tabular

    decision = default_store_type
    vote: dict[str, Any] = {
        "sampled": 0, "classified": 0, "vector_graph": 0, "vector": 0,
        "prose_fraction": None, "tabular_files": n_tabular, "source": "default",
    }

    if n > 0 and n_prose_candidate == 0:
        # Every file is an unambiguously tabular type -> vector (no sampling;
        # avoids the lossy CSV->text round-trip through upstream cognee).
        decision = "vector"
        vote["source"] = "filetype"
        vote["prose_fraction"] = 0.0
    elif n > 0:
        vote["source"] = "sample"
        k = round(_s.store_routing_sample_fraction * n)
        k = max(k, _s.store_routing_sample_min)
        k = min(k, _s.store_routing_sample_max, n)
        try:
            samples = await get_upstream().sample_dataset_texts(name, k)
        except Exception as exc:  # noqa: BLE001 — sampling is best-effort
            logger.warning("store-routing(dataset): sampling failed for %s: %s", name, exc)
            samples = []
        vote["sampled"] = len(samples)
        prose = 0
        classified = 0
        for (fn, content) in samples:
            try:
                cls = await classify_document(
                    fn, content, None,
                    ontology=ontology, default_store_type=default_store_type,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("store-routing(dataset): classify failed for %s/%s: %s", name, fn, exc)
                continue
            classified += 1
            if cls.store_type == "vector_graph":
                prose += 1
        vote["classified"] = classified
        vote["vector_graph"] = prose
        vote["vector"] = classified - prose
        # Fold the known-tabular ORIGINAL files in as ``vector`` votes so a
        # tabular majority biases a mixed dataset toward ``vector`` (the cheaper,
        # safer-to-downgrade direction).
        total = classified + n_tabular
        if total > 0:
            frac = prose / total
            vote["prose_fraction"] = round(frac, 4)
            decision = (
                "vector_graph"
                if frac >= _s.store_routing_dataset_graph_min_fraction
                else "vector"
            )

    # ── Apply the decision to EVERY file so retrieval sees a homogeneous set ─
    try:
        await store.set_all_store_types(name, decision)
    except Exception as exc:  # noqa: BLE001
        logger.warning("store-routing(dataset): set_all_store_types failed for %s: %s", name, exc)

    logger.info(
        "[COGNIFY-DATASET] dataset=%s files=%d sampled=%d classified=%d prose=%d "
        "frac=%s min=%.2f -> decision=%s",
        name, n, vote["sampled"], vote["classified"], vote["vector_graph"],
        vote["prose_fraction"], _s.store_routing_dataset_graph_min_fraction, decision,
    )

    # ── Persist the single dataset decision in the collection profile ────
    # Retrieval (AUTO) reads this one value directly in dataset mode — no file
    # scan, no per-query chunk probe — so every query reuses the dataset's
    # search type. Stored under classifier_config["dataset_routing"]; merged so
    # we never clobber other classifier_config keys.
    try:
        existing_cfg: dict[str, Any] = {}
        if prof and isinstance(prof.get("classifier_config"), dict):
            existing_cfg = dict(prof["classifier_config"])
        existing_cfg["dataset_routing"] = {
            "decision": decision,
            "source": vote.get("source", "sample"),
            "files": n,
            "tabular_files": n_tabular,
            "sampled": vote["sampled"],
            "classified": vote["classified"],
            "prose_fraction": vote["prose_fraction"],
            "graph_min_fraction": _s.store_routing_dataset_graph_min_fraction,
            "decided_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        await store.upsert_collection_profile(name, classifier_config=existing_cfg)
    except Exception as exc:  # noqa: BLE001 — persistence is best-effort
        logger.warning("store-routing(dataset): persist decision failed for %s: %s", name, exc)

    # ── Cognify the whole dataset with the single decision ───────────────
    # Reuse the routed wrapper with a UNIFORM map so the ontology is forwarded for
    # a vector_graph dataset and a vector dataset gets the strict zero-graph pass.
    uniform = {fn: decision for fn in files}
    result = await get_upstream().cognify_routed(
        name, uniform, default_store_type=decision, ontology=ontology,
        incremental=incremental,
    )
    if isinstance(result, dict):
        result = {
            **result,
            "dataset_routing": {"granularity": "dataset", "decision": decision,
                                "files": n, **vote},
        }
    return result


# ── Store-routing profile, ontology template, and overrides ───────────
class ProfileOut(BaseModel):
    collection: str
    default_store_type: Literal["vector", "vector_graph"] = "vector_graph"
    ontology_attached: bool = False
    ontology_filename: str | None = None
    ontology_format: str | None = None
    ontology_size: int | None = None
    classifier_config: dict[str, Any] = Field(default_factory=dict)


class ProfilePatch(BaseModel):
    default_store_type: Literal["vector", "vector_graph"] | None = None
    classifier_config: dict[str, Any] | None = None


class StoreTypeOverride(BaseModel):
    filename: str = Field(..., min_length=1)
    store_type: Literal["vector", "vector_graph"]


def _profile_out(name: str, prof: dict[str, Any] | None) -> ProfileOut:
    prof = prof or {}
    return ProfileOut(
        collection=name,
        default_store_type=prof.get("default_store_type") or "vector_graph",
        ontology_attached=bool(prof.get("has_ontology")),
        ontology_filename=prof.get("ontology_filename"),
        ontology_format=prof.get("ontology_format"),
        ontology_size=prof.get("ontology_size"),
        classifier_config=prof.get("classifier_config") or {},
    )


@router.get("/collections/{collection_id}/profile", response_model=ProfileOut)
async def get_profile(collection_id: str) -> ProfileOut:
    """Read the store-routing profile (default store_type + ontology status)."""
    rec = await _require_by_id(collection_id)
    prof = await store.get_collection_profile(rec["name"])
    return _profile_out(rec["name"], prof)


@router.put("/collections/{collection_id}/profile", response_model=ProfileOut)
async def update_profile(collection_id: str, patch: ProfilePatch) -> ProfileOut:
    """Set the default store_type and/or classifier tuning for a collection."""
    rec = await _require_by_id(collection_id)
    prof = await store.upsert_collection_profile(
        rec["name"],
        default_store_type=patch.default_store_type,
        classifier_config=patch.classifier_config,
    )
    return _profile_out(rec["name"], prof)


@router.post("/collections/{collection_id}/ontology", response_model=ProfileOut)
async def upload_ontology(
    collection_id: str,
    file: UploadFile = File(..., description="Ontology template (.owl/.rdf/.ttl/.n3)"),
) -> ProfileOut:
    """Attach an ontology template to guide graph extraction for prose docs.

    The format hint for rdflib is inferred from the extension (xml for
    .owl/.rdf/.xml, turtle for .ttl, n3 for .n3) and stored alongside the bytes.
    """
    rec = await _require_by_id(collection_id)
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=422, detail="empty ontology file")
    ext = (file.filename or "").lower().rsplit(".", 1)[-1]
    fmt = {
        "owl": "xml", "rdf": "xml", "xml": "xml",
        "ttl": "turtle", "turtle": "turtle", "n3": "n3", "nt": "nt",
    }.get(ext, "xml")
    prof = await store.set_ontology_template(
        rec["name"], raw, filename=file.filename, fmt=fmt
    )
    return _profile_out(rec["name"], prof)


@router.delete("/collections/{collection_id}/ontology", response_model=ProfileOut)
async def delete_ontology(collection_id: str) -> ProfileOut:
    """Remove the ontology template from a collection."""
    rec = await _require_by_id(collection_id)
    prof = await store.set_ontology_template(rec["name"], None, filename=None, fmt=None)
    return _profile_out(rec["name"], prof)


@router.patch("/collections/{collection_id}/files/store-type")
async def override_store_type(
    collection_id: str, payload: StoreTypeOverride
) -> dict[str, Any]:
    """Manually override the store_type for a file (re-applied on next cognify)."""
    rec = await _require_by_id(collection_id)
    updated = await store.set_file_store_type(
        rec["name"], payload.filename, payload.store_type
    )
    if updated == 0:
        raise HTTPException(
            status_code=404,
            detail=f"file {payload.filename!r} not found in collection {collection_id!r}",
        )
    return {
        "id": collection_id,
        "collection": rec["name"],
        "filename": payload.filename,
        "store_type": payload.store_type,
        "updated": updated,
    }


@router.delete("/collections/{collection_id}/files/{filename:path}")
async def delete_collection_file(
    collection_id: str,
    filename: str,
) -> dict[str, Any]:
    """Delete a single uploaded file from a collection.

    Removes the document's footprint from BOTH the vector store and the graph
    using Cognee-native ``delete_data`` (soft) — the file's chunks + its
    owned/orphaned entities and edges are removed while entities shared with
    other documents are preserved. Also drops the local ``em_files`` bookkeeping
    row and any draft object still staged for this file.

    Idempotent: if the file is unknown locally AND upstream, returns 404;
    otherwise reports what was removed. The knowledge graph stays consistent —
    no re-cognify is required for the deletion to take effect.
    """
    rec = await _require_by_id(collection_id)
    name = rec["name"]

    # Snapshot the local row (for draft cleanup) before we drop it.
    known = await store.list_files(name)
    file_row = next((f for f in known if f.get("filename") == filename), None)

    # 1. Remove from upstream (vectors + graph) via Cognee-native delete.
    upstream_result: dict[str, Any] = {}
    try:
        upstream_result = await get_upstream().delete_file(name, filename)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"upstream delete failed: {exc}"
        ) from exc

    # 2. Drop the local bookkeeping row.
    removed_rows = await store.delete_file(name, filename)

    # 3. Best-effort: remove any staged draft object for this file.
    draft_uri = (file_row or {}).get("draft_uri")
    if draft_uri:
        try:
            from .. import draft_store
            await draft_store.delete_drafts([draft_uri])
        except Exception as dexc:  # noqa: BLE001 — draft cleanup must not fail the delete
            logger.warning("draft cleanup failed for %s/%s: %s", name, filename, dexc)

    upstream_status = upstream_result.get("status") if isinstance(upstream_result, dict) else None
    if removed_rows == 0 and upstream_status in ("not_found", "unsupported", None):
        raise HTTPException(
            status_code=404,
            detail=f"file {filename!r} not found in collection {collection_id!r}",
        )

    logger.info(
        "[FILE-DELETE] collection=%s file=%r rows=%d upstream=%s",
        name, filename, removed_rows, upstream_status,
    )
    return {
        "id": collection_id,
        "collection": name,
        "filename": filename,
        "deleted": True,
        "local_rows_removed": removed_rows,
        "upstream": upstream_result,
    }


@router.post("/collections/{collection_id}/cognify", status_code=202)
async def cognify_collection(
    collection_id: str,
    background: BackgroundTasks,
) -> dict[str, Any]:
    """Kick off a knowledge-graph build in the background.

    When EM_POLICY_SCAN_ENABLED, cognify:
      1. Verifies all policy scan stages are complete (upload + ingestion)
      2. Verifies no blocking alerts exist (flag/PII alerts are OK)
      3. Deletes the temp upstream dataset (built during policy scan)
      4. Moves files from draft → final store
      5. Re-adds from final store + runs final cognify

    Returns 202 immediately. Poll ``GET /collections/{id}/cognify/status``
    until ``cognify_status`` is ``succeeded`` or ``failed``.
    """
    from ..policy_client import PolicyEngineError
    from ..policy_pipeline import (
        cognify_with_policy_flow,
        validate_cognify_policy_gate,
    )

    rec = await _require_by_id(collection_id)
    name = rec["name"]
    if rec.get("cognify_status") == "running":
        raise HTTPException(
            status_code=409,
            detail=f"cognify already running for {collection_id!r} (started {rec.get('cognify_started_at')})",
        )

    try:
        await validate_cognify_policy_gate(name, rec)
    except PolicyEngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await store.set_cognify_status(name, "running", error=None, started=True)

    async def _run(n: str) -> None:
        try:
            from ..config import settings as _s

            fresh = await store.get(n) or rec

            if _s.policy_engine_enabled and _s.draft_store_enabled and _s.policy_scan_enabled:
                result = await cognify_with_policy_flow(n, fresh)
                logger.info("cognify (policy flow) %s succeeded: %s", n, str(result)[:200])
            else:
                result = await _run_cognify(n)
                logger.info("background cognify %s succeeded: %s", n, str(result)[:200])

            if _s.run_improve_after_cognify:
                try:
                    imp = await get_upstream().improve(n)
                    logger.info("background improve %s succeeded: %s", n, str(imp)[:200])
                except Exception as iexc:  # noqa: BLE001
                    logger.warning("background improve %s failed (non-fatal): %s", n, iexc)

            # Snapshot the freshly-built graph counts ONCE here (a single
            # /visualize read for the dataset we just cognified) and cache them
            # on the collection row. The datasets list then serves these cached
            # numbers instead of re-reading every dataset's graph on each load.
            graph_stats: dict[str, Any] | None = None
            try:
                full = await _collect_stats(n)
                graph_stats = {
                    k: int(full.get(k, 0) or 0)
                    for k in ("documents", "chunks", "entities", "edges", "nodes")
                }
            except Exception as sexc:  # noqa: BLE001 — stats snapshot is best-effort
                logger.warning("cognify %s: stats snapshot failed (non-fatal): %s", n, sexc)
            await store.set_cognify_status(
                n, "succeeded", error=None, finished=True, stats=graph_stats
            )

            if (
                _s.alerts_enabled
                and _s.alerts_scan_on_cognify
                and not _s.policy_engine_enabled
            ):
                try:
                    from ..alerts import service as _alerts
                    res = await _alerts.run_scan(collection=n, types=None)
                    logger.info("alert scan after cognify %s: %s", n, res)
                except Exception as aexc:  # noqa: BLE001
                    logger.warning("alert scan after cognify %s failed (non-fatal): %s", n, aexc)
        except Exception as exc:  # noqa: BLE001
            logger.warning("background cognify %s failed: %s", n, exc)
            await store.set_cognify_status(
                n, "failed", error=f"{type(exc).__name__}: {exc}"[:500], finished=True,
            )

    background.add_task(_run, name)
    fresh = await store.get(name)
    return {
        "id": collection_id,
        "collection": name,
        "status": "running",
        "started_at": (fresh or {}).get("cognify_started_at"),
        "finished_at": None,
        "error": None,
        "stats": None,
        "poll": f"/api/v1/collections/{collection_id}/cognify/status",
    }


@router.get("/collections/{collection_id}/cognify/status")
async def cognify_status(collection_id: str) -> dict[str, Any]:
    """Poll this endpoint while a cognify run is in progress.

    Once ``status == 'succeeded'`` the response also carries a ``stats``
    block ``{documents, chunks, entities, edges, nodes}`` derived from
    the freshly-built upstream graph. While ``running`` or on ``failed``
    runs ``stats`` is ``null``.
    """
    rec = await _require_by_id(collection_id)
    status = rec.get("cognify_status")
    stats = await _collect_stats(rec["name"]) if status == "succeeded" else None
    return {
        "id":          collection_id,
        "collection":  rec["name"],
        "status":      status,
        "started_at":  rec.get("cognify_started_at"),
        "finished_at": rec.get("cognify_finished_at"),
        "error":       rec.get("cognify_error"),
        "stats":       stats,
    }


@router.get("/collections/{collection_id}/graph")
async def load_graph(
    collection_id: str,
    max_nodes: int = Query(500, ge=1, le=5000),
) -> dict[str, Any]:
    """Return the knowledge graph for the collection as {subgraph:{nodes,edges}}."""
    rec = await _require_by_id(collection_id)
    try:
        data = await get_upstream().get_graph_json(rec["name"])
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    sub = data["subgraph"]
    if len(sub["nodes"]) > max_nodes:
        keep = {n["id"] for n in sub["nodes"][:max_nodes]}
        sub["nodes"] = sub["nodes"][:max_nodes]
        sub["edges"] = [e for e in sub["edges"] if e["source"] in keep and e["target"] in keep]
    return data


@router.get("/collections/{collection_id}/graph/html")
async def load_graph_html(collection_id: str) -> Any:
    """Raw upstream visualize HTML (iframe fallback if JSON extraction failed)."""
    from fastapi.responses import HTMLResponse

    rec = await _require_by_id(collection_id)
    try:
        html = await get_upstream().get_graph_html(rec["name"])
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    return HTMLResponse(html)
