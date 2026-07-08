"""Policy template HTTP routes."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..models import (
    PolicyApprovalRequest,
    PolicyCategory,
    PolicyCreateRequest,
    PolicyListResponse,
    PolicyPatchRequest,
    PolicyTemplateSummary,
    Stage,
)
from ..seed import seed_defaults
from .. import store

router = APIRouter(prefix="/v1/policies", tags=["policies"])


@router.get("", response_model=PolicyListResponse)
async def list_policies(
    tenant_id: str = Query(..., description="EM tenant id, e.g. em_tenant_1"),
    stage: Stage | None = Query(None, description="upload|ingestion|retrieval|generation"),
    admin: bool = Query(
        False,
        description="Admin UI: include review/disabled templates",
    ),
    category: PolicyCategory | None = Query(
        None,
        description="Filter by definition category: policy | alert",
    ),
) -> PolicyListResponse:
    policies = await store.list_policies(
        tenant_id=tenant_id, stage=stage, admin=admin, category=category
    )
    by_stage: dict[str, list[PolicyTemplateSummary]] = {}
    for p in policies:
        by_stage.setdefault(p.stage, []).append(p)
    return PolicyListResponse(
        tenant_id=tenant_id,
        stage=stage,
        policies=policies,
        by_stage=by_stage,
    )


@router.post("/seed", status_code=201)
async def seed_policies() -> dict[str, int]:
    return await seed_defaults()


@router.post("", response_model=PolicyTemplateSummary, status_code=201)
async def create_policy(payload: PolicyCreateRequest) -> PolicyTemplateSummary:
    return await store.upsert_policy(payload)


@router.get("/{policy_id}", response_model=PolicyTemplateSummary)
async def get_policy(
    policy_id: str,
    tenant_id: str = Query("em_tenant_1"),
) -> PolicyTemplateSummary:
    row = await store.get_policy_any(policy_id, tenant_id=tenant_id)
    if not row:
        raise HTTPException(404, f"policy {policy_id!r} not found")
    return row


@router.patch("/{policy_id}", response_model=PolicyTemplateSummary)
async def patch_policy(
    policy_id: str,
    body: PolicyPatchRequest,
    tenant_id: str = Query("em_tenant_1"),
) -> PolicyTemplateSummary:
    """Update Action / Severity / Status for testing (tenant override row)."""
    row = await store.patch_policy(policy_id, tenant_id=tenant_id, patch=body)
    if not row:
        raise HTTPException(404, f"policy {policy_id!r} not found")
    return row


@router.post("/{policy_id}/approve", response_model=PolicyTemplateSummary)
async def approve_policy(
    policy_id: str,
    body: PolicyApprovalRequest | None = None,
    tenant_id: str = Query("em_tenant_1"),
) -> PolicyTemplateSummary:
    """Approve an alert-category definition so evaluate/scan will run it."""
    approved_by = body.approved_by if body else None
    row = await store.set_approval(
        policy_id,
        tenant_id=tenant_id,
        approval_status="approved",
        approved_by=approved_by,
    )
    if not row:
        raise HTTPException(404, f"policy {policy_id!r} not found")
    return row


@router.post("/{policy_id}/reject", response_model=PolicyTemplateSummary)
async def reject_policy(
    policy_id: str,
    body: PolicyApprovalRequest | None = None,
    tenant_id: str = Query("em_tenant_1"),
) -> PolicyTemplateSummary:
    """Reject an alert-category definition (keeps it out of evaluate/scan)."""
    approved_by = body.approved_by if body else None
    row = await store.set_approval(
        policy_id,
        tenant_id=tenant_id,
        approval_status="rejected",
        approved_by=approved_by,
    )
    if not row:
        raise HTTPException(404, f"policy {policy_id!r} not found")
    return row
