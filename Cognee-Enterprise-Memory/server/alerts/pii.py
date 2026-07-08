"""Configuration-driven PII/PHI scanner for the alerts plane.

TODAY this is a dependency-free **regex/heuristic** scanner. The PERMANENT
plan is Microsoft Presidio at ingest time; this module is deliberately
structured so that swap is a one-line change:

    1. Implement :class:`PresidioScanner.scan` (wrapping ``presidio_analyzer``).
    2. Set ``EM_ALERTS_PII_SCANNER=presidio``.

The detector only ever depends on the :class:`PiiScanner` protocol, never on
the concrete implementation, so nothing else has to change. If ``presidio``
is selected but the package isn't installed, :func:`get_scanner` logs a
warning and falls back to the regex scanner.

Scope (regex scanner): scans the text EM has **portably** — graph node
``label`` + ``description`` from ``get_graph_json`` (the same source the
duplicate detector uses, available on every backend). It does NOT see raw
chunk text; full-fidelity, context-aware detection arrives with the
Presidio-at-ingest path. Which recognizers are active is config-driven via
``EM_ALERTS_PII_ENTITIES`` (empty = all built-ins).
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional, Protocol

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

# Severity rank for picking an alert's overall severity from its findings.
_SEV_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


# ── Value objects ─────────────────────────────────────────────────────
@dataclass(frozen=True)
class PiiMatch:
    """A single recognizer hit (raw value; callers mask before display)."""
    entity: str            # recognizer name, e.g. "email"
    label: str             # human label, e.g. "Email address"
    severity: str          # critical|high|medium|low
    value: str             # the matched substring (unmasked)


@dataclass
class PiiAggregate:
    """Per-entity rollup across many texts (counts + masked samples)."""
    label: str
    severity: str
    count: int = 0
    samples: list[str] = field(default_factory=list)


# ── Validators (cut false positives the regex alone would admit) ──────
def _luhn_ok(value: str) -> bool:
    digits = [int(c) for c in re.sub(r"\D", "", value)]
    if not 13 <= len(digits) <= 19:
        return False
    checksum, parity = 0, len(digits) % 2
    for i, d in enumerate(digits):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def _ipv4_ok(value: str) -> bool:
    parts = value.split(".")
    return len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)


# ── Built-in recognizer registry ──────────────────────────────────────
@dataclass(frozen=True)
class Recognizer:
    name: str
    label: str
    severity: str
    pattern: re.Pattern
    validator: Optional[Callable[[str], bool]] = None


_BUILTIN: tuple[Recognizer, ...] = (
    Recognizer("email", "Email address", "high",
               re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    Recognizer("us_ssn", "US SSN", "critical",
               re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    Recognizer("credit_card", "Credit card", "critical",
               re.compile(r"\b(?:\d[ -]?){13,19}\b"), validator=_luhn_ok),
    Recognizer("phone", "Phone number", "medium",
               re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b")),
    Recognizer("ip_address", "IP address", "low",
               re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), validator=_ipv4_ok),
    Recognizer("aws_access_key", "AWS access key", "critical",
               re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)

_BUILTIN_NAMES = frozenset(r.name for r in _BUILTIN)


def _active_recognizers(selected: tuple[str, ...]) -> tuple[Recognizer, ...]:
    """Filter built-ins by the configured set (empty = all). Unknown names
    are ignored with a warning so a typo can't silently disable scanning."""
    if not selected:
        return _BUILTIN
    wanted = set(selected)
    unknown = wanted - _BUILTIN_NAMES
    if unknown:
        logger.warning("ignoring unknown EM_ALERTS_PII_ENTITIES: %s (known: %s)",
                       sorted(unknown), sorted(_BUILTIN_NAMES))
    chosen = tuple(r for r in _BUILTIN if r.name in wanted)
    return chosen or _BUILTIN


def mask(value: str) -> str:
    """Redact a matched value for safe display in alert evidence."""
    v = value.strip()
    if "@" in v:
        local, _, domain = v.partition("@")
        return f"{local[:1]}***@{domain[:1]}***"
    if len(v) <= 4:
        return "***"
    return f"{v[:2]}{'*' * (len(v) - 4)}{v[-2:]}"


def worst_severity(severities: list[str]) -> str:
    """Highest-rank severity among the given list (default 'medium')."""
    return max(severities, key=lambda s: _SEV_RANK.get(s, 1), default="medium")


# ── Scanner protocol + implementations ────────────────────────────────
class PiiScanner(Protocol):
    name: str

    def scan(self, text: str) -> list[PiiMatch]: ...


class RegexScanner:
    """Dependency-free recognizer-based scanner (the current default)."""

    name = "regex"

    def __init__(self, selected: tuple[str, ...] = ()) -> None:
        self._recognizers = _active_recognizers(selected)

    @property
    def recognizer_names(self) -> list[str]:
        return [r.name for r in self._recognizers]

    def scan(self, text: str) -> list[PiiMatch]:
        if not text:
            return []
        out: list[PiiMatch] = []
        for rec in self._recognizers:
            for m in rec.pattern.finditer(text):
                value = m.group(0)
                if rec.validator and not rec.validator(value):
                    continue
                out.append(PiiMatch(rec.name, rec.label, rec.severity, value))
        return out


class PresidioScanner:
    """Placeholder for the permanent Microsoft Presidio integration.

    Construction fails (and :func:`get_scanner` falls back to regex) until
    ``presidio_analyzer`` is installed and ``scan`` is implemented to map
    Presidio ``RecognizerResult``s onto :class:`PiiMatch`.
    """

    name = "presidio"

    def __init__(self, selected: tuple[str, ...] = ()) -> None:  # pragma: no cover
        # Will become: self._analyzer = AnalyzerEngine(); store ``selected``.
        import presidio_analyzer  # noqa: F401 — raises ImportError if absent
        raise NotImplementedError(
            "PresidioScanner.scan is not implemented yet; install presidio and "
            "wire AnalyzerEngine here, then this branch goes live."
        )

    def scan(self, text: str) -> list[PiiMatch]:  # pragma: no cover
        raise NotImplementedError


_instance: PiiScanner | None = None


def get_scanner() -> PiiScanner:
    """Process-wide scanner singleton selected by ``EM_ALERTS_PII_SCANNER``.

    ``presidio`` falls back to ``regex`` (with a warning) until it's ready,
    so flipping the env var early never breaks the detector.
    """
    global _instance
    if _instance is not None:
        return _instance
    selected = settings.alerts_pii_entities
    choice = settings.alerts_pii_scanner
    if choice == "presidio":
        try:
            _instance = PresidioScanner(selected)
        except Exception as exc:  # noqa: BLE001 — degrade gracefully to regex
            logger.warning("presidio scanner unavailable (%s); falling back to regex", exc)
            _instance = RegexScanner(selected)
    else:
        if choice != "regex":
            logger.warning("unknown EM_ALERTS_PII_SCANNER=%r; using regex", choice)
        _instance = RegexScanner(selected)
    return _instance


def reset_scanner() -> None:
    """Drop the cached scanner (tests / config reloads)."""
    global _instance
    _instance = None


# ── Aggregation + alert rendering (single source of truth) ────────────
def aggregate(texts: Iterable[str], scanner: "PiiScanner | None" = None) -> dict[str, PiiAggregate]:
    """Roll up scanner hits over many texts into per-entity counts + samples.

    Shared by the upload guard (raw file text) and the cognify detector (graph
    node text), so the rollup logic lives in exactly one place.
    """
    scanner = scanner or get_scanner()
    agg: dict[str, PiiAggregate] = {}
    for text in texts:
        if not text:
            continue
        for m in scanner.scan(str(text)):
            a = agg.get(m.entity)
            if a is None:
                a = PiiAggregate(label=m.label, severity=m.severity)
                agg[m.entity] = a
            a.count += 1
            masked = mask(m.value)
            if len(a.samples) < 3 and masked not in a.samples:
                a.samples.append(masked)
    return agg


def build_alert(
    collection: str,
    agg: dict[str, PiiAggregate],
    *,
    scanner_name: str,
    scope: str = "cognify",
    document: str | None = None,
    category: str = "policy",
    definition_id: str | None = None,
    blocking: bool = False,
) -> AlertCreate:
    """Render aggregated PII findings as an :class:`AlertCreate`.

    ``scope`` selects the phase-specific wording / fingerprint:
    ``"cognify"`` (graph text, collection-level) or ``"upload"`` (raw file,
    per-document). This is the ONE place a PII alert is shaped.

    ``category`` is the alert origin ('policy' | 'alert'); ``definition_id`` is
    the CPE ``policy_id`` that fired (persisted for traceability + aggregation).

    ``blocking`` (policy Action=Block) tags the alert ``"blocking"`` so the
    cognify gate holds ingestion until it is approved/resolved.
    """
    total = sum(a.count for a in agg.values())
    n_types = len(agg)
    severity = Severity(worst_severity([a.severity for a in agg.values()]))
    ordered = sorted(
        agg.items(),
        key=lambda kv: (_SEV_RANK.get(kv[1].severity, 1), kv[1].count),
        reverse=True,
    )
    summary_types = ", ".join(f"{a.label} ({a.count})" for _, a in ordered[:5])
    key_signals = [KeySignal(label=a.label, value=str(a.count), trend="up") for _, a in ordered[:5]]
    contributing_factors = [
        ContributingFactor(label="Source content contains sensitive data", category="Data", weight=60.0),
        ContributingFactor(label="No redaction / PII policy applied at ingest", category="Policy", weight=40.0),
    ]
    evidence = [
        Evidence(kind="MATCH", label=a.label,
                 detail=f"{a.count}× e.g. {', '.join(a.samples)}" if a.samples else f"{a.count}×")
        for _, a in ordered[:6]
    ]
    common = dict(
        type=AlertType.pii_flag,
        severity=severity,
        category=category,
        definition_id=definition_id,
        source_agent=(
            f"EM ingest guard ({scanner_name})" if scope == "upload"
            else f"EM PII scanner ({scanner_name})"
        ),
        detector_rule=f"pii.{scanner_name}",
        sub_type=f"{ordered[0][1].label} exposure",
        correlation_id=collection_correlation(collection),
        collection=collection,
        rca_confidence=60.0,  # heuristic regex → moderate (Presidio will raise this)
        rca_signals_count=n_types,
        contributing_factors=contributing_factors,
        evidence=evidence,
        key_signals=key_signals,
        tags=["PII"]
        + (["upload"] if scope == "upload" else [])
        + (["blocking"] if blocking else []),
    )

    if scope == "upload":
        return AlertCreate(
            **common,
            title=f"{total} possible PII match(es) in uploaded '{document}'",
            # Fingerprint is per-definition so two PII policies (e.g. a
            # policy-category and an alert-category rule) on the same document
            # produce distinct alerts instead of deduping into one.
            fingerprint=f"pii:upload:{collection}:{document}:{definition_id or 'na'}",
            document=document,
            ai_summary=(
                f"The {scanner_name} scanner found {total} possible sensitive value(s) "
                f"({summary_types}) in the raw text of '{document}' uploaded to '{collection}'. "
                f"Review before cognify so PII is not embedded into the graph. NOTE: heuristic "
                f"scan; confirm before action."
            ),
            rca_summary=(
                f"{total} value(s) matching {n_types} PII recognizer(s) were present in the "
                f"uploaded file '{document}' before any graph build. Source content carries "
                f"sensitive data with no redaction applied at ingest."
            ),
            runbook_title="Remediate PII before ingest",
            runbook_steps=[
                RunbookStep(id=1, text=f"Review the flagged values in '{document}'."),
                RunbookStep(id=2, text="Confirm true positives (heuristic scan can over-match)."),
                RunbookStep(id=3, text="Redact at source and re-upload, or exclude from cognify."),
            ],
            suggested_actions=[
                SuggestedAction(
                    id="hold-from-cognify", title="Hold file from cognify",
                    description=f"Don't include '{document}' in the next cognify until PII is reviewed.",
                    confidence=70.0, impact="prevents PII embedding", eta="~0s",
                    risk="low", reversible=True, approvals="none",
                ),
            ],
            ownership=Ownership(escalation_policy=ESCALATION, runbook="Remediate PII before ingest"),
        )

    return AlertCreate(
        **common,
        title=f"{total} possible PII match(es) across {n_types} type(s) in '{collection}'",
        fingerprint=f"pii:{collection}:{definition_id or 'na'}",
        ai_summary=(
            f"The {scanner_name} PII scanner found {total} possible sensitive value(s) "
            f"({summary_types}) in the graph text of '{collection}'. Sensitive data extracted "
            f"into the knowledge graph is retrievable by downstream agents — review and redact at "
            f"source, then re-ingest. NOTE: heuristic scan over node text; confirm before action."
        ),
        rca_summary=(
            f"{total} value(s) matching {n_types} PII recognizer(s) surfaced in '{collection}'. "
            f"The source content carries sensitive data and no redaction/PII policy was applied at "
            f"ingest, so it propagated into entity labels and summaries in the graph."
        ),
        runbook_title="Remediate PII exposure",
        runbook_steps=[
            RunbookStep(id=1, text=f"Review the flagged entities/summaries in '{collection}'."),
            RunbookStep(id=2, text="Confirm true positives (heuristic scan can over-match)."),
            RunbookStep(id=3, text="Redact or remove the sensitive values at the source."),
            RunbookStep(id=4, text=f"Re-run cognify on '{collection}' and re-scan to confirm clearance."),
        ],
        suggested_actions=[
            SuggestedAction(
                id="quarantine-pii", title="Quarantine collection from retrieval",
                description=f"Temporarily exclude '{collection}' from retrieval until PII is reviewed.",
                confidence=70.0, impact="stops PII exposure", eta="~30s",
                risk="low", reversible=True, approvals="none",
            ),
            SuggestedAction(
                id="reingest-redacted", title="Re-ingest with redaction",
                description="Re-pull the sources with PII redaction applied and rebuild the graph.",
                confidence=65.0, impact="removes PII at source", eta="~3m",
                risk="medium", reversible=True, approvals="none",
            ),
        ],
        ownership=Ownership(escalation_policy=ESCALATION, runbook="Remediate PII exposure"),
    )
