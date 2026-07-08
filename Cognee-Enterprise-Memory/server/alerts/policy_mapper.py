"""Map Common Policy Engine evaluate results to EM alert drafts."""
from __future__ import annotations

from typing import Any

from .models import AlertCreate
from .policy import PolicyViolation, build_alert
from ..policy_client import EvaluateResponse, PolicyResultOut


def _violations_for_result(result: PolicyResultOut) -> list[PolicyViolation]:
    return [
        PolicyViolation(
            rule=v.rule,
            label=v.rule.replace("_", " ").title(),
            severity=v.severity,
            detail=v.detail,
            document=v.document,
        )
        for v in result.violations
    ]


def _group_by_document(
    violations: list[PolicyViolation],
) -> list[tuple[str | None, list[PolicyViolation]]]:
    """Group a rule's violations per document (None key = collection-level)."""
    groups: dict[str | None, list[PolicyViolation]] = {}
    for v in violations:
        groups.setdefault(v.document, []).append(v)
    # Stable ordering: documents first (sorted), then the doc-less bucket.
    ordered = sorted((k for k in groups if k is not None))
    out: list[tuple[str | None, list[PolicyViolation]]] = [(k, groups[k]) for k in ordered]
    if None in groups:
        out.append((None, groups[None]))
    return out


def cpe_results_to_alerts(
    response: EvaluateResponse,
    *,
    collection: str,
    policy_meta: dict[str, dict[str, Any]] | None = None,
    scope: str = "upload",
    blocking: bool = False,
) -> list[AlertCreate]:
    meta = policy_meta or {}
    drafts: list[AlertCreate] = []
    for result in response.results:
        if result.status != "violated" or not result.violations:
            continue
        violations = _violations_for_result(result)
        if not violations:
            continue
        info = meta.get(result.policy_id, {})
        rule = violations[0].rule
        label = info.get("name") or violations[0].label
        # Origin category comes from the CPE result (falls back to policy_meta).
        category = getattr(result, "category", None) or info.get("category") or "policy"
        if scope == "upload":
            # Upload alerts are already one-per-file inside build_alert.
            drafts.append(
                build_alert(
                    collection, rule, label, violations,
                    engine_name="common-policy-engine",
                    scope=scope, blocking=blocking,
                    category=category, definition_id=result.policy_id,
                )
            )
            continue
        # Cognify / vector scope: emit one alert PER DOCUMENT so alerts are stored
        # at document granularity and can be aggregated to collection level.
        for _doc, doc_violations in _group_by_document(violations):
            drafts.append(
                build_alert(
                    collection, rule, label, doc_violations,
                    engine_name="common-policy-engine",
                    scope=scope, blocking=blocking,
                    category=category, definition_id=result.policy_id,
                )
            )
    return drafts


def cpe_aggregate_blocks(response: EvaluateResponse) -> bool:
    return response.aggregate_action == "block"


def cpe_has_violations(response: EvaluateResponse) -> bool:
    return any(r.status == "violated" for r in response.results)
