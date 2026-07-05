"""Shared API contract for the Common Policy Engine."""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

Stage = Literal["upload", "ingestion", "retrieval", "generation"]
PolicyStatus = Literal["passed", "violated", "error"]
EnforcementAction = Literal["allow", "alert", "block"]
AggregateAction = Literal["allow", "alert", "block"]
SignalClass = Literal["raw", "vector", "graph", "metadata"]
PolicyAction = Literal["block", "alert", "flag_redact", "flag_notify", "log"]
TemplateLifecycle = Literal["active", "review"]
SeverityLevel = Literal["critical", "high", "medium", "low"]


class EnforcementConfig(BaseModel):
    on_violation: EnforcementAction = "alert"


class PolicyTemplateSummary(BaseModel):
    policy_id: str
    tenant_id: str
    stage: Stage
    name: str
    description: str = ""
    version: str = "1.0.0"
    severity_default: str = "medium"
    enforcement: EnforcementConfig = Field(default_factory=EnforcementConfig)
    rule_type: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    signal_class: SignalClass = "raw"
    policy_type: str = "Security"
    action: PolicyAction = "alert"
    lifecycle: TemplateLifecycle = "active"


class PolicyListResponse(BaseModel):
    tenant_id: str
    stage: Optional[Stage] = None
    policies: list[PolicyTemplateSummary] = Field(default_factory=list)
    by_stage: dict[str, list[PolicyTemplateSummary]] = Field(default_factory=dict)


class PolicyCreateRequest(BaseModel):
    policy_id: str
    tenant_id: str = "*"
    stage: Stage
    name: str
    description: str = ""
    version: str = "1.0.0"
    severity_default: str = "medium"
    enforcement: EnforcementConfig = Field(default_factory=EnforcementConfig)
    rule_type: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    signal_class: SignalClass = "raw"
    policy_type: str = "Security"
    action: PolicyAction = "alert"
    lifecycle: TemplateLifecycle = "active"


class PolicyPatchRequest(BaseModel):
    """Partial update for admin UI (Action / Severity / Status)."""
    action: PolicyAction | None = None
    severity_default: SeverityLevel | str | None = None
    lifecycle: TemplateLifecycle | None = None
    enabled: bool | None = None
    parameters: dict[str, Any] | None = None


class ResourceRef(BaseModel):
    type: str
    id: str
    tenant_id: Optional[str] = None


class EvaluateInput(BaseModel):
    input_id: str
    kind: str = "file"
    filename: Optional[str] = None
    content_type: Optional[str] = None
    extension: Optional[str] = None
    size_bytes: Optional[int] = None
    text_preview: Optional[str] = None
    score: Optional[float] = None


class EvaluateRequest(BaseModel):
    request_id: Optional[str] = None
    tenant_id: str
    stage: Stage
    source_module: str = "enterprise_memory"
    policy_ids: list[str] = Field(default_factory=list)
    resource: ResourceRef
    inputs: list[EvaluateInput] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)


class PolicyViolationOut(BaseModel):
    rule: str
    severity: str
    detail: str
    document: Optional[str] = None
    evidence: dict[str, Any] = Field(default_factory=dict)


class PolicyResultOut(BaseModel):
    policy_id: str
    status: PolicyStatus
    action: EnforcementAction
    policy_action: PolicyAction = "alert"
    violations: list[PolicyViolationOut] = Field(default_factory=list)


class EvaluateResponse(BaseModel):
    request_id: str
    results: list[PolicyResultOut] = Field(default_factory=list)
    aggregate_action: AggregateAction = "allow"


# ── Stage-1 collection scan (orchestrated in Policy Engine) ────────────
class PolicyBindingRef(BaseModel):
    """Policy snapshot from EM collection (user-selected templates)."""
    policy_id: str
    stage: Stage
    name: str = ""
    rule_type: str = ""
    signal_class: SignalClass = "raw"
    enforcement: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class ScanDocument(BaseModel):
    input_id: str
    filename: str
    content_type: Optional[str] = None
    extension: Optional[str] = None
    size_bytes: Optional[int] = None
    text_preview: Optional[str] = None
    extraction_status: Optional[str] = None
    content_hash: Optional[str] = None
    draft_uri: Optional[str] = None
    scan_skip: bool = False


class ScanOptions(BaseModel):
    incremental: bool = True
    force: bool = False
    run_raw: bool = True
    run_vector: bool = True


class ScanRequest(BaseModel):
    request_id: Optional[str] = None
    tenant_id: str
    collection: str
    source_module: str = "enterprise_memory"
    policy_bindings: list[PolicyBindingRef] = Field(default_factory=list)
    documents: list[ScanDocument] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    options: ScanOptions = Field(default_factory=ScanOptions)


class ScanPhaseResult(BaseModel):
    phase: Literal["raw", "vector"]
    stage: Stage
    policy_ids: list[str] = Field(default_factory=list)
    aggregate_action: AggregateAction = "allow"
    results: list[PolicyResultOut] = Field(default_factory=list)
    skipped_reason: Optional[str] = None


class ScanResponse(BaseModel):
    request_id: str
    blocked: bool = False
    needs_vector_pipeline: bool = False
    phases: list[ScanPhaseResult] = Field(default_factory=list)
    results: list[PolicyResultOut] = Field(default_factory=list)
    aggregate_action: AggregateAction = "allow"
    documents_scanned: int = 0
    documents_skipped: int = 0
    message: str = ""
