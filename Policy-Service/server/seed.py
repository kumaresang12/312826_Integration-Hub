"""Default policy templates aligned with governance spreadsheet."""
from __future__ import annotations

import logging

from .models import PolicyCreateRequest
from .action_map import enforcement_config_for_action
from . import store

logger = logging.getLogger(__name__)

_ALLOWED_EXT = ("pdf", "docx", "txt", "xlsx", "csv", "md")
_PII_ENTITIES = ("email", "us_ssn", "credit_card", "phone")


def _tpl(
    *,
    policy_id: str,
    tenant_id: str,
    stage: str,
    name: str,
    description: str,
    rule_type: str,
    action: str,
    severity: str,
    lifecycle: str,
    parameters: dict | None = None,
    signal_class: str = "raw",
    policy_type: str = "Security",
    enabled: bool = True,
) -> PolicyCreateRequest:
    act = action  # type: ignore[assignment]
    return PolicyCreateRequest(
        policy_id=policy_id,
        tenant_id=tenant_id,
        stage=stage,  # type: ignore[arg-type]
        name=name,
        description=description,
        severity_default=severity,
        enforcement=enforcement_config_for_action(act),  # type: ignore[arg-type]
        rule_type=rule_type,
        parameters=parameters or {},
        enabled=enabled,
        signal_class=signal_class,  # type: ignore[arg-type]
        policy_type=policy_type,
        action=act,  # type: ignore[arg-type]
        lifecycle=lifecycle,  # type: ignore[arg-type]
    )


def _tenant_templates(tenant_id: str) -> list[PolicyCreateRequest]:
    return [
        _tpl(
            policy_id="pol_upload_allowed_types",
            tenant_id=tenant_id,
            stage="upload",
            name="File type restriction",
            description="Allow PDF, DOCX, TXT, XLSX, CSV only",
            severity="critical",
            action="block",
            lifecycle="active",
            rule_type="allowed_filetypes",
            parameters={"extensions": list(_ALLOWED_EXT)},
            signal_class="raw",
            policy_type="Security",
        ),
        _tpl(
            policy_id="pol_upload_pii",
            tenant_id=tenant_id,
            stage="upload",
            name="PII detection at upload",
            description="Flag SSN, passport, financial PII on ingest",
            severity="critical",
            action="flag_redact",
            lifecycle="active",
            rule_type="pii_scan",
            parameters={"entities": list(_PII_ENTITIES), "min_hits": 1},
            signal_class="raw",
            policy_type="Data Governance",
        ),
        _tpl(
            policy_id="pol_ingestion_duplicate",
            tenant_id=tenant_id,
            stage="ingestion",
            name="Duplicate detection",
            description="Block re-ingestion of identical or near-duplicate content",
            severity="medium",
            action="block",
            lifecycle="active",
            rule_type="duplicate_content",
            signal_class="graph",
            policy_type="Quality",
        ),
        _tpl(
            policy_id="pol_ingestion_stale",
            tenant_id=tenant_id,
            stage="ingestion",
            name="Stale content SLA",
            description="Flag collections not refreshed within freshness SLA",
            severity="high",
            action="alert",
            lifecycle="active",
            rule_type="stale_content",
            parameters={"stale_days": 90},
            signal_class="metadata",
            policy_type="Operational",
        ),
        _tpl(
            policy_id="pol_retrieval_sensitivity",
            tenant_id=tenant_id,
            stage="retrieval",
            name="Sensitivity label filter",
            description="Suppress Confidential/Restricted docs for non-privileged users",
            severity="critical",
            action="block",
            lifecycle="active",
            rule_type="allowed_filetypes",
            parameters={"extensions": []},
            enabled=False,
            signal_class="metadata",
            policy_type="Access",
        ),
        _tpl(
            policy_id="pol_retrieval_relevance",
            tenant_id=tenant_id,
            stage="retrieval",
            name="Relevance score threshold",
            description="Discard chunks below 0.72 cosine similarity",
            severity="medium",
            action="log",
            lifecycle="active",
            rule_type="relevance_threshold",
            parameters={"min_score": 0.72},
            signal_class="vector",
            policy_type="Quality",
        ),
        _tpl(
            policy_id="pol_generation_hallucination",
            tenant_id=tenant_id,
            stage="generation",
            name="Hallucination guardrail",
            description="Ground every claim in retrieved context chunks",
            severity="critical",
            action="block",
            lifecycle="active",
            rule_type="duplicate_content",
            enabled=False,
            signal_class="vector",
            policy_type="AI Response",
        ),
        _tpl(
            policy_id="pol_generation_output_pii",
            tenant_id=tenant_id,
            stage="generation",
            name="Output PII redaction",
            description="Redact PII from generated responses before delivery",
            severity="high",
            action="flag_notify",
            lifecycle="review",
            rule_type="pii_scan",
            parameters={"entities": list(_PII_ENTITIES)},
            enabled=False,
            signal_class="raw",
            policy_type="Data Governance",
        ),
    ]


def _templates() -> list[PolicyCreateRequest]:
    out: list[PolicyCreateRequest] = []
    for tenant in ("*", "em_tenant_1"):
        out.extend(_tenant_templates(tenant))
    return out


async def seed_defaults() -> dict[str, int]:
    created = 0
    for tpl in _templates():
        await store.upsert_policy(tpl)
        created += 1
    logger.info("policy seed complete (%d templates)", created)
    return {"seeded": created}
