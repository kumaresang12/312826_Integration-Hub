"""Stage-1 collection policy scan — orchestrated in the Policy Engine.

Flow (matches EM architecture diagram):
  1. Raw phase  — signal_class ``raw`` / stage ``upload`` policies on document inputs
  2. Vector phase — signal_class ``vector|graph|metadata`` / stage ``ingestion`` on context

EM supplies draft documents + ingestion context; CPE evaluates and returns violations.
"""
from __future__ import annotations

import logging
import uuid
from typing import Literal

from .evaluate import evaluate_request
from .models import (
    AggregateAction,
    EvaluateInput,
    EvaluateRequest,
    PolicyBindingRef,
    PolicyResultOut,
    ResourceRef,
    ScanDocument,
    ScanOptions,
    ScanPhaseResult,
    ScanRequest,
    ScanResponse,
    Stage,
)

logger = logging.getLogger(__name__)

_RAW_SIGNALS = frozenset({"raw"})
_VECTOR_SIGNALS = frozenset({"vector", "graph", "metadata"})


def _enabled_bindings(bindings: list[PolicyBindingRef]) -> list[PolicyBindingRef]:
    return [b for b in bindings if b.enabled and b.policy_id]


def _split_bindings(bindings: list[PolicyBindingRef]) -> tuple[list[PolicyBindingRef], list[PolicyBindingRef]]:
    raw: list[PolicyBindingRef] = []
    vector: list[PolicyBindingRef] = []
    for b in bindings:
        sig = (b.signal_class or "raw").lower()
        stage = b.stage
        if sig in _RAW_SIGNALS or stage == "upload":
            raw.append(b)
        elif sig in _VECTOR_SIGNALS or stage == "ingestion":
            vector.append(b)
    return raw, vector


def _to_evaluate_inputs(documents: list[ScanDocument]) -> list[EvaluateInput]:
    return [
        EvaluateInput(
            input_id=d.input_id,
            kind="file",
            filename=d.filename,
            content_type=d.content_type,
            extension=d.extension,
            size_bytes=d.size_bytes,
            text_preview=d.text_preview,
        )
        for d in documents
        if not d.scan_skip
    ]


async def _evaluate_phase(
    *,
    tenant_id: str,
    collection: str,
    stage: Stage,
    policy_ids: list[str],
    inputs: list[EvaluateInput],
    context: dict,
    source_module: str,
    request_id: str,
) -> tuple[list[PolicyResultOut], AggregateAction]:
    if not policy_ids:
        return [], "allow"
    req = EvaluateRequest(
        request_id=request_id,
        tenant_id=tenant_id,
        stage=stage,
        source_module=source_module,
        policy_ids=policy_ids,
        resource=ResourceRef(type="collection", id=collection, tenant_id=tenant_id),
        inputs=inputs,
        context=context,
    )
    resp = await evaluate_request(req)
    return resp.results, resp.aggregate_action


def _worst(*actions: AggregateAction) -> AggregateAction:
    rank = {"allow": 0, "alert": 1, "block": 2}
    if not actions:
        return "allow"
    return max(actions, key=lambda a: rank.get(a, 0))


async def run_scan(req: ScanRequest) -> ScanResponse:
    request_id = req.request_id or str(uuid.uuid4())
    bindings = _enabled_bindings(req.policy_bindings)
    opts = req.options or ScanOptions()

    if not bindings:
        return ScanResponse(
            request_id=request_id,
            message="No policies attached — scan skipped.",
        )

    raw_bindings, vector_bindings = _split_bindings(bindings)
    raw_ids = [b.policy_id for b in raw_bindings]
    vector_ids = [b.policy_id for b in vector_bindings]

    phases: list[ScanPhaseResult] = []
    all_results: list[PolicyResultOut] = []
    docs_scanned = 0
    docs_skipped = sum(1 for d in req.documents if d.scan_skip)
    aggregate: AggregateAction = "allow"
    blocked = False
    needs_vector = bool(vector_ids)

    # ── Phase 1: raw (draft store · no vectors yet) ─────────────────
    if opts.run_raw and raw_ids:
        active = [d for d in req.documents if not d.scan_skip]
        inputs = _to_evaluate_inputs(req.documents)
        if not inputs and req.documents:
            phases.append(
                ScanPhaseResult(
                    phase="raw",
                    stage="upload",
                    policy_ids=raw_ids,
                    aggregate_action="allow",
                    results=[],
                    skipped_reason="all documents already scanned (incremental)",
                )
            )
        elif not req.documents:
            phases.append(
                ScanPhaseResult(
                    phase="raw",
                    stage="upload",
                    policy_ids=raw_ids,
                    aggregate_action="allow",
                    results=[],
                    skipped_reason="no documents in draft store",
                )
            )
        else:
            results, raw_agg = await _evaluate_phase(
                tenant_id=req.tenant_id,
                collection=req.collection,
                stage="upload",
                policy_ids=raw_ids,
                inputs=inputs,
                context={**req.context, "collection_name": req.collection, "phase": "raw"},
                source_module=req.source_module,
                request_id=f"{request_id}-raw",
            )
            docs_scanned = len(active)
            phases.append(
                ScanPhaseResult(
                    phase="raw",
                    stage="upload",
                    policy_ids=raw_ids,
                    aggregate_action=raw_agg,
                    results=results,
                )
            )
            all_results.extend(results)
            aggregate = _worst(aggregate, raw_agg)
            if raw_agg == "block":
                blocked = True

    # ── Phase 2: vector / graph / metadata (after embeddings exist) ─
    if not blocked and opts.run_vector and vector_ids:
        cognify_status = req.context.get("cognify_status")
        if cognify_status != "succeeded":
            phases.append(
                ScanPhaseResult(
                    phase="vector",
                    stage="ingestion",
                    policy_ids=vector_ids,
                    aggregate_action="allow",
                    results=[],
                    skipped_reason=f"needs_vector_pipeline (cognify_status={cognify_status!r})",
                )
            )
        else:
            results, vec_agg = await _evaluate_phase(
                tenant_id=req.tenant_id,
                collection=req.collection,
                stage="ingestion",
                policy_ids=vector_ids,
                inputs=[EvaluateInput(input_id="snapshot", kind="collection_snapshot")],
                context={**req.context, "collection_name": req.collection, "phase": "vector"},
                source_module=req.source_module,
                request_id=f"{request_id}-vector",
            )
            phases.append(
                ScanPhaseResult(
                    phase="vector",
                    stage="ingestion",
                    policy_ids=vector_ids,
                    aggregate_action=vec_agg,
                    results=results,
                )
            )
            all_results.extend(results)
            aggregate = _worst(aggregate, vec_agg)
            needs_vector = False
    elif vector_ids and blocked:
        phases.append(
            ScanPhaseResult(
                phase="vector",
                stage="ingestion",
                policy_ids=vector_ids,
                aggregate_action="allow",
                results=[],
                skipped_reason="raw phase blocked",
            )
        )

    message = _scan_message(phases, docs_scanned, docs_skipped, blocked, needs_vector, aggregate)
    return ScanResponse(
        request_id=request_id,
        blocked=blocked,
        needs_vector_pipeline=needs_vector and not blocked,
        phases=phases,
        results=all_results,
        aggregate_action=aggregate,
        documents_scanned=docs_scanned,
        documents_skipped=docs_skipped,
        message=message,
    )


def _scan_message(
    phases: list[ScanPhaseResult],
    docs_scanned: int,
    docs_skipped: int,
    blocked: bool,
    needs_vector: bool,
    aggregate: AggregateAction,
) -> str:
    parts: list[str] = []
    for p in phases:
        if p.skipped_reason:
            parts.append(f"{p.phase}: skipped ({p.skipped_reason})")
        else:
            n_viol = sum(1 for r in p.results if r.status == "violated")
            parts.append(f"{p.phase}: {len(p.policy_ids)} policies, {n_viol} violation(s)")
    if docs_scanned:
        parts.append(f"{docs_scanned} doc(s) scanned")
    if docs_skipped:
        parts.append(f"{docs_skipped} doc(s) skipped (incremental)")
    if blocked:
        parts.append("blocked by raw policy")
    elif needs_vector:
        parts.append("run vector pipeline (Cognify) then re-scan")
    elif aggregate == "allow" and any(not p.skipped_reason for p in phases):
        parts.append("policies passed")
    return ". ".join(parts) + "." if parts else "No scan activity."
