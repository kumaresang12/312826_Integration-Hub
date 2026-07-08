"""HTTP client for the Common Policy Engine."""
from __future__ import annotations

import logging
import uuid
from typing import Any, Literal, Optional

import httpx
from pydantic import BaseModel, Field

from .config import settings
from .ingest.text_extraction import text_preview_for_scan

logger = logging.getLogger(__name__)

Stage = Literal["upload", "ingestion", "retrieval", "generation"]


class PolicyTemplateSummary(BaseModel):
    policy_id: str
    tenant_id: str
    stage: Stage
    name: str
    description: str = ""
    version: str = "1.0.0"
    severity_default: str = "medium"
    enforcement: dict[str, Any] = Field(default_factory=dict)
    rule_type: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    signal_class: str = "raw"
    policy_type: str = "Security"
    enabled: bool = True
    action: str = "alert"
    lifecycle: str = "active"
    category: str = "policy"
    approval_status: str = "approved"


class PolicyListResponse(BaseModel):
    tenant_id: str
    stage: Optional[Stage] = None
    policies: list[PolicyTemplateSummary] = Field(default_factory=list)
    by_stage: dict[str, list[PolicyTemplateSummary]] = Field(default_factory=dict)


class EvaluateInput(BaseModel):
    input_id: str
    kind: str = "file"
    filename: Optional[str] = None
    content_type: Optional[str] = None
    extension: Optional[str] = None
    size_bytes: Optional[int] = None
    text_preview: Optional[str] = None
    score: Optional[float] = None


class PolicyViolationOut(BaseModel):
    rule: str
    severity: str
    detail: str
    document: Optional[str] = None
    category: str = "policy"
    evidence: dict[str, Any] = Field(default_factory=dict)


class PolicyResultOut(BaseModel):
    policy_id: str
    status: str
    action: str
    policy_action: str = "alert"
    category: str = "policy"
    violations: list[PolicyViolationOut] = Field(default_factory=list)


class EvaluateResponse(BaseModel):
    request_id: str
    results: list[PolicyResultOut] = Field(default_factory=list)
    aggregate_action: str = "allow"


class PolicyBindingRef(BaseModel):
    policy_id: str
    stage: Stage
    name: str = ""
    rule_type: str = ""
    signal_class: str = "raw"
    enforcement: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class ScanDocument(BaseModel):
    input_id: str
    filename: str
    content_type: Optional[str] = None
    extension: Optional[str] = None
    size_bytes: Optional[int] = None
    text_preview: Optional[str] = None
    extraction_status: Optional[str] = None
    content_hash: Optional[str] = None
    draft_uri: Optional[str] = None
    scan_skip: bool = False


class ScanOptions(BaseModel):
    incremental: bool = True
    force: bool = False
    run_raw: bool = True
    run_vector: bool = True


class ScanPhaseResult(BaseModel):
    phase: str
    stage: Stage
    policy_ids: list[str] = Field(default_factory=list)
    aggregate_action: str = "allow"
    results: list[PolicyResultOut] = Field(default_factory=list)
    skipped_reason: Optional[str] = None


class ScanResponse(BaseModel):
    request_id: str
    blocked: bool = False
    needs_vector_pipeline: bool = False
    phases: list[ScanPhaseResult] = Field(default_factory=list)
    results: list[PolicyResultOut] = Field(default_factory=list)
    aggregate_action: str = "allow"
    documents_scanned: int = 0
    documents_skipped: int = 0
    message: str = ""


class PolicyEngineError(Exception):
    """CPE request failed."""


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=settings.policy_engine_url,
        timeout=settings.policy_engine_timeout,
    )


async def list_policies(
    tenant_id: str,
    *,
    stage: Stage | None = None,
) -> PolicyListResponse:
    params: dict[str, str] = {"tenant_id": tenant_id}
    if stage:
        params["stage"] = stage
    async with _client() as client:
        resp = await client.get("/v1/policies", params=params)
    if resp.status_code >= 400:
        raise PolicyEngineError(f"list policies failed: {resp.status_code} {resp.text}")
    return PolicyListResponse.model_validate(resp.json())


async def evaluate_policies(
    *,
    tenant_id: str,
    collection_name: str,
    stage: Stage,
    policy_ids: list[str],
    inputs: list[EvaluateInput],
    context: dict[str, Any],
) -> EvaluateResponse:
    body = {
        "request_id": str(uuid.uuid4()),
        "tenant_id": tenant_id,
        "stage": stage,
        "source_module": "enterprise_memory",
        "policy_ids": policy_ids,
        "resource": {
            "type": "collection",
            "id": collection_name,
            "tenant_id": tenant_id,
        },
        "inputs": [i.model_dump() for i in inputs],
        "context": context,
    }
    async with _client() as client:
        resp = await client.post("/v1/evaluate", json=body)
    if resp.status_code >= 400:
        raise PolicyEngineError(f"evaluate failed: {resp.status_code} {resp.text}")
    return EvaluateResponse.model_validate(resp.json())


async def evaluate_upload(
    *,
    tenant_id: str,
    collection_name: str,
    policy_ids: list[str],
    files: list[tuple[str, bytes, str]],
    app_id: str | None = None,
) -> EvaluateResponse:
    inputs: list[EvaluateInput] = []
    for i, (filename, content, ctype) in enumerate(files):
        base = filename or "upload.bin"
        ext = base.rsplit(".", 1)[-1].lower() if "." in base else ""
        text_preview, _status = text_preview_for_scan(base, content or b"")
        inputs.append(
            EvaluateInput(
                input_id=f"file-{i}",
                kind="file",
                filename=base,
                content_type=ctype,
                extension=ext,
                size_bytes=len(content or b""),
                text_preview=text_preview,
            )
        )
    return await evaluate_policies(
        tenant_id=tenant_id,
        collection_name=collection_name,
        stage="upload",
        policy_ids=policy_ids,
        inputs=inputs,
        context={"collection_name": collection_name, "app_id": app_id},
    )


async def evaluate_retrieval(
    *,
    tenant_id: str,
    collection_name: str,
    policy_ids: list[str],
    chunks: list[dict[str, Any]],
    query: str,
    app_id: str | None = None,
    query_type: str | None = None,
) -> EvaluateResponse:
    """Evaluate retrieval-stage policies against search result chunks."""
    inputs: list[EvaluateInput] = []
    for i, chunk in enumerate(chunks):
        meta = chunk.get("metadata") or {}
        source = meta.get("source") or meta.get("document") or meta.get("filename")
        text = (chunk.get("text") or "")[:2000]
        score = chunk.get("score")
        inputs.append(
            EvaluateInput(
                input_id=f"chunk-{i}",
                kind="chunk",
                filename=str(source) if source else f"chunk-{i}",
                text_preview=text or None,
                score=float(score) if score is not None else None,
            )
        )
    return await evaluate_policies(
        tenant_id=tenant_id,
        collection_name=collection_name,
        stage="retrieval",
        policy_ids=policy_ids,
        inputs=inputs,
        context={
            "collection_name": collection_name,
            "query": query,
            "app_id": app_id,
            "query_type": query_type,
            "chunk_count": len(chunks),
        },
    )


def bindings_from_policies(policies: list[PolicyTemplateSummary]) -> list[dict[str, Any]]:
    return [
        {
            "policy_id": p.policy_id,
            "stage": p.stage,
            "name": p.name,
            "description": p.description,
            "rule_type": p.rule_type,
            "enforcement": p.enforcement if isinstance(p.enforcement, dict) else {},
            "enabled": p.enabled,
            "signal_class": p.signal_class or "raw",
            "policy_type": p.policy_type or "Security",
            "action": getattr(p, "action", None) or "alert",
            "lifecycle": getattr(p, "lifecycle", None) or "active",
            "category": getattr(p, "category", None) or "policy",
        }
        for p in policies
        if p.enabled
    ]


def upload_policy_ids(bindings: list[dict[str, Any]]) -> list[str]:
    return stage_policy_ids(bindings, "upload")


def retrieval_policy_ids(bindings: list[dict[str, Any]]) -> list[str]:
    return stage_policy_ids(bindings, "retrieval")


def stage_policy_ids(bindings: list[dict[str, Any]], stage: str) -> list[str]:
    return [
        b["policy_id"]
        for b in bindings
        if b.get("enabled", True) and b.get("stage") == stage and b.get("policy_id")
    ]


def stages_from_bindings(bindings: list[dict[str, Any]]) -> list[str]:
    """Distinct stages present in user-selected policy bindings."""
    valid = {"upload", "ingestion", "retrieval", "generation"}
    return sorted(
        {
            str(b["stage"])
            for b in bindings
            if b.get("enabled", True) and b.get("stage") in valid and b.get("policy_id")
        }
    )


def bindings_for_selected(
    policies: list[PolicyTemplateSummary],
    policy_ids: list[str],
) -> list[dict[str, Any]]:
    """Snapshot only the policies the user chose at collection create."""
    if not policy_ids:
        return []
    wanted = {pid.strip() for pid in policy_ids if pid and pid.strip()}
    chosen = [p for p in policies if p.policy_id in wanted and p.enabled]
    return bindings_from_policies(chosen)


async def scan_collection(
    *,
    tenant_id: str,
    collection: str,
    policy_bindings: list[PolicyBindingRef],
    documents: list[ScanDocument],
    context: dict[str, Any],
    options: ScanOptions | None = None,
) -> ScanResponse:
    """Stage-1 collection scan — orchestrated in Policy Engine."""
    body = {
        "tenant_id": tenant_id,
        "collection": collection,
        "source_module": "enterprise_memory",
        "policy_bindings": [b.model_dump() for b in policy_bindings],
        "documents": [d.model_dump() for d in documents],
        "context": context,
        "options": (options or ScanOptions()).model_dump(),
    }
    async with _client() as client:
        resp = await client.post("/v1/scan", json=body)
    if resp.status_code >= 400:
        raise PolicyEngineError(f"scan failed: {resp.status_code} {resp.text}")
    return ScanResponse.model_validate(resp.json())
