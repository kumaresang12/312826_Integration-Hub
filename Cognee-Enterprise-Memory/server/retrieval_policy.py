"""Retrieval-time policy evaluation via Common Policy Engine."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from .config import settings
from .policy_client import (
    EvaluateResponse,
    PolicyEngineError,
    evaluate_retrieval,
    retrieval_policy_ids,
)

logger = logging.getLogger(__name__)

_FILTER_RULES = frozenset({"relevance_threshold"})


@dataclass
class RetrievalPolicyOutcome:
    chunks: list[dict[str, Any]]
    evaluation: dict[str, Any] | None = None
    chunks_filtered: int = 0
    filtered_chunks: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _chunk_input_ids(chunks: list[dict[str, Any]]) -> list[str]:
    return [f"chunk-{i}" for i in range(len(chunks))]


def _drop_map_from_response(resp: EvaluateResponse) -> dict[str, dict[str, Any]]:
    """Map dropped chunk input-id -> the filter violation that removed it."""
    drop: dict[str, dict[str, Any]] = {}
    for result in resp.results:
        for violation in result.violations:
            if violation.rule in _FILTER_RULES and violation.document:
                drop[violation.document] = {
                    "policy_id": result.policy_id,
                    "action": result.action,
                    "rule": violation.rule,
                    "severity": violation.severity,
                    "detail": violation.detail,
                    "evidence": violation.evidence,
                }
    return drop


def _drop_ids_from_response(resp: EvaluateResponse) -> set[str]:
    return set(_drop_map_from_response(resp).keys())


def _summarize(resp: EvaluateResponse, *, before: int, after: int) -> dict[str, Any]:
    return {
        "request_id": resp.request_id,
        "stage": "retrieval",
        "aggregate_action": resp.aggregate_action,
        "policies_evaluated": len(resp.results),
        "chunks_before": before,
        "chunks_after": after,
        "chunks_filtered": before - after,
        "results": [
            {
                "policy_id": r.policy_id,
                "status": r.status,
                "action": r.action,
                "violations": [v.model_dump() for v in r.violations],
            }
            for r in resp.results
        ],
    }


def split_chunks_by_evaluation(
    chunks: list[dict[str, Any]],
    resp: EvaluateResponse,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split chunks into (kept, removed) by filter-type retrieval rules.

    Each removed chunk is annotated with ``filtered=True`` and a
    ``filtered_reason`` carrying the rule/score/threshold that dropped it.
    """
    drop = _drop_map_from_response(resp)
    if not drop:
        return list(chunks), []
    ids = _chunk_input_ids(chunks)
    kept: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    for i, chunk in enumerate(chunks):
        reason = drop.get(ids[i])
        if reason is None:
            kept.append(chunk)
            continue
        annotated = dict(chunk)
        annotated["filtered"] = True
        annotated["filtered_reason"] = reason
        removed.append(annotated)
    return kept, removed


def filter_chunks_by_evaluation(
    chunks: list[dict[str, Any]],
    resp: EvaluateResponse,
) -> tuple[list[dict[str, Any]], int]:
    """Remove chunks flagged by filter-type retrieval rules (e.g. relevance threshold)."""
    kept, removed = split_chunks_by_evaluation(chunks, resp)
    return kept, len(removed)


async def apply_retrieval_policies(
    collection: str,
    rec: dict[str, Any],
    *,
    query: str,
    chunks: list[dict[str, Any]],
    app_id: str | None = None,
    query_type: str | None = None,
) -> RetrievalPolicyOutcome:
    """Run CPE retrieval policies on search chunks; filter where rules require."""
    outcome = RetrievalPolicyOutcome(chunks=list(chunks))
    if not settings.policy_engine_enabled or not settings.retrieval_policy_enabled:
        return outcome

    bindings = rec.get("policy_bindings") or []
    policy_ids = retrieval_policy_ids(bindings)
    if not policy_ids:
        return outcome

    tenant_id = rec.get("tenant_id") or settings.default_tenant_id
    try:
        resp = await evaluate_retrieval(
            tenant_id=tenant_id,
            collection_name=collection,
            policy_ids=policy_ids,
            chunks=chunks,
            query=query,
            app_id=app_id,
            query_type=query_type,
        )
    except PolicyEngineError as exc:
        logger.warning("CPE retrieval evaluate failed for %s: %s", collection, exc)
        if settings.policy_engine_fail_closed:
            outcome.chunks = []
            outcome.evaluation = {
                "stage": "retrieval",
                "error": str(exc),
                "aggregate_action": "block",
                "chunks_before": len(chunks),
                "chunks_after": 0,
                "chunks_filtered": len(chunks),
            }
            outcome.warnings.append(f"retrieval policy engine unavailable: {exc}")
        else:
            outcome.warnings.append(f"retrieval policies skipped: {exc}")
        return outcome

    filtered, removed = split_chunks_by_evaluation(chunks, resp)
    outcome.chunks = filtered
    outcome.filtered_chunks = removed
    outcome.chunks_filtered = len(removed)
    outcome.evaluation = _summarize(resp, before=len(chunks), after=len(filtered))
    if removed:
        logger.info(
            "[RETRIEVAL][POLICY] collection=%s filtered %d/%d chunks (aggregate=%s)",
            collection,
            len(removed),
            len(chunks),
            resp.aggregate_action,
        )
    return outcome
