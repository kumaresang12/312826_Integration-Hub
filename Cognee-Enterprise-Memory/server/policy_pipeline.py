"""Stage-1 policy pipeline — draft store → full Policy Engine scan → EM alerts.

Architecture:
  upload      → MinIO draft only (no scan, no upstream)
  policy scan → raw scan + temp upstream add/cognify + ingestion scan → all done
  cognify     → gate (all stages done, no blocking alerts) → delete upstream +
                delete drafts → final store → re-add upstream → final cognify
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from .config import settings
from . import draft_store
from . import store as em_store
from .alerts import service as alerts_service
from .alerts import store as alerts_store
from .alerts.models import AlertCreate
from .policy_client import (
    EvaluateResponse,
    PolicyBindingRef,
    PolicyEngineError,
    ScanDocument,
    ScanOptions,
    ScanResponse,
    scan_collection,
)
from .ingest.text_extraction import text_preview_for_scan
from .policy_scan import adapters, scan_mapper, store as scan_store
from .upstream import UpstreamError, get_upstream

logger = logging.getLogger(__name__)

_VECTOR_SIGNALS = frozenset({"vector", "graph", "metadata"})


@dataclass
class PipelineResult:
    blocked: bool = False
    block_detail: list[str] = field(default_factory=list)
    alert_uids: list[str] = field(default_factory=list)
    alerts_created: int = 0
    alerts_deduped: int = 0
    scan_response: ScanResponse | None = None
    scan_run_id: str | None = None
    needs_vector_pipeline: bool = False
    files_scanned: int = 0
    files_skipped: int = 0
    files_promoted: int = 0
    message: str = ""
    draft_meta: dict[str, dict[str, Any]] = field(default_factory=dict)
    phases: list[Any] = field(default_factory=list)


# ── Helpers ───────────────────────────────────────────────────────────

def _bindings_to_refs(bindings: list[dict[str, Any]]) -> list[PolicyBindingRef]:
    out: list[PolicyBindingRef] = []
    for b in bindings:
        if not b.get("policy_id"):
            continue
        enf = b.get("enforcement") if isinstance(b.get("enforcement"), dict) else {}
        out.append(
            PolicyBindingRef(
                policy_id=b["policy_id"],
                stage=b.get("stage", "upload"),
                name=b.get("name", ""),
                rule_type=b.get("rule_type", ""),
                signal_class=b.get("signal_class", "raw"),
                enforcement=enf,
                enabled=bool(b.get("enabled", True)),
            )
        )
    return out


def _has_vector_policies(bindings: list[dict[str, Any]]) -> bool:
    for b in bindings:
        if not b.get("enabled", True):
            continue
        sig = (b.get("signal_class") or "raw").lower()
        if sig in _VECTOR_SIGNALS or b.get("stage") == "ingestion":
            return True
    return False


def _has_raw_policies(bindings: list[dict[str, Any]]) -> bool:
    for b in bindings:
        if not b.get("enabled", True):
            continue
        sig = (b.get("signal_class") or "raw").lower()
        if sig == "raw" or b.get("stage") == "upload":
            return True
    return False


def _required_stages(bindings: list[dict[str, Any]]) -> set[str]:
    """Determine which scan stages the attached policies require."""
    stages: set[str] = set()
    for b in bindings:
        if not b.get("enabled", True):
            continue
        if _has_raw_policies([b]):
            stages.add("upload")
        if _has_vector_policies([b]):
            stages.add("ingestion")
    return stages


def _policy_pipeline_active(rec: dict[str, Any]) -> bool:
    """True when the full policy scan pipeline is in effect."""
    return bool(
        settings.policy_scan_enabled
        and settings.policy_engine_enabled
        and settings.draft_store_enabled
        and (rec.get("policy_bindings") or [])
    )


# ── Cognify gate ──────────────────────────────────────────────────────

async def validate_cognify_policy_gate(collection_name: str, rec: dict[str, Any]) -> None:
    """Block cognify unless ALL required policy stages are scanned.

    Only applies when EM_POLICY_SCAN_ENABLED=true and policies are attached.
    Blocking alerts (Action=Block) also prevent cognify.
    Flag/PII (allow-category) alerts do NOT block.
    """
    if not _policy_pipeline_active(rec):
        return

    bindings = rec.get("policy_bindings") or []
    required = _required_stages(bindings)
    if not required:
        return

    files = await em_store.list_files(collection_name)
    if not files:
        return

    for f in files:
        fn = f.get("filename") or "?"
        st = await scan_store.get_scan_state(collection_name, fn)
        done = set(st.get("stages_done") or []) if st else set()
        missing = required - done
        if missing:
            raise PolicyEngineError(
                f"Run policy scan before cognify — file '{fn}' missing stage(s): "
                f"{', '.join(sorted(missing))}."
            )

    blocking = await alerts_store.count_open_blocking_alerts_for_collection(collection_name)
    if blocking > 0:
        raise PolicyEngineError(
            f"Resolve {blocking} blocking alert(s) before cognify (flag/PII alerts are OK)."
        )


# ── Upload (draft only) ──────────────────────────────────────────────

async def store_drafts_only(
    collection_name: str,
    rec: dict[str, Any],
    files: list[tuple[str, bytes, str | None]],
) -> dict[str, dict[str, Any]]:
    """Upload path: write raw bytes to draft store only — no scan, no upstream."""
    tenant_id = rec.get("tenant_id") or settings.default_tenant_id
    draft_meta: dict[str, dict[str, Any]] = {}
    for filename, content, _ctype in files:
        base = filename or "upload.bin"
        draft_uri, content_hash = await draft_store.put_draft(
            tenant_id, collection_name, base, content,
        )
        preview, extraction_status = text_preview_for_scan(base, content or b"")
        if not draft_uri:
            logger.warning(
                "draft store write failed for %s/%s — policy scan may miss PII",
                collection_name, base,
            )
        if not preview:
            logger.warning(
                "no text extracted at upload for %s/%s (status=%s)",
                collection_name, base, extraction_status,
            )
        draft_meta[base] = {
            "draft_uri": draft_uri,
            "content_hash": content_hash,
            "pipeline_status": "draft",
            "text_preview": preview,
            "extraction_status": extraction_status,
        }
    return draft_meta


# ── Policy scan (full: raw + temp cognify + ingestion) ────────────────

async def _build_scan_documents_from_drafts(
    collection_name: str,
    bindings: list[dict[str, Any]],
    *,
    incremental: bool,
    force: bool,
) -> tuple[list[ScanDocument], int]:
    """Load draft/raw_scanned files for Policy scan."""
    registered = await em_store.list_files(collection_name)
    documents: list[ScanDocument] = []
    skipped = 0
    required = _required_stages(bindings)
    for i, f in enumerate(registered):
        fn = f.get("filename") or ""
        ch = f.get("content_hash") or adapters.file_content_hash(
            fn, int(f.get("size_bytes") or 0),
        )
        if incremental and not force:
            st = await scan_store.get_scan_state(collection_name, fn)
            if st and st.get("content_hash") == ch:
                done = set(st.get("stages_done") or [])
                if required <= done:
                    skipped += 1
                    continue

        detail = f.get("classify_detail") or {}
        if isinstance(detail, str):
            try:
                import json as _json
                detail = _json.loads(detail)
            except (ValueError, TypeError):
                detail = {}

        preview = detail.get("policy_text_preview")
        extraction_status = detail.get("policy_extraction_status") or "skipped"
        raw: bytes | None = None
        draft_uri = f.get("draft_uri")
        if not preview and draft_uri:
            raw = await draft_store.read_draft(draft_uri)
            if raw:
                preview, extraction_status = text_preview_for_scan(fn, raw)
        if not preview:
            logger.warning(
                "policy scan has no text for %s/%s (draft_uri=%s, extraction=%s)",
                collection_name, fn, bool(draft_uri), extraction_status,
            )
        ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
        documents.append(
            ScanDocument(
                input_id=f"file-{f.get('id', i)}",
                filename=fn,
                content_type=f.get("content_type"),
                extension=ext,
                size_bytes=int(f.get("size_bytes") or 0),
                text_preview=preview,
                extraction_status=extraction_status,
                content_hash=ch,
                draft_uri=draft_uri,
            )
        )
    return documents, skipped


async def _add_drafts_to_upstream(collection_name: str, documents: list[ScanDocument]) -> int:
    """Push draft files to upstream for temp cognify (vector/graph build)."""
    registered = {f["filename"]: f for f in await em_store.list_files(collection_name)}
    logger.info(
        "temp-add %s: %d documents to push, %d registered files (names: %s)",
        collection_name, len(documents), len(registered), list(registered.keys()),
    )
    payload: list[tuple[str, bytes, str | None]] = []
    for doc in documents:
        meta = registered.get(doc.filename)
        if not meta:
            logger.warning("temp-add %s: doc '%s' not in registered files", collection_name, doc.filename)
            continue
        draft_uri = meta.get("draft_uri")
        if not draft_uri:
            logger.warning("temp-add %s: doc '%s' has no draft_uri", collection_name, doc.filename)
            continue
        raw = await draft_store.read_draft(draft_uri)
        if raw is None:
            logger.warning("temp-add %s: draft missing from MinIO for '%s' (uri=%s)", collection_name, doc.filename, draft_uri)
            continue
        logger.info("temp-add %s: read %d bytes for '%s'", collection_name, len(raw), doc.filename)
        payload.append((doc.filename, raw, meta.get("content_type")))

    if not payload:
        logger.warning("temp-add %s: NO files to push to upstream (payload empty)", collection_name)
        return 0

    try:
        add_resp = await get_upstream().add_files(collection_name, payload)
        logger.info("temp-add %s: upstream add_files returned: %s", collection_name, str(add_resp)[:200])
    except UpstreamError as exc:
        raise PolicyEngineError(f"upstream temp-add failed: {exc.detail}") from exc
    return len(payload)


async def _persist_scan_alerts(
    scan_resp: ScanResponse,
    *,
    collection_name: str,
    rec: dict[str, Any],
    policy_meta: dict[str, dict[str, Any]],
    run_id: str,
) -> tuple[int, int, list[str]]:
    created = 0
    deduped = 0
    uids: list[str] = []

    for phase in scan_resp.phases:
        if phase.skipped_reason:
            continue
        if phase.phase == "raw":
            eval_resp = EvaluateResponse(
                request_id=scan_resp.request_id,
                results=phase.results,
                aggregate_action=phase.aggregate_action,
            )
            drafts = scan_mapper.upload_scan_alerts(
                eval_resp, collection=collection_name, policy_meta=policy_meta,
            )
        else:
            eval_resp = EvaluateResponse(
                request_id=scan_resp.request_id,
                results=phase.results,
                aggregate_action=phase.aggregate_action,
            )
            violated = scan_mapper.violated_policy_ids(eval_resp)
            pre = await adapters.ingestion_alert_drafts(collection_name, rec)
            drafts = []
            for pid in violated:
                pid_drafts = pre.get(pid, [])
                cat = (policy_meta.get(pid) or {}).get("category")
                for dft in pid_drafts:
                    dft.definition_id = pid
                    if cat:
                        dft.category = cat
                drafts.extend(pid_drafts)

        for draft in _tag_scan(drafts, run_id):
            row = await alerts_service.create_alert(draft)
            uids.append(row["uid"])
            if int(row.get("occurrences", 1)) == 1:
                created += 1
            else:
                deduped += 1

    return created, deduped, uids


def _tag_scan(drafts: list[AlertCreate], run_id: str) -> list[AlertCreate]:
    out: list[AlertCreate] = []
    for d in drafts:
        tags = list(d.tags or [])
        tags.append(f"scan_run:{run_id}")
        d.tags = tags
        out.append(d)
    return out


def _collect_block_detail(scan_resp: ScanResponse) -> list[str]:
    out: list[str] = []
    for phase in scan_resp.phases:
        for r in phase.results:
            for v in r.violations:
                doc = v.document or "upload"
                out.append(f"{doc}: {v.detail}")
    return out


async def run_collection_scan(
    collection_name: str,
    rec: dict[str, Any],
    *,
    incremental: bool = True,
    force: bool = False,
) -> PipelineResult:
    """Policy scan — runs ALL attached stages: raw scan + temp cognify + ingestion scan."""
    result = PipelineResult()
    bindings = rec.get("policy_bindings") or []
    if not settings.policy_engine_enabled:
        result.message = "policy engine disabled"
        return result
    if not bindings:
        result.message = "no policies attached on collection"
        return result

    tenant_id = rec.get("tenant_id") or settings.default_tenant_id
    refs = _bindings_to_refs(bindings)
    policy_meta = {b["policy_id"]: b for b in bindings if b.get("policy_id")}
    run_raw = _has_raw_policies(bindings)
    run_vector = _has_vector_policies(bindings)

    documents, files_skipped = await _build_scan_documents_from_drafts(
        collection_name, bindings, incremental=incremental, force=force,
    )
    result.files_skipped = files_skipped
    if not documents:
        result.message = "no documents to scan (all up-to-date)"
        return result

    stages = []
    if run_raw:
        stages.append("raw")
    if run_vector:
        stages.append("vector")
    run = await scan_store.create_run(collection_name, stages or ["raw"])
    run_id = run["run_id"]
    messages: list[str] = []

    # ── Phase 1: raw/upload scan (text-based, from draft store) ───────
    raw_resp: ScanResponse | None = None
    if run_raw:
        try:
            raw_resp = await scan_collection(
                tenant_id=tenant_id,
                collection=collection_name,
                policy_bindings=refs,
                documents=documents,
                context={"collection_name": collection_name, "phase": "raw"},
                options=ScanOptions(incremental=incremental, force=force, run_raw=True, run_vector=False),
            )
        except PolicyEngineError as exc:
            await scan_store.finish_run(run_id, status="failed", summary={"error": str(exc)})
            raise
        result.phases.extend(raw_resp.phases)
        messages.append(raw_resp.message)
        result.files_scanned = raw_resp.documents_scanned

        policy_action = settings.alerts_upload_policy_action
        blocking = raw_resp.blocked or raw_resp.aggregate_action == "block"
        if blocking and "block" in policy_action:
            result.blocked = True
            result.block_detail = _collect_block_detail(raw_resp)

        if "alert" in policy_action:
            c, d, u = await _persist_scan_alerts(
                raw_resp, collection_name=collection_name, rec=rec,
                policy_meta=policy_meta, run_id=run_id,
            )
            result.alerts_created += c
            result.alerts_deduped += d
            result.alert_uids.extend(u)

        for doc in documents:
            await scan_store.upsert_scan_state(
                collection_name, doc.filename, doc.content_hash or "", "upload", run_id,
            )
            await em_store.set_file_pipeline_status(collection_name, doc.filename, "raw_scanned")

        # NOTE: a Block violation does NOT short-circuit the scan. Enforcement is
        # centralized at the cognify gate (blocking-tagged alerts must be
        # approved/resolved). Completing every required stage here avoids a
        # deadlock where an unscanned ingestion stage would fail the gate on a
        # "missing stage" error that a re-scan (still blocked) could never clear.

    # ── Phase 2: ingestion scan (requires vectors/graph) ──────────────
    if run_vector:
        added = await _add_drafts_to_upstream(collection_name, documents)
        messages.append(f"{added} file(s) added to upstream for scan")
        result.files_scanned = max(result.files_scanned, len(documents))

        try:
            cognify_resp = await get_upstream().cognify_routed(
                collection_name,
                {},
                default_store_type="vector_graph",
            )
            logger.info("temp cognify %s returned: %s", collection_name, str(cognify_resp)[:300])
        except Exception as exc:  # noqa: BLE001
            logger.warning("temp cognify for policy scan %s failed: %s", collection_name, exc)
            await scan_store.finish_run(run_id, status="failed", summary={"error": str(exc)})
            raise PolicyEngineError(f"temp cognify for scan failed: {exc}") from exc

        fresh_rec = await em_store.get(collection_name) or rec
        fresh_rec["cognify_status"] = "succeeded"
        ctx = await adapters.build_ingestion_context(collection_name, fresh_rec)
        ctx["collection_name"] = collection_name
        ctx["cognify_status"] = "succeeded"

        logger.info(
            "ingestion scan context for %s: duplicate_groups=%d, semantic_clusters=%d, ctx_keys=%s",
            collection_name,
            len(ctx.get("duplicate_groups") or []),
            len(ctx.get("semantic_clusters") or []),
            list(ctx.keys()),
        )
        if ctx.get("duplicate_groups"):
            logger.info("duplicate_groups: %s", ctx["duplicate_groups"])
        if ctx.get("semantic_clusters"):
            logger.info("semantic_clusters: %s", ctx["semantic_clusters"])

        try:
            vec_resp = await scan_collection(
                tenant_id=tenant_id,
                collection=collection_name,
                policy_bindings=refs,
                documents=[],
                context=ctx,
                options=ScanOptions(incremental=incremental, force=force, run_raw=False, run_vector=True),
            )
        except PolicyEngineError as exc:
            await scan_store.finish_run(run_id, status="failed", summary={"error": str(exc)})
            raise

        result.phases.extend(vec_resp.phases)
        messages.append(vec_resp.message)

        c, d, u = await _persist_scan_alerts(
            vec_resp, collection_name=collection_name, rec=fresh_rec,
            policy_meta=policy_meta, run_id=run_id,
        )
        result.alerts_created += c
        result.alerts_deduped += d
        result.alert_uids.extend(u)

        for doc in documents:
            await scan_store.upsert_scan_state(
                collection_name, doc.filename, doc.content_hash or "", "ingestion", run_id,
            )

        result.scan_response = vec_resp
    elif raw_resp:
        result.scan_response = raw_resp

    result.scan_run_id = run_id
    result.message = ". ".join(m for m in messages if m)
    await scan_store.finish_run(
        run_id, status="succeeded",
        summary={
            "message": result.message,
            "alerts_created": result.alerts_created,
            "stages": stages,
        },
    )
    return result


# ── Cognify with policy flow ──────────────────────────────────────────

async def cognify_with_policy_flow(collection_name: str, rec: dict[str, Any]) -> dict[str, Any]:
    """Full cognify when EM_POLICY_SCAN_ENABLED: wipe temp → final store → real cognify.

    Steps:
      1. Delete the upstream dataset (wipes temp vectors/graph from policy scan)
      2. Move files draft → final store (em-store-final)
      3. Re-add files from final store to upstream
      4. Cognify (build real vectors/graph)
      5. Finalize metadata (draft_uri -> NULL, pipeline_status = 'promoted')
      6. Delete draft MinIO objects (only after the build + metadata are committed,
         so a mid-flight failure never strands data in draft-only)
    """
    tenant_id = rec.get("tenant_id") or settings.default_tenant_id

    # 1. Wipe temp upstream dataset built during policy scan
    try:
        deleted = await get_upstream().delete_dataset(collection_name)
        if deleted:
            logger.info("cognify %s: deleted temp upstream dataset", collection_name)
    except Exception as exc:  # noqa: BLE001
        logger.warning("cognify %s: delete_dataset failed (continuing): %s", collection_name, exc)

    # 2 + 3. Move drafts to final store, delete draft objects
    registered = await em_store.list_files(collection_name)
    candidates = [f for f in registered if f.get("draft_uri")]
    payload: list[tuple[str, bytes, str | None]] = []
    draft_uris: list[str] = []
    finalize_rows: list[tuple[str, str, str]] = []

    for meta in candidates:
        fn = meta["filename"]
        draft_uri = meta.get("draft_uri")
        if not draft_uri:
            continue
        raw = await draft_store.read_draft(draft_uri)
        if raw is None:
            logger.warning("cognify %s: draft missing for %s", collection_name, fn)
            continue
        final_uri, ch = await draft_store.put_final(tenant_id, collection_name, fn, raw)
        if not final_uri:
            logger.warning("cognify %s: final store write failed for %s", collection_name, fn)
            continue
        payload.append((fn, raw, meta.get("content_type")))
        draft_uris.append(draft_uri)
        finalize_rows.append((fn, final_uri, ch))

    # 4. Re-add from final store to upstream
    if payload:
        try:
            await get_upstream().add_files(collection_name, payload)
        except UpstreamError as exc:
            raise PolicyEngineError(f"cognify upstream re-add failed: {exc.detail}") from exc

    # 5. Cognify (real build)
    # Use the routed path so the collection's ontology template and per-file
    # store_type decisions are honoured — same logic as _run_cognify() in
    # collections.py, but called here to avoid a circular import.
    ontology: tuple[bytes, str | None] | None = None
    store_types: dict[str, str] = {}
    default_store_type = settings.store_routing_default
    try:
        tpl = await em_store.get_ontology_template(collection_name)
        if tpl is not None:
            ontology = (tpl[0], tpl[2])  # (bytes, format_hint)
        prof = await em_store.get_collection_profile(collection_name)
        if prof and prof.get("default_store_type"):
            default_store_type = prof["default_store_type"]
        if settings.store_routing_enabled:
            store_types = await em_store.get_file_store_types(collection_name) or {}
    except Exception as exc:  # noqa: BLE001 — routing/ontology is best-effort
        logger.warning(
            "cognify_with_policy_flow %s: profile/routing load failed: %s",
            collection_name, exc,
        )

    if ontology is not None or store_types:
        # Routed cognify: passes ontology + per-file store_type map to upstream.
        # Empty store_types map is fine — router falls back to default_store_type
        # (vector_graph), so the ontology is still forwarded to all graph docs.
        result = await get_upstream().cognify_routed(
            collection_name,
            store_types,
            default_store_type=em_store.normalize_store_type(default_store_type),
            ontology=ontology,
        )
        logger.info(
            "cognify_with_policy_flow %s: routed cognify ontology=%s store_types=%d",
            collection_name, ontology is not None, len(store_types),
        )
    else:
        result = await get_upstream().cognify(collection_name)

    # 6. Finalize metadata (draft_uri -> NULL, final_uri set, pipeline_status='promoted')
    for fn, final_uri, ch in finalize_rows:
        await em_store.finalize_file_to_final_store(
            collection_name, fn, final_uri=final_uri, content_hash=ch,
        )

    # 7. Only now (final build + metadata committed) delete the draft objects so a
    #    mid-flight failure never strands data in draft-only. Temp vectors/graph from
    #    the policy-scan dataset were already wiped in step 1 (delete_dataset).
    await draft_store.delete_drafts(draft_uris)
    logger.info(
        "cognify %s: promoted %d file(s) to final store, drafts removed",
        collection_name, len(draft_uris),
    )

    return result
