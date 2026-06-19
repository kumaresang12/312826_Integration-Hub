"""Demo seed — recreates the alerts shown in the Figma screens.

Lets the UI team integrate against realistic data before the external
detectors (PII scanner, hallucination eval, policy guard) are wired in.
Exposed via ``POST /api/v1/alerts/seed`` (optionally resetting first).
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from . import service, store
from .models import (
    AlertCreate,
    AlertType,
    ContributingFactor,
    Evidence,
    KeySignal,
    Ownership,
    RelatedAlert,
    RunbookStep,
    Severity,
    Status,
    SuggestedAction,
)


def _ago(**kw) -> Any:
    return service._now() - timedelta(**kw)


def _h1() -> AlertCreate:
    """The fully-detailed hallucination alert (detail/RCA/remediation/status)."""
    return AlertCreate(
        uid="H1",
        type=AlertType.hallucination,
        title="Trackwise-CAPA-Summarizer cited non-existent CAPA TW-44120 step",
        severity=Severity.high,
        priority="P2",
        status=Status.open,
        source_agent="Trackwise-CAPA-Summarizer",
        detector_rule="grounding.confidence.threshold",
        sub_type="Retrieval confidence drop",
        fingerprint="a1f9-c2e0-77bd",
        correlation_id="corr-8842",
        environment="Production",
        region="EU-West-2",
        tenant="acme-financial",
        collection="Banking & Finance",
        document="HSBC_Policy_v4.pdf",
        chunks=3,
        ai_summary=(
            "Retrieval confidence on the Banking & Finance collection has degraded by 18% "
            "over the last 30 minutes. Impact is currently contained to 3 downstream agents "
            "and ~1,240 user queries. No customer-facing outage detected, but groundedness "
            "will drop further if left untreated."
        ),
        customer_facing=True,
        blast_radius_queries=1240,
        agents_affected=3,
        users_impacted=12,
        ack_sla_seconds=1800,
        resolve_sla_seconds=14400,
        first_seen=_ago(hours=2),
        last_seen=_ago(minutes=2),
        key_signals=[
            KeySignal(label="Confidence", value="74%", trend="down", delta="-18% vs baseline"),
            KeySignal(label="Threshold", value="80%", trend="flat", delta="Configured"),
            KeySignal(label="Hallucination rate", value="8.2%", trend="up", delta="+3.1pp"),
            KeySignal(label="Latency p95", value="412ms", trend="up", delta="+62ms"),
            KeySignal(label="Drift score", value="0.18", trend="up", delta="cosine Δ"),
        ],
        ownership=Ownership(
            owner_team="Memory Platform",
            on_call="Priya Shah",
            escalation_policy="L1 → L2 (15m) → SRE Lead",
            runbook="Retrieval confidence drop",
        ),
        rca_summary=(
            "A hallucination signal was raised by Trackwise-CAPA-Summarizer after retrieval "
            "confidence dropped below the configured 80% threshold. Three chunks from the same "
            "source document were involved, suggesting a localised content issue rather than a "
            "model regression."
        ),
        rca_confidence=87.0,
        rca_signals_count=14,
        contributing_factors=[
            ContributingFactor(label="Source document last refreshed 94 days ago (>90-day SLA)", category="Data", weight=38),
            ContributingFactor(label="Embedding drift on impacted chunks (cosine Δ 0.18)", category="Model", weight=26),
            ContributingFactor(label="Cached vectors served despite source update", category="Infra", weight=20),
            ContributingFactor(label="'High sensitivity' policy not re-applied after re-ingestion", category="Policy", weight=16),
        ],
        evidence=[
            Evidence(kind="METRIC", label="grounding confidence", detail="0.92 → 0.74 over 30m on idx_banking_v4"),
            Evidence(kind="LOG", label="retriever.log", detail="WARN cache_hit_with_stale_vector chunk_id=ch_8821"),
        ],
        runbook_title="Retrieval confidence drop",
        runbook_steps=[
            RunbookStep(id=1, text="Acknowledge the alert and assign to on-call."),
            RunbookStep(id=2, text="Confirm the affected collection and document in CMDB."),
            RunbookStep(id=3, text="Check CDC status for banking-corpus; resume if paused."),
            RunbookStep(id=4, text="Quarantine impacted chunks pending re-ingestion."),
            RunbookStep(id=5, text="Trigger re-ingestion and verify embedding refresh."),
            RunbookStep(id=6, text="Monitor confidence for 15 min; close once ≥85%."),
        ],
        suggested_actions=[
            SuggestedAction(id="quarantine", title="Quarantine affected chunks", confidence=96,
                            description="Mark 3 chunks as do-not-retrieve until human review.",
                            impact="+9% confidence", eta="~30s", risk="low", reversible=True, approvals="none"),
            SuggestedAction(id="reingest", title="Trigger re-ingestion from source", confidence=91,
                            description="Re-pull HSBC_Policy_v4.pdf and rebuild embeddings for the 3 chunks.",
                            impact="+12% confidence", eta="~2m", risk="low", reversible=True, approvals="none"),
            SuggestedAction(id="resume-cdc", title="Resume paused CDC trigger", confidence=88,
                            description="Re-enable change-data-capture on banking-corpus to prevent recurrence.",
                            risk="low", reversible=True, approvals="none"),
        ],
        related_alerts=[
            RelatedAlert(uid="AL-2841", title="Embedding drift on HSBC_Policy_v3.pdf", detected_at="2h ago"),
            RelatedAlert(uid="AL-2837", title="Freshness SLA breach · Banking collection", detected_at="6h ago"),
            RelatedAlert(uid="AL-2812", title="Hallucination spike on Compliance Copilot", detected_at="1d ago"),
        ],
        tags=["Quality", "Groundedness", "Custom · HSBC redaction"],
    )


def _list_rows() -> list[AlertCreate]:
    return [
        AlertCreate(
            type=AlertType.hallucination, severity=Severity.medium,
            title="Answer cited a policy clause superseded by Note 3061412",
            source_agent="SAP-Runbook-Retriever", detector_rule="grounding.confidence.threshold",
            fingerprint="seed:hallu:sap", first_seen=_ago(hours=6), tags=["Groundedness"],
        ),
        AlertCreate(
            type=AlertType.hallucination, severity=Severity.low,
            title="Response referenced a 2022 ServiceNow KB that no longer exists",
            source_agent="GSD-Triage-Agent", detector_rule="grounding.confidence.threshold",
            fingerprint="seed:hallu:gsd", first_seen=_ago(hours=12), tags=["Groundedness"],
        ),
        AlertCreate(
            type=AlertType.stale_content, severity=Severity.medium,
            title="12 Trackwise CAPA narratives not refreshed in 90+ days",
            source_agent="Trackwise CAPA collection", detector_rule="freshness.last_build_age",
            sub_type="Freshness SLA breach", collection="Trackwise CAPA",
            fingerprint="seed:stale:trackwise", first_seen=_ago(days=1), tags=["freshness"],
        ),
        AlertCreate(
            type=AlertType.duplicate, severity=Severity.low,
            title="8 near-identical ServiceNow KB password-reset chunks detected",
            source_agent="ServiceNow ITSM KB", detector_rule="similarity.cosine>=0.95",
            collection="ServiceNow ITSM KB", fingerprint="seed:dup:snow",
            first_seen=_ago(days=2), tags=["dedup"],
        ),
        AlertCreate(
            type=AlertType.pii_flag, severity=Severity.high,
            title="PHI entity detected in Veeva_eSig_Audit_Pack_Mar2026.pdf",
            source_agent="Presidio scanner", detector_rule="pii.phi.detector",
            document="Veeva_eSig_Audit_Pack_Mar2026.pdf", collection="Veeva Vault",
            fingerprint="seed:pii:veeva", first_seen=_ago(minutes=18), tags=["PII", "PHI"],
        ),
        AlertCreate(
            type=AlertType.policy, severity=Severity.medium, status=Status.acknowledged,
            title="21 CFR Part 11 violation — external sharing on GxP_Change_Control_SOP_v4.pdf",
            source_agent="GxP-Policy-Guard", detector_rule="policy.21cfr11.external_share",
            document="GxP_Change_Control_SOP_v4.pdf", collection="GxP SOPs",
            fingerprint="seed:policy:gxp", first_seen=_ago(hours=3), tags=["policy", "GxP"],
        ),
    ]


async def seed_demo(*, reset: bool = False) -> dict[str, Any]:
    """Create the demo alerts. With ``reset=True`` wipes existing alerts first."""
    deleted = await store.delete_all() if reset else 0

    created: list[str] = []

    # Detailed H1 alert + its activity log + lifecycle timeline.
    h1 = await service.create_alert(_h1())
    created.append(h1["uid"])
    await store.update_fields("H1", {"occurrences": 14})

    # Lifecycle stages (status screen) — backdated.
    await store.add_event("H1", action="triaged", actor="AI Triage", actor_kind="ai",
                          message="Auto-triaged", ts=_ago(hours=1, minutes=58))
    await store.add_event("H1", action="acknowledged", actor="Priya Shah", actor_kind="human",
                          message="Acknowledged", ts=_ago(hours=1, minutes=57))
    await store.add_event("H1", action="assigned", actor="Router", actor_kind="system",
                          message="Assigned to Memory Platform", ts=_ago(hours=1, minutes=56))

    # Activity log (activity screen) — backdated, varied actors.
    await store.add_event("H1", action="routed", actor="Router", actor_kind="system",
                          message="Routed to team", ts=_ago(minutes=11))
    await store.add_event("H1", action="incident_match", actor="AI Triage", actor_kind="ai",
                          message="Matched similar incident", meta={"incident": "INC-2018", "resolved_in": "42m"},
                          ts=_ago(minutes=10))
    await store.add_event("H1", action="runbook_suggested", actor="AI Triage", actor_kind="ai",
                          message="Suggested runbook", meta={"runbook": "Retrieval confidence drop", "match": "94%"},
                          ts=_ago(minutes=9))
    await store.add_event("H1", action="notified", actor="Slack", actor_kind="integration",
                          message="Posted to #mem-platform-alerts", ts=_ago(minutes=7))
    await store.add_event("H1", action="paged", actor="PagerDuty", actor_kind="integration",
                          message="On-call paged via mobile push", ts=_ago(minutes=5))
    await store.add_event("H1", action="note", actor="Priya Shah", actor_kind="human",
                          message="Looking at this now — likely the v4 refresh.", ts=_ago(minutes=2))
    await store.add_event("H1", action="monitoring", actor="System", actor_kind="system",
                          message="Live monitoring engaged", ts=service._now())

    # The remaining list rows.
    for draft in _list_rows():
        row = await service.create_alert(draft)
        created.append(row["uid"])
        if draft.status == Status.acknowledged:
            await store.update_fields(row["uid"], {"acknowledged_at": _ago(hours=2), "acknowledged_by": "Priya Shah"})
            await store.add_event(row["uid"], action="acknowledged", actor="Priya Shah",
                                  actor_kind="human", message="Acknowledged", ts=_ago(hours=2))

    return {"created": created, "count": len(created), "deleted": deleted}
