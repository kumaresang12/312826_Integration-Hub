"""Built-in rule evaluators migrated from EM RuleEngine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from ..models import EvaluateInput, PolicyViolationOut


@dataclass(frozen=True)
class RuleViolation:
    rule: str
    label: str
    severity: str
    detail: str
    document: Optional[str] = None
    evidence: dict[str, Any] | None = None


def _ext(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def _basename(path: str | None) -> str:
    if not path:
        return ""
    return path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].lower()


def eval_restricted_document(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
) -> list[RuleViolation]:
    patterns = [str(p).lower() for p in parameters.get("patterns", []) if p]
    if not patterns:
        return []
    out: list[RuleViolation] = []
    for inp in inputs:
        doc = _basename(inp.filename) or (inp.filename or "upload")
        low = doc.lower()
        for pat in patterns:
            if pat and pat in low:
                out.append(
                    RuleViolation(
                        rule="restricted_document",
                        label="Restricted document",
                        severity=severity_default if severity_default != "medium" else "high",
                        detail=f"'{doc}' matches restricted pattern '{pat}'",
                        document=doc,
                        evidence={"matched_pattern": pat},
                    )
                )
                break
    return out


def eval_banned_filetype(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
) -> list[RuleViolation]:
    banned = {str(e).lower().lstrip(".") for e in parameters.get("extensions", []) if e}
    if not banned:
        return []
    out: list[RuleViolation] = []
    for inp in inputs:
        doc = _basename(inp.filename) or (inp.filename or "upload")
        ext = (inp.extension or _ext(doc)).lower().lstrip(".")
        if ext and ext in banned:
            out.append(
                RuleViolation(
                    rule="banned_filetype",
                    label="Banned file type",
                    severity=severity_default if severity_default != "medium" else "critical",
                    detail=f"'{doc}' has disallowed extension '.{ext}'",
                    document=doc,
                    evidence={"extension": ext},
                )
            )
    return out


def eval_low_trust(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    context: dict[str, Any],
    severity_default: str,
) -> list[RuleViolation]:
    min_trust = int(parameters.get("min_trust", 0) or 0)
    if min_trust <= 0:
        return []
    trust = int(context.get("trust", 0) or 0)
    cognify_status = context.get("cognify_status")
    if cognify_status != "succeeded" or trust >= min_trust:
        return []
    return [
        RuleViolation(
            rule="low_trust",
            label="Low trust",
            severity=severity_default,
            detail=f"trust {trust} below required {min_trust}",
            evidence={"trust": trust, "min_trust": min_trust},
        )
    ]


def eval_allowed_filetypes(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[RuleViolation]:
    allowed = {str(e).lower().lstrip(".") for e in parameters.get("extensions", []) if e}
    if not allowed:
        return []
    out: list[RuleViolation] = []
    for inp in inputs:
        doc = _basename(inp.filename) or (inp.filename or "upload")
        ext = (inp.extension or _ext(doc)).lower().lstrip(".")
        if ext and ext not in allowed:
            out.append(
                RuleViolation(
                    rule="allowed_filetypes",
                    label="File type restriction",
                    severity=severity_default if severity_default != "medium" else "critical",
                    detail=f"'{doc}' extension '.{ext}' not in allowlist",
                    document=doc,
                    evidence={"extension": ext, "allowed": sorted(allowed)},
                )
            )
    return out


def eval_pii_scan(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    severity_default: str,
    context: dict[str, Any] | None = None,
) -> list[RuleViolation]:
    from .pii_rules import scan_text

    entities = tuple(str(e) for e in parameters.get("entities", []) if e)
    min_hits = int(parameters.get("min_hits", 1) or 1)
    out: list[RuleViolation] = []
    for inp in inputs:
        text = inp.text_preview or ""
        if not text:
            continue
        matches = scan_text(text, entities)
        if len(matches) < min_hits:
            continue
        doc = _basename(inp.filename) or (inp.filename or "upload")
        labels = sorted({m.label for m in matches})
        out.append(
            RuleViolation(
                rule="pii_scan",
                label="PII detection",
                severity=severity_default if severity_default != "medium" else "critical",
                detail=f"PII detected in '{doc}': {', '.join(labels)}",
                document=doc,
                evidence={
                    "entities": [m.entity for m in matches[:10]],
                    "count": len(matches),
                },
            )
        )
    return out


def eval_duplicate_content(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    context: dict[str, Any],
    severity_default: str,
) -> list[RuleViolation]:
    groups = context.get("duplicate_groups") or []
    semantic = context.get("semantic_clusters") or []
    if not groups and not semantic:
        return []
    out: list[RuleViolation] = []
    for g in groups:
        kind = g.get("kind", "duplicate")
        detail = g.get("detail") or f"Duplicate {kind} detected"
        out.append(
            RuleViolation(
                rule="duplicate_content",
                label="Duplicate detection",
                severity=severity_default if severity_default != "medium" else "medium",
                detail=detail,
                document=g.get("document"),
                evidence=g,
            )
        )
    for cluster in semantic:
        out.append(
            RuleViolation(
                rule="duplicate_content",
                label="Duplicate detection",
                severity=severity_default,
                detail=cluster.get("detail") or "Semantic near-duplicate chunks detected",
                evidence=cluster,
            )
        )
    return out


def eval_relevance_threshold(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    context: dict[str, Any] | None = None,
    severity_default: str,
) -> list[RuleViolation]:
    """Retrieval-time: flag chunks whose similarity score is below the threshold."""
    min_score = float(parameters.get("min_score", 0.72))
    ctx = context or {}
    scores_map = ctx.get("chunk_scores") or {}
    out: list[RuleViolation] = []
    for inp in inputs:
        score = inp.score
        if score is None:
            raw = scores_map.get(inp.input_id)
            score = float(raw) if raw is not None else None
        if score is None:
            continue
        if float(score) < min_score:
            label = inp.filename or inp.input_id
            out.append(
                RuleViolation(
                    rule="relevance_threshold",
                    label="Relevance score threshold",
                    severity=severity_default,
                    detail=(
                        f"Chunk '{label}' score {float(score):.4f} "
                        f"below minimum {min_score}"
                    ),
                    document=inp.input_id,
                    evidence={"score": float(score), "min_score": min_score},
                )
            )
    return out


def eval_stale_content(
    inputs: list[EvaluateInput],
    parameters: dict[str, Any],
    *,
    context: dict[str, Any],
    severity_default: str,
) -> list[RuleViolation]:
    stale_days = int(parameters.get("stale_days", 90) or 90)
    age_days = float(context.get("age_days", 0) or 0)
    cognify_status = context.get("cognify_status")
    if cognify_status != "succeeded" or age_days < stale_days:
        return []
    collection = context.get("collection_name", "collection")
    return [
        RuleViolation(
            rule="stale_content",
            label="Stale content",
            severity=severity_default if severity_default != "medium" else "high",
            detail=f"Collection '{collection}' last built {int(age_days)}d ago (>{stale_days}d SLA)",
            evidence={"age_days": age_days, "stale_days": stale_days},
        )
    ]


def to_violation_out(v: RuleViolation) -> PolicyViolationOut:
    return PolicyViolationOut(
        rule=v.rule,
        severity=v.severity,
        detail=v.detail,
        document=v.document,
        evidence=v.evidence or {},
    )
