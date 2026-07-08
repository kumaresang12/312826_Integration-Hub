"""Alert domain model — enums and Pydantic request/response schemas.

This is the canonical contract the UI team integrates against. The shapes
below map 1:1 to the Figma screens:

* list + filter bar + summary cards  → :class:`AlertListItem`, :class:`AlertSummary`
* alert detail (identification, AI summary, key signals, ownership/SLA,
  related)                            → :class:`AlertDetail`
* activity log                       → :class:`AlertEvent`
* root-cause analysis                → :class:`RCA`
* AI remediation + runbook           → :class:`Remediation`
* alert status (lifecycle + SLA)     → :class:`LifecycleStage`, :class:`SLATracker`
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Enums ─────────────────────────────────────────────────────────────
class AlertType(str, Enum):
    hallucination = "hallucination"
    stale_content = "stale_content"
    duplicate = "duplicate"
    pii_flag = "pii_flag"
    policy = "policy"


class Severity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class Status(str, Enum):
    """The simple lifecycle the product asked for."""
    open = "open"
    acknowledged = "acknowledged"
    resolved = "resolved"
    dismissed = "dismissed"


class Stage(str, Enum):
    """The richer lifecycle shown on the Alert-status screen."""
    opened = "opened"
    triaged = "triaged"
    acknowledged = "acknowledged"
    assigned = "assigned"
    in_remediation = "in_remediation"
    mitigated = "mitigated"
    resolved = "resolved"
    post_mortem = "post_mortem"


class ActorKind(str, Enum):
    system = "system"
    ai = "ai"
    human = "human"
    integration = "integration"


# Human-readable labels for the UI (kept server-side so every client agrees).
TYPE_LABELS: dict[str, str] = {
    AlertType.hallucination: "Hallucination",
    AlertType.stale_content: "Stale content",
    AlertType.duplicate: "Duplicate",
    AlertType.pii_flag: "PII Flag",
    AlertType.policy: "Policy",
}

# Default severity → priority mapping (overridable per alert).
SEVERITY_PRIORITY: dict[str, str] = {
    Severity.critical: "P1",
    Severity.high: "P2",
    Severity.medium: "P3",
    Severity.low: "P4",
}

# Ordered lifecycle stages for the status screen.
STAGE_ORDER: list[str] = [s.value for s in Stage]


# ── Nested value objects (stored as JSONB) ────────────────────────────
class KeySignal(BaseModel):
    label: str
    value: str
    trend: Optional[str] = None        # "up" | "down" | "flat"
    delta: Optional[str] = None        # e.g. "-18% vs baseline"


class ContributingFactor(BaseModel):
    label: str
    category: str                      # Data | Model | Infra | Policy
    weight: float = 0.0                # 0..100 (percent contribution)


class Evidence(BaseModel):
    kind: str                          # METRIC | LOG | TRACE …
    label: str
    detail: str


class SuggestedAction(BaseModel):
    id: str
    title: str
    description: str = ""
    confidence: float = 0.0            # 0..100
    impact: Optional[str] = None       # e.g. "+9% confidence"
    eta: Optional[str] = None          # e.g. "~30s"
    risk: str = "low"
    reversible: bool = True
    approvals: str = "none"


class RunbookStep(BaseModel):
    id: int
    text: str
    done: bool = False


class RelatedAlert(BaseModel):
    uid: str
    title: str
    detected_at: Optional[str] = None


class Ownership(BaseModel):
    owner_team: Optional[str] = None
    on_call: Optional[str] = None
    escalation_policy: Optional[str] = None
    runbook: Optional[str] = None


# ── Create / ingest payload (used by detectors AND external systems) ──
class AlertCreate(BaseModel):
    type: AlertType
    title: str
    severity: Severity = Severity.medium
    source_agent: Optional[str] = None
    detector_rule: Optional[str] = None
    sub_type: Optional[str] = None
    # Dedup key — repeated detections with the same fingerprint bump
    # ``occurrences`` + ``last_seen`` instead of inserting a duplicate row.
    fingerprint: Optional[str] = None
    correlation_id: Optional[str] = None
    priority: Optional[str] = None
    environment: Optional[str] = None
    region: Optional[str] = None
    tenant: Optional[str] = None
    # Origin category: 'alert' (systematic static rule) or 'policy' (policy violation).
    category: str = "alert"
    # Affected asset (TEXT labels kept for display/back-compat).
    collection: Optional[str] = None
    document: Optional[str] = None
    chunks: Optional[int] = None
    # Resolved dataset/document relationships (FKs). When omitted, the service
    # resolves them from em_collections/em_files using collection + document.
    collection_name: Optional[str] = None
    dataset_id: Optional[str] = None
    document_pk: Optional[int] = None
    docset_id: Optional[str] = None
    # CPE policy_id that produced this alert (for policy-origin alerts).
    definition_id: Optional[str] = None
    # AI summary / blast radius
    ai_summary: Optional[str] = None
    customer_facing: bool = False
    blast_radius_queries: Optional[int] = None
    agents_affected: Optional[int] = None
    users_impacted: Optional[int] = None
    # SLA overrides (seconds)
    ack_sla_seconds: Optional[int] = None
    resolve_sla_seconds: Optional[int] = None
    # Rich nested blocks
    key_signals: list[KeySignal] = Field(default_factory=list)
    ownership: Optional[Ownership] = None
    rca_summary: Optional[str] = None
    rca_confidence: Optional[float] = None
    rca_signals_count: Optional[int] = None
    contributing_factors: list[ContributingFactor] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    runbook_title: Optional[str] = None
    runbook_steps: list[RunbookStep] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)
    related_alerts: list[RelatedAlert] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    # Allow seeding with explicit uid + timestamps (demo / migration).
    uid: Optional[str] = None
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    status: Optional[Status] = None


# ── Read models ───────────────────────────────────────────────────────
class AlertListItem(BaseModel):
    uid: str
    title: str
    type: str
    type_label: str
    severity: str
    priority: Optional[str] = None
    status: str
    source_agent: Optional[str] = None
    collection: Optional[str] = None
    category: str = "alert"
    collection_name: Optional[str] = None
    dataset_id: Optional[str] = None
    detected_at: Optional[str] = None
    occurrences: int = 1


class SLAState(BaseModel):
    sla_seconds: Optional[int] = None
    elapsed_seconds: Optional[int] = None
    remaining_seconds: Optional[int] = None
    state: str = "n/a"                  # on_track | breached | met | n/a
    deadline: Optional[str] = None


class SLATracker(BaseModel):
    acknowledge: SLAState = Field(default_factory=SLAState)
    resolve: SLAState = Field(default_factory=SLAState)


class LifecycleStage(BaseModel):
    stage: str
    reached: bool = False
    at: Optional[str] = None
    actor: Optional[str] = None


class AlertEvent(BaseModel):
    id: int
    ts: str
    actor: Optional[str] = None
    actor_kind: str = ActorKind.system.value
    action: str
    message: Optional[str] = None
    meta: dict[str, Any] = Field(default_factory=dict)


class RCA(BaseModel):
    summary: Optional[str] = None
    confidence: Optional[float] = None
    signals_count: Optional[int] = None
    contributing_factors: list[ContributingFactor] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class Remediation(BaseModel):
    runbook_title: Optional[str] = None
    runbook_steps: list[RunbookStep] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)


class AlertDetail(AlertListItem):
    fingerprint: Optional[str] = None
    correlation_id: Optional[str] = None
    sub_type: Optional[str] = None
    detector_rule: Optional[str] = None
    environment: Optional[str] = None
    region: Optional[str] = None
    tenant: Optional[str] = None
    document: Optional[str] = None
    document_pk: Optional[int] = None
    docset_id: Optional[str] = None
    definition_id: Optional[str] = None
    chunks: Optional[int] = None
    ai_summary: Optional[str] = None
    customer_facing: bool = False
    blast_radius_queries: Optional[int] = None
    agents_affected: Optional[int] = None
    users_impacted: Optional[int] = None
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None
    acknowledged_at: Optional[str] = None
    acknowledged_by: Optional[str] = None
    resolved_at: Optional[str] = None
    resolved_by: Optional[str] = None
    key_signals: list[KeySignal] = Field(default_factory=list)
    ownership: Ownership = Field(default_factory=Ownership)
    rca: RCA = Field(default_factory=RCA)
    remediation: Remediation = Field(default_factory=Remediation)
    related_alerts: list[RelatedAlert] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    sla: SLATracker = Field(default_factory=SLATracker)
    lifecycle: list[LifecycleStage] = Field(default_factory=list)


class SummaryCards(BaseModel):
    open_alerts: int = 0
    hallucination_risk_pct: Optional[float] = None
    pii_detections: int = 0
    stale_content_pct: Optional[float] = None


class AlertSummary(BaseModel):
    cards: SummaryCards = Field(default_factory=SummaryCards)
    total: int = 0
    by_type: dict[str, int] = Field(default_factory=dict)
    by_severity: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)


# ── Action payloads ───────────────────────────────────────────────────
class TransitionRequest(BaseModel):
    actor: Optional[str] = None
    actor_kind: ActorKind = ActorKind.human
    note: Optional[str] = None


class AssignRequest(BaseModel):
    owner_team: Optional[str] = None
    on_call: Optional[str] = None
    actor: Optional[str] = None
    actor_kind: ActorKind = ActorKind.human


class NoteRequest(BaseModel):
    actor: Optional[str] = None
    actor_kind: ActorKind = ActorKind.human
    action: str = "note"
    message: str


class ScanRequest(BaseModel):
    collection: Optional[str] = None   # None → scan all collections
    types: list[AlertType] = Field(default_factory=list)  # empty → all enabled
