"""Assemble CPE evaluate inputs and ingestion context from EM data."""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import Any

from ..config import settings
from ..policy_client import EvaluateInput

logger = logging.getLogger(__name__)

_TEXT_EXT = frozenset(
    e.strip().lower().lstrip(".")
    for e in settings.alerts_pii_text_extensions
)


def file_content_hash(filename: str, size_bytes: int) -> str:
    """Stable hash for incremental scan (filename + size; bytes not stored in EM)."""
    raw = f"{filename}:{size_bytes}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:32]


def files_to_inputs(files: list[dict[str, Any]]) -> list[EvaluateInput]:
    out: list[EvaluateInput] = []
    for i, f in enumerate(files):
        fn = f.get("filename") or "upload.bin"
        ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
        out.append(
            EvaluateInput(
                input_id=f"file-{f.get('id', i)}",
                kind="file",
                filename=fn,
                content_type=f.get("content_type"),
                extension=ext,
                size_bytes=int(f.get("size_bytes") or 0),
                text_preview=f.get("text_preview"),
            )
        )
    return out


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


async def build_ingestion_context(collection_name: str, rec: dict[str, Any]) -> dict[str, Any]:
    """Pre-compute duplicate groups + freshness for CPE ingestion policies."""
    from ..alerts.detectors import (
        _fetch_nodes,
        cross_collection_duplicate_docs,
        document_basenames,
        duplicate_entity_groups,
        intra_collection_duplicate_docs,
    )

    ctx: dict[str, Any] = {
        "collection_name": collection_name,
        "cognify_status": rec.get("cognify_status"),
        "trust": 0,
        "age_days": 0,
        "duplicate_groups": [],
        "semantic_clusters": [],
    }

    built_at = _parse_iso(rec.get("cognify_finished_at"))
    if built_at and rec.get("cognify_status") == "succeeded":
        ctx["age_days"] = (datetime.now(timezone.utc) - built_at).total_seconds() / 86400.0

    if rec.get("cognify_status") != "succeeded":
        return ctx

    chunk_types = settings.metrics_chunk_types
    document_types = settings.metrics_document_types
    nodes = await _fetch_nodes(collection_name)

    logger.info(
        "build_ingestion_context %s: fetched %d graph nodes",
        collection_name, len(nodes),
    )

    for basename, ids in intra_collection_duplicate_docs(
        nodes, document_types=document_types
    ).items():
        ctx["duplicate_groups"].append({
            "kind": "intra_document",
            "document": basename,
            "copies": len(ids),
            "detail": f"'{basename}' ingested {len(ids)}× in '{collection_name}'",
        })

    groups = duplicate_entity_groups(
        nodes, chunk_types=chunk_types, document_types=document_types
    )
    if groups:
        redundant = sum(len(v) - 1 for v in groups.values())
        ctx["duplicate_groups"].append({
            "kind": "entity_collision",
            "groups": len(groups),
            "redundant_nodes": redundant,
            "detail": f"{len(groups)} entity label collision(s) in '{collection_name}'",
        })
    else:
        logger.info(
            "build_ingestion_context %s: no entity collisions found (node types: %s)",
            collection_name,
            sorted(set(n.get("type", "?") for n in nodes[:20])),
        )

    # Cross-collection dup (best-effort single collection scan — skip broad sweep)
    doc_index = {
        collection_name: document_basenames(
            nodes, chunk_types=chunk_types, document_types=document_types
        )
    }
    for basename, cols in cross_collection_duplicate_docs(doc_index).items():
        if len(cols) >= 2:
            ctx["duplicate_groups"].append({
                "kind": "cross_collection",
                "document": basename,
                "collections": cols,
                "detail": f"'{basename}' spans {len(cols)} collections",
            })

    # Semantic clusters via upstream wrapper
    if settings.alerts_semdup_enabled:
        from ..upstream import get_upstream
        from ..alerts import semdup as semdup_mod

        try:
            payload = await get_upstream().get_chunk_duplicates(
                collection_name,
                threshold=settings.alerts_semdup_threshold,
                min_chars=settings.alerts_semdup_min_chars,
                limit=settings.alerts_semdup_max_chunks,
            )
            logger.info(
                "build_ingestion_context %s: chunks/duplicates response keys=%s, count=%s",
                collection_name,
                list(payload.keys()) if isinstance(payload, dict) else type(payload).__name__,
                payload.get("count") if isinstance(payload, dict) else "?",
            )
            clusters = semdup_mod.clusters_from_payload(payload)
            for c in clusters[:5]:
                files = ", ".join(c.files)
                ctx["semantic_clusters"].append({
                    "kind": "semantic_duplicate",
                    "similarity": round(float(c.max_score), 4),
                    "chunk_count": len(c.members),
                    "files": c.files,
                    "document": (c.files[0] if c.files else None),
                    "detail": (
                        f"Near-duplicate chunk cluster (sim≥{settings.alerts_semdup_threshold}): "
                        f"{len(c.members)} chunks across {files or 'unknown files'}"
                    ),
                })
            logger.info(
                "build_ingestion_context %s: %d semantic cluster(s) from %d payload cluster(s)",
                collection_name, len(ctx["semantic_clusters"]), len(clusters),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("semdup fetch for policy scan failed: %s", exc)

    return ctx


async def ingestion_alert_drafts(collection_name: str, rec: dict[str, Any]) -> dict[str, list[Any]]:
    """Rich alert drafts keyed by policy_id (after CPE violation gate)."""
    from ..alerts.detectors import (
        DuplicateDetector,
        StaleContentDetector,
    )

    drafts: dict[str, list[Any]] = {
        "pol_ingestion_duplicate": [],
        "pol_ingestion_stale": [],
    }
    dup_det = DuplicateDetector()
    dup_drafts = await dup_det.run(collections=[rec])
    if dup_drafts:
        drafts["pol_ingestion_duplicate"] = list(dup_drafts)

    if settings.alerts_semdup_enabled:
        sem = await dup_det._semantic_drafts([rec])
        drafts["pol_ingestion_duplicate"].extend(sem)

    stale_det = StaleContentDetector()
    stale_drafts = await stale_det.run(collections=[rec])
    if stale_drafts:
        drafts["pol_ingestion_stale"] = list(stale_drafts)

    return drafts
