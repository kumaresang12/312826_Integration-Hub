"""Configuration-driven governance policy engine for the alerts plane.

TODAY this is a built-in, dependency-free **rule engine** over collection
metadata + metrics. The PERMANENT plan is an external governance engine
(e.g. Open Policy Agent / a GxP-Policy-Guard service); this module is
structured so that swap is a one-line change:

    1. Implement :class:`ExternalPolicyEngine.evaluate` (call your engine).
    2. Set ``EM_ALERTS_POLICY_ENGINE=external``.

The detector only ever depends on the :class:`PolicyEngine` protocol, never
on the concrete implementation. If ``external`` is selected but unavailable,
:func:`get_engine` logs a warning and falls back to the built-in ``rules``
engine (mirrors the PII Presidio fallback).

Scope (rules engine): evaluates rules over data EM already has portably — a
collection's name, cognify status, document basenames (from ``get_graph_json``)
and derived metrics (trust). Which rules are active and their thresholds are
config-driven (see ``server/config.py``).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol

from ..config import settings
from .common import ESCALATION, collection_correlation
from .models import (
    AlertCreate,
    AlertType,
    ContributingFactor,
    Evidence,
    KeySignal,
    Ownership,
    RunbookStep,
    Severity,
    SuggestedAction,
)

logger = logging.getLogger(__name__)

_SEV_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


# ── Value objects ─────────────────────────────────────────────────────
@dataclass
class PolicyContext:
    """Everything a rule may inspect about one collection."""
    collection: str
    cognify_status: Optional[str]
    documents: list[str] = field(default_factory=list)   # basenames
    trust: int = 0


@dataclass(frozen=True)
class PolicyViolation:
    rule: str               # rule name, e.g. "restricted_document"
    label: str              # human label, e.g. "Restricted document"
    severity: str           # critical|high|medium|low
    detail: str             # why it fired
    document: Optional[str] = None


@dataclass(frozen=True)
class PolicyConfig:
    """Resolved, immutable config the rules read from (no global lookups)."""
    restricted_patterns: tuple[str, ...]
    banned_extensions: tuple[str, ...]
    min_trust: int

    @classmethod
    def from_settings(cls) -> "PolicyConfig":
        return cls(
            restricted_patterns=tuple(p.lower() for p in settings.alerts_policy_restricted_patterns),
            banned_extensions=tuple(e.lower().lstrip(".") for e in settings.alerts_policy_banned_extensions),
            min_trust=settings.alerts_policy_min_trust,
        )


# ── Built-in rules ────────────────────────────────────────────────────
def _ext(basename: str) -> str:
    return basename.rsplit(".", 1)[-1].lower() if "." in basename else ""


def _rule_restricted_document(ctx: PolicyContext, cfg: PolicyConfig) -> list[PolicyViolation]:
    if not cfg.restricted_patterns:
        return []
    out: list[PolicyViolation] = []
    for doc in ctx.documents:
        low = doc.lower()
        for pat in cfg.restricted_patterns:
            if pat and pat in low:
                out.append(PolicyViolation(
                    rule="restricted_document", label="Restricted document", severity="high",
                    detail=f"'{doc}' matches restricted pattern '{pat}'", document=doc,
                ))
                break
    return out


def _rule_banned_filetype(ctx: PolicyContext, cfg: PolicyConfig) -> list[PolicyViolation]:
    if not cfg.banned_extensions:
        return []
    banned = set(cfg.banned_extensions)
    out: list[PolicyViolation] = []
    for doc in ctx.documents:
        ext = _ext(doc)
        if ext and ext in banned:
            out.append(PolicyViolation(
                rule="banned_filetype", label="Banned file type", severity="critical",
                detail=f"'{doc}' has disallowed extension '.{ext}'", document=doc,
            ))
    return out


def _rule_low_trust(ctx: PolicyContext, cfg: PolicyConfig) -> list[PolicyViolation]:
    if cfg.min_trust <= 0 or ctx.cognify_status != "succeeded":
        return []
    if ctx.trust < cfg.min_trust:
        return [PolicyViolation(
            rule="low_trust", label="Low trust", severity="medium",
            detail=f"trust {ctx.trust} below required {cfg.min_trust}",
        )]
    return []


@dataclass(frozen=True)
class Rule:
    name: str
    label: str
    fn: Callable[[PolicyContext, PolicyConfig], list[PolicyViolation]]


_BUILTIN: tuple[Rule, ...] = (
    Rule("restricted_document", "Restricted document", _rule_restricted_document),
    Rule("banned_filetype", "Banned file type", _rule_banned_filetype),
    Rule("low_trust", "Low trust", _rule_low_trust),
)

_BUILTIN_NAMES = frozenset(r.name for r in _BUILTIN)


def _active_rules(selected: tuple[str, ...]) -> tuple[Rule, ...]:
    """Filter built-ins by the configured set (empty = all). Unknown names are
    ignored with a warning so a typo can't silently disable governance."""
    if not selected:
        return _BUILTIN
    wanted = set(selected)
    unknown = wanted - _BUILTIN_NAMES
    if unknown:
        logger.warning("ignoring unknown EM_ALERTS_POLICY_RULES: %s (known: %s)",
                       sorted(unknown), sorted(_BUILTIN_NAMES))
    chosen = tuple(r for r in _BUILTIN if r.name in wanted)
    return chosen or _BUILTIN


def worst_severity(severities: list[str]) -> str:
    return max(severities, key=lambda s: _SEV_RANK.get(s, 1), default="medium")


# ── Engine protocol + implementations ─────────────────────────────────
class PolicyEngine(Protocol):
    name: str

    def evaluate(self, ctx: PolicyContext) -> list[PolicyViolation]: ...


class RuleEngine:
    """Dependency-free, config-driven rule engine (the current default)."""

    name = "rules"

    def __init__(self, selected: tuple[str, ...] = (), cfg: PolicyConfig | None = None) -> None:
        self._rules = _active_rules(selected)
        self._cfg = cfg or PolicyConfig.from_settings()

    @property
    def rule_names(self) -> list[str]:
        return [r.name for r in self._rules]

    def evaluate(self, ctx: PolicyContext) -> list[PolicyViolation]:
        out: list[PolicyViolation] = []
        for rule in self._rules:
            try:
                out.extend(rule.fn(ctx, self._cfg))
            except Exception as exc:  # noqa: BLE001 — one rule must not break the rest
                logger.warning("policy rule %s failed on %s: %s", rule.name, ctx.collection, exc)
        return out


class ExternalPolicyEngine:
    """Placeholder for the permanent external governance integration (OPA / etc.).

    Construction fails (and :func:`get_engine` falls back to the rule engine)
    until the governance client is installed/configured and ``evaluate`` maps
    its decisions onto :class:`PolicyViolation`.
    """

    name = "external"

    def __init__(self, selected: tuple[str, ...] = ()) -> None:  # pragma: no cover
        raise NotImplementedError(
            "ExternalPolicyEngine.evaluate is not implemented yet; wire your "
            "governance engine here, then this branch goes live."
        )

    def evaluate(self, ctx: PolicyContext) -> list[PolicyViolation]:  # pragma: no cover
        raise NotImplementedError


_instance: PolicyEngine | None = None


def get_engine() -> PolicyEngine:
    """Process-wide engine singleton selected by ``EM_ALERTS_POLICY_ENGINE``.

    ``external`` falls back to ``rules`` (with a warning) until it's ready, so
    flipping the env var early never breaks the detector.
    """
    global _instance
    if _instance is not None:
        return _instance
    selected = settings.alerts_policy_rules
    choice = settings.alerts_policy_engine
    if choice == "external":
        try:
            _instance = ExternalPolicyEngine(selected)
        except Exception as exc:  # noqa: BLE001 — degrade gracefully to rules
            logger.warning("external policy engine unavailable (%s); falling back to rules", exc)
            _instance = RuleEngine(selected)
    else:
        if choice != "rules":
            logger.warning("unknown EM_ALERTS_POLICY_ENGINE=%r; using rules", choice)
        _instance = RuleEngine(selected)
    return _instance


def reset_engine() -> None:
    """Drop the cached engine (tests / config reloads)."""
    global _instance
    _instance = None


# ── Alert rendering (single source of truth) ──────────────────────────
def build_alert(
    collection: str,
    rule: str,
    label: str,
    violations: list[PolicyViolation],
    *,
    engine_name: str,
    scope: str = "cognify",
    blocking: bool = False,
    category: str = "policy",
    definition_id: str | None = None,
) -> AlertCreate:
    """Render violations of ONE rule as an :class:`AlertCreate`.

    ``scope`` selects the phase-specific wording / fingerprint:
    ``"cognify"`` (graph documents — now one alert PER DOCUMENT so the row can be
    aggregated to collection level) or ``"upload"`` (one file at the ingest
    boundary, can be blocking). This is the ONE place a policy alert is shaped.

    ``category`` is the alert origin ('policy' | 'alert'); ``definition_id`` is
    the CPE ``policy_id`` that fired (persisted for traceability + aggregation).
    """
    severity = Severity(worst_severity([v.severity for v in violations]))
    distinct_docs = sorted({v.document for v in violations if v.document})
    key_signals = [KeySignal(label="Violations", value=str(len(violations)), trend="up")]
    if distinct_docs:
        key_signals.append(KeySignal(label="Documents", value=str(len(distinct_docs))))
    evidence = [Evidence(kind="POLICY", label=v.rule, detail=v.detail) for v in violations[:6]]
    common = dict(
        type=AlertType.policy,
        severity=severity,
        detector_rule=f"policy.{rule}",
        sub_type=label,
        correlation_id=collection_correlation(collection),
        collection=collection,
        category=category,
        definition_id=definition_id,
        rca_signals_count=len(violations),
        contributing_factors=[
            ContributingFactor(label=f"Policy '{label}' not enforced at ingest", category="Policy", weight=70.0),
            ContributingFactor(label="Non-compliant source content admitted", category="Data", weight=30.0),
        ],
        evidence=evidence,
        key_signals=key_signals,
    )

    if scope == "upload":
        doc = distinct_docs[0] if distinct_docs else "upload"
        verb = "blocked at upload" if blocking else "flagged at upload"
        return AlertCreate(
            **common,
            title=f"'{doc}' {verb}: policy '{label}'",
            source_agent=f"EM ingest guard ({engine_name})",
            # Per-definition fingerprint: two policies sharing a rule_type must
            # not collapse into one alert (e.g. policy vs alert category).
            fingerprint=f"policy:upload:{collection}:{rule}:{doc}:{definition_id or 'na'}",
            document=doc,
            ai_summary=(
                f"At upload to '{collection}', '{doc}' violated policy '{label}'. "
                + ("The upload was rejected before ingestion. "
                   if blocking else "It was allowed but flagged for review. ")
                + "Governance is enforced before content is embedded into the graph."
            ),
            rca_summary=(
                f"'{doc}' breached '{label}' at the ingest boundary for '{collection}'. The "
                f"governing policy is enforced at upload so non-compliant content does not reach "
                f"the vector store / graph."
            ),
            rca_confidence=90.0,
            runbook_title="Resolve upload policy violation",
            runbook_steps=[
                RunbookStep(id=1, text=f"Confirm '{doc}' against the governing policy."),
                RunbookStep(id=2, text="Remediate (rename / convert / remove restricted content) at source."),
                RunbookStep(id=3, text=f"Re-upload the compliant file to '{collection}'."),
            ],
            suggested_actions=[
                SuggestedAction(
                    id="reject-upload",
                    title="Keep upload rejected" if blocking else "Reject and request fix",
                    description=f"Do not ingest '{doc}' until it complies with '{label}'.",
                    confidence=85.0, impact="prevents non-compliant ingest", eta="~0s",
                    risk="low", reversible=True, approvals="none",
                ),
            ],
            ownership=Ownership(escalation_policy=ESCALATION, runbook="Resolve upload policy violation"),
            tags=["policy", "upload"] + (["blocking"] if blocking else []),
        )

    # cognify scope (collection-level, one alert per rule)
    if distinct_docs:
        title = f"{len(distinct_docs)} document(s) violate policy '{label}' in '{collection}'"
        affected = f"{len(distinct_docs)} document(s) ({', '.join(distinct_docs[:3])}"
        affected += ", …)" if len(distinct_docs) > 3 else ")"
    else:
        title = f"Policy '{label}' breached in '{collection}'"
        affected = "the collection"
    # Document-scoped fingerprint so dedup is per document (collection view is
    # derived by aggregation, not by a collapsed collection-level row).
    doc_fp = f":{distinct_docs[0]}" if len(distinct_docs) == 1 else ""
    return AlertCreate(
        **common,
        title=title,
        source_agent=f"EM policy engine ({engine_name})",
        fingerprint=f"policy:{collection}:{rule}{doc_fp}:{definition_id or 'na'}",
        document=distinct_docs[0] if len(distinct_docs) == 1 else None,
        ai_summary=(
            f"The {engine_name} policy engine flagged {len(violations)} '{label}' violation(s) "
            f"affecting {affected} in '{collection}'. Governed content that breaches policy should "
            f"be reviewed and remediated before it is served to agents."
        ),
        rca_summary=(
            f"{len(violations)} '{label}' violation(s) were detected in '{collection}'. The "
            f"governing policy was not enforced at ingest, so non-compliant content entered the "
            f"collection and is now retrievable."
        ),
        rca_confidence=85.0,
        runbook_title="Remediate policy violation",
        runbook_steps=[
            RunbookStep(id=1, text=f"Review the flagged item(s) in '{collection}'."),
            RunbookStep(id=2, text="Confirm the violation against the governing policy."),
            RunbookStep(id=3, text="Remove or remediate the non-compliant content at source."),
            RunbookStep(id=4, text=f"Re-run cognify on '{collection}' and re-scan to confirm compliance."),
        ],
        suggested_actions=[
            SuggestedAction(
                id="quarantine-policy", title="Quarantine from retrieval",
                description=f"Temporarily exclude the affected content in '{collection}' from retrieval.",
                confidence=75.0, impact="stops policy exposure", eta="~30s",
                risk="low", reversible=True, approvals="none",
            ),
        ],
        ownership=Ownership(escalation_policy=ESCALATION, runbook="Remediate policy violation"),
        tags=["policy"],
    )
