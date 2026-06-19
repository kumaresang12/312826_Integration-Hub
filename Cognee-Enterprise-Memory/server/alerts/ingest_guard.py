"""Pre-cognify ingest guard — governance + PII checks AT FILE UPLOAD.

Rationale: some signals don't need the knowledge graph and shouldn't wait for
cognify. Catching banned/restricted/PII content at the door means it can be
**blocked or alerted before it's chunked, embedded and made retrievable** —
which is the whole point of governance/PII controls.

Split of responsibility:
  * **upload (this module)** — `banned_filetype` + `restricted_document`
    (filename), and `pii_flag` on the RAW text of text-like files.
  * **cognify (`detectors.py`)** — `duplicate` (structural) + `low_trust`
    (metric); `stale_content` via scan/scheduler.

The enforcement ACTION is config-driven (no hard-coded route):
``off | alert | block | block_alert`` — see ``EM_ALERTS_UPLOAD_POLICY_ACTION``
and ``EM_ALERTS_UPLOAD_PII_ACTION``. Reuses the SAME pluggable engines as the
post-cognify detectors (``pii.get_scanner`` / ``policy.get_engine``), so the
Presidio / external-governance swaps apply here too.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..config import settings
from . import pii as pii_mod
from . import policy as policy_mod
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
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in set(settings.alerts_pii_text_extensions)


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


# Alert rendering lives in ``alerts.policy`` / ``alerts.pii`` (single source of
# truth, shared with the cognify-phase detectors). This module only orchestrates
# the upload-phase scan + enforcement; it shapes no alerts itself.


# ── Scan entry point ──────────────────────────────────────────────────
def scan_upload(collection: str, files: list[tuple[str, bytes, str]]) -> UploadScan:
    """Scan an upload batch BEFORE it's sent upstream.

    ``files`` = ``[(filename, content_bytes, content_type), ...]``. Returns an
    :class:`UploadScan` with any draft alerts and whether the batch must be
    blocked (per the configured actions). Never raises — callers decide what to
    do with ``blocked``.
    """
    scan = UploadScan()
    if not settings.alerts_enabled or not settings.alerts_scan_on_upload:
        return scan

    policy_action = _norm_action(settings.alerts_upload_policy_action)
    pii_action = _norm_action(settings.alerts_upload_pii_action)

    # ── Governance (filename-based) ──
    if policy_action != "off":
        engine = policy_mod.get_engine()
        blocking = "block" in policy_action
        alerting = "alert" in policy_action
        for filename, _content, _ct in files:
            base = _basename(filename) or (filename or "upload.bin")
            ctx = policy_mod.PolicyContext(
                collection=collection, cognify_status=None, documents=[base], trust=0,
            )
            grouped: dict[str, tuple[str, list[policy_mod.PolicyViolation]]] = {}
            for v in engine.evaluate(ctx):
                if not v.document:           # skip non-filename rules (e.g. low_trust)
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
                    scan.block_detail.append(f"{base}: {label}")

    # ── PII (raw text of text-like files) ──
    if pii_action != "off":
        scanner = pii_mod.get_scanner()
        blocking = "block" in pii_action
        alerting = "alert" in pii_action
        for filename, content, _ct in files:
            if not _is_text_like(filename or ""):
                continue
            text = _decode(content)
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
