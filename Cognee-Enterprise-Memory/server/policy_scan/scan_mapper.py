"""Map CPE evaluate results to EM alert drafts for policy scan."""
from __future__ import annotations

from typing import Any

from ..alerts import pii as pii_mod
from ..alerts.models import AlertCreate
from ..alerts.policy import PolicyViolation, build_alert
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


def upload_scan_alerts(
    response: EvaluateResponse,
    *,
    collection: str,
    policy_meta: dict[str, dict[str, Any]],
) -> list[AlertCreate]:
    """Upload-stage alerts from CPE violations."""
    drafts: list[AlertCreate] = []
    for result in response.results:
        if result.status != "violated" or not result.violations:
            continue
        info = policy_meta.get(result.policy_id, {})
        rule_type = info.get("rule_type") or result.violations[0].rule
        category = getattr(result, "category", None) or info.get("category") or "policy"
        # Action=Block → tag alerts "blocking" so the cognify gate holds until
        # they are approved/resolved. Same source of truth as the policy branch.
        blocking = info.get("enforcement", {}).get("on_violation") == "block"

        if rule_type == "pii_scan":
            for v in result.violations:
                doc = v.document or "upload"
                entities = v.evidence.get("entities") or []
                if not entities:
                    continue
                agg = {
                    e: pii_mod.PiiAggregate(
                        label=e.replace("_", " ").title(),
                        severity=v.severity,
                        count=1,
                        samples=["***"],
                    )
                    for e in entities[:6]
                }
                drafts.append(
                    pii_mod.build_alert(
                        collection, agg,
                        scanner_name="common-policy-engine",
                        scope="upload",
                        document=doc,
                        category=category,
                        definition_id=result.policy_id,
                        blocking=blocking,
                    )
                )
            continue

        violations = _violations_for_result(result)
        label = info.get("name") or violations[0].label
        rule = violations[0].rule
        drafts.append(
            build_alert(
                collection, rule, label, violations,
                engine_name="common-policy-engine",
                scope="upload",
                blocking=blocking,
                category=category,
                definition_id=result.policy_id,
            )
        )
    return drafts


def violated_policy_ids(response: EvaluateResponse) -> set[str]:
    return {
        r.policy_id for r in response.results
        if r.status == "violated" and r.violations
    }
