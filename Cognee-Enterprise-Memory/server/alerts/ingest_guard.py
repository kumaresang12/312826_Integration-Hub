"""Pre-cognify ingest guard — governance + PII checks AT FILE UPLOAD.

Governance (policy) is delegated to the Common Policy Engine when
``EM_POLICY_ENGINE_ENABLED=true``; otherwise the built-in EM rule engine is used.
PII remains in EM for Phase 1.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from ..config import settings
from ..ingest.text_extraction import extract_text_for_pii, is_pii_scannable
from . import pii as pii_mod
from . import policy as policy_mod
from . import policy_mapper as cpe_map
from .detectors import _basename
from .models import AlertCreate

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {"off", "alert", "block", "block_alert"}


def _norm_action(value: str) -> str:
    v = (value or "").strip().lower()
    if v not in _VALID_ACTIONS:
        logger.warning("invalid upload action %r; using 'alert'", value)
        return "alert"
    return v


def _is_text_like(filename: str) -> bool:
    return is_pii_scannable(filename or "")


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except (UnicodeDecodeError, AttributeError):
        return ""


@dataclass
class UploadScan:
    """Outcome of scanning an upload batch."""
    blocked: bool = False
    block_detail: list[str] = field(default_factory=list)
    alerts: list[AlertCreate] = field(default_factory=list)


async def scan_upload(
    collection: str,
    files: list[tuple[str, bytes, str]],
    *,
    tenant_id: str | None = None,
    policy_bindings: list[dict[str, Any]] | None = None,
    app_id: str | None = None,
) -> UploadScan:
    """Scan an upload batch BEFORE it's sent upstream."""
    scan = UploadScan()
    if not settings.alerts_enabled or not settings.alerts_scan_on_upload:
        return scan

    policy_action = _norm_action(settings.alerts_upload_policy_action)
    pii_action = _norm_action(settings.alerts_upload_pii_action)

    # ── Governance (policy) ──
    if policy_action != "off":
        blocking = "block" in policy_action
        alerting = "alert" in policy_action

        if settings.policy_engine_enabled:
            from ..policy_client import (
                PolicyEngineError,
                evaluate_upload,
                upload_policy_ids,
            )

            tid = tenant_id or settings.default_tenant_id
            pids = upload_policy_ids(policy_bindings or [])
            try:
                cpe_resp = await evaluate_upload(
                    tenant_id=tid,
                    collection_name=collection,
                    policy_ids=pids,
                    files=files,
                    app_id=app_id,
                )
            except PolicyEngineError as exc:
                logger.warning("CPE evaluate failed for %s: %s", collection, exc)
                if settings.policy_engine_fail_closed:
                    scan.blocked = True
                    scan.block_detail.append(f"policy engine unavailable: {exc}")
                return scan

            cpe_blocking = cpe_map.cpe_aggregate_blocks(cpe_resp) and blocking
            meta = {
                b["policy_id"]: b
                for b in (policy_bindings or [])
                if b.get("policy_id")
            }
            if alerting and cpe_map.cpe_has_violations(cpe_resp):
                scan.alerts.extend(
                    cpe_map.cpe_results_to_alerts(
                        cpe_resp,
                        collection=collection,
                        policy_meta=meta,
                        scope="upload",
                        blocking=cpe_blocking,
                    )
                )
            if cpe_blocking:
                scan.blocked = True
                for result in cpe_resp.results:
                    for v in result.violations:
                        doc = v.document or "upload"
                        scan.block_detail.append(f"{doc}: {v.detail}")
        else:
            engine = policy_mod.get_engine()
            grouped: dict[str, tuple[str, list[policy_mod.PolicyViolation]]] = {}
            for filename, _content, _ct in files:
                base = _basename(filename) or (filename or "upload.bin")
                ctx = policy_mod.PolicyContext(
                    collection=collection, cognify_status=None, documents=[base], trust=0,
                )
                for v in engine.evaluate(ctx):
                    if not v.document:
                        continue
                    grouped.setdefault(v.rule, (v.label, []))[1].append(v)
            for rule, (label, viols) in grouped.items():
                if alerting:
                    scan.alerts.append(
                        policy_mod.build_alert(
                            collection, rule, label, viols,
                            engine_name=engine.name, scope="upload", blocking=blocking,
                        )
                    )
                if blocking:
                    scan.blocked = True
                    for v in viols:
                        scan.block_detail.append(
                            f"{v.document or 'upload'}: {label}"
                        )

    # ── PII (raw text of text-like files) ──
    if pii_action != "off":
        scanner = pii_mod.get_scanner()
        blocking = "block" in pii_action
        alerting = "alert" in pii_action
        for filename, content, _ct in files:
            if not _is_text_like(filename or ""):
                continue
            extracted = extract_text_for_pii(filename or "", content or b"")
            text = extracted.text or ""
            if not text:
                continue
            agg = pii_mod.aggregate([text], scanner)
            if not agg:
                continue
            base = _basename(filename) or filename
            if alerting:
                scan.alerts.append(
                    pii_mod.build_alert(
                        collection, agg, scanner_name=scanner.name,
                        scope="upload", document=base,
                    )
                )
            if blocking:
                scan.blocked = True
                scan.block_detail.append(
                    f"{base}: PII ({', '.join(a.label for a in agg.values())})"
                )

    return scan
