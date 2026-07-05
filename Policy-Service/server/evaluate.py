"""Policy execution logic."""
from __future__ import annotations

import logging
import uuid
from typing import Literal

from .action_map import aggregate_from_enforcement, enforcement_for_action
from .engine import registry
from .engine.rules import to_violation_out
from .models import (
    AggregateAction,
    EnforcementAction,
    EvaluateRequest,
    EvaluateResponse,
    PolicyResultOut,
    PolicyStatus,
)
from . import store

logger = logging.getLogger(__name__)


async def evaluate_request(req: EvaluateRequest) -> EvaluateResponse:
    request_id = req.request_id or str(uuid.uuid4())
    templates = await store.get_policies_by_ids(req.policy_ids, tenant_id=req.tenant_id)
    if not templates and req.policy_ids:
        logger.warning(
            "no policy templates found for tenant=%s ids=%s",
            req.tenant_id,
            req.policy_ids,
        )

    # If policy_ids empty, evaluate all enabled templates for tenant+stage
    if not req.policy_ids:
        templates = await store.list_policies(tenant_id=req.tenant_id, stage=req.stage)

    results: list[PolicyResultOut] = []
    for tpl in templates:
        if tpl.stage != req.stage:
            continue
        evaluator = registry.get_evaluator(tpl.rule_type)
        if evaluator is None:
            results.append(
                PolicyResultOut(
                    policy_id=tpl.policy_id,
                    status="error",
                    action="allow",
                    violations=[],
                )
            )
            continue
        try:
            raw = evaluator(
                req.inputs,
                tpl.parameters,
                severity_default=tpl.severity_default,
                context=req.context,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("policy %s evaluation failed: %s", tpl.policy_id, exc)
            results.append(
                PolicyResultOut(policy_id=tpl.policy_id, status="error", action="allow")
            )
            continue

        violations = [to_violation_out(v) for v in raw]
        if violations:
            enforcement: EnforcementAction = enforcement_for_action(tpl.action)
            action: EnforcementAction = enforcement
            status: PolicyStatus = "violated"
        else:
            action = "allow"
            status = "passed"

        results.append(
            PolicyResultOut(
                policy_id=tpl.policy_id,
                status=status,
                action=action,
                policy_action=tpl.action,
                violations=violations,
            )
        )

    violated_actions = [r.action for r in results if r.status == "violated"]
    aggregate: AggregateAction = aggregate_from_enforcement(violated_actions)
    return EvaluateResponse(
        request_id=request_id,
        results=results,
        aggregate_action=aggregate,
    )
