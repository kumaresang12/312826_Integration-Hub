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
        drafts.append(
            build_alert(
                collection,
                rule,
                label,
                violations,
                engine_name="common-policy-engine",
                scope=scope,
                blocking=blocking,
            )
        )
    return drafts


def cpe_aggregate_blocks(response: EvaluateResponse) -> bool:
    return response.aggregate_action == "block"


def cpe_has_violations(response: EvaluateResponse) -> bool:
    return any(r.status == "violated" for r in response.results)
