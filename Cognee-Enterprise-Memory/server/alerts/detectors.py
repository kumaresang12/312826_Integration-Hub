"""Detector framework + built-in detectors.

A *detector* inspects the memory layer and emits :class:`AlertCreate`
drafts; the service layer persists them (with fingerprint dedup). Detectors
run either on ingestion (after a successful cognify) or on demand via
``POST /api/v1/alerts/scan``.

Reality of what's computable from EM today:

* ``stale_content``  — IMPLEMENTED. Collection-level: flags a collection
  whose last successful build is older than ``EM_ALERTS_STALE_DAYS``.
  (Per-document staleness needs per-doc ingestion timestamps that upstream
  cognee doesn't expose yet.)
* ``duplicate``      — IMPLEMENTED (graph-level): redundant entity nodes
  within a collection + the same source document ingested twice into one
  collection + the same source document spread across multiple collections,
  all derived from the graph JSON EM already pulls. NOTE:
  semantic near-duplicate CHUNKS (cosine ≥ τ over embeddings) are NOT
  covered here — EM never receives chunk embeddings or the full chunk-text
  corpus, so that finer signal must arrive from an upstream detector via
  ``POST /api/v1/alerts``.
* ``hallucination``  — STUB. Needs a retrieval-eval harness + LLM judge.
* ``pii_flag``       — IMPLEMENTED (config-driven). A pluggable scanner
  (``server/alerts/pii.py``) runs over graph node ``label`` + ``description``
  text. Today it's a dependency-free regex/heuristic scanner; the permanent
  plan is Microsoft Presidio, which swaps in via ``EM_ALERTS_PII_SCANNER``
  without touching the detector. Raw chunk-text scanning still belongs to the
  future Presidio-at-ingest path. Disable with ``EM_ALERTS_PII_ENABLED=false``.
* ``policy``         — IMPLEMENTED (config-driven). A pluggable governance
  engine (``server/alerts/policy.py``) evaluates rules over collection
  metadata + metrics (restricted document names, banned file types, low
  trust). Today it's a built-in rule engine; the permanent plan is an external
  governance engine (OPA / GxP-Policy-Guard) via ``EM_ALERTS_POLICY_ENGINE``,
  swappable without touching the detector. Disable with
  ``EM_ALERTS_POLICY_ENABLED=false``.

The stubs are intentional, documented no-ops: the corresponding alert types
are fed by EXTERNAL detectors via ``POST /api/v1/alerts`` (the Figma shows
sources like "Presidio scanner", "GxP-Policy-Guard", retrieval agents).
Implement a stub's ``run`` when the required capability lands.
"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any, Iterable

from .. import store as base_store
from ..config import settings
from .. import metrics as M
from ..metrics import DEFAULT_CHUNK_TYPES, DEFAULT_DOCUMENT_TYPES
from . import pii as pii_mod
from . import policy as policy_mod
from . import semdup as semdup_mod
from .common import ESCALATION as _ESCALATION, collection_correlation as _collection_correlation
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

# ``_ESCALATION`` and ``_collection_correlation`` now live in ``alerts.common``
# (re-imported above) so the engines/guard can share them without import cycles.


class Detector:
    """Base detector. Subclasses set ``type`` and implement ``run``."""

    type: AlertType

    async def run(self, *, collections: list[dict[str, Any]]) -> list[AlertCreate]:
        raise NotImplementedError


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


class StaleContentDetector(Detector):
    """Flag collections whose last successful build exceeds the stale SLA."""

    type = AlertType.stale_content

    async def run(self, *, collections: list[dict[str, Any]]) -> list[AlertCreate]:
        drafts: list[AlertCreate] = []
        now = datetime.now(timezone.utc)
        stale_days = settings.alerts_stale_days
        for rec in collections:
            if rec.get("cognify_status") != "succeeded":
                continue
            built = _parse_iso(rec.get("cognify_finished_at"))
            if built is None:
                continue
            age_days = (now - built).total_seconds() / 86400.0
            if age_days < stale_days:
                continue
            name = rec.get("name") or "(unknown)"
            sev = Severity.high if age_days >= 2 * stale_days else Severity.medium
            over_by = max(0, int(age_days - stale_days))
            drafts.append(
                AlertCreate(
                    type=AlertType.stale_content,
                    title=f"{name} not refreshed in {int(age_days)}+ days (>{stale_days}-day SLA)",
                    severity=sev,
                    source_agent="EM stale-content detector",
                    detector_rule="freshness.last_build_age",
                    sub_type="Freshness SLA breach",
                    fingerprint=f"stale_content:{name}",
                    correlation_id=_collection_correlation(name),
                    collection=name,
                    ai_summary=(
                        f"Collection '{name}' was last rebuilt {int(age_days)} days ago, "
                        f"breaching the {stale_days}-day freshness SLA. Re-ingest the source "
                        f"and re-run cognify to refresh embeddings and graph."
                    ),
                    key_signals=[
                        KeySignal(label="Age", value=f"{int(age_days)}d", trend="up",
                                  delta=f">{stale_days}d SLA"),
                        KeySignal(label="SLA budget", value=f"-{over_by}d", trend="down",
                                  delta="over SLA"),
                        KeySignal(label="Last built", value=built.date().isoformat(), trend="flat"),
                    ],
                    rca_summary=(
                        f"Collection '{name}' has not been rebuilt for {int(age_days)} days — "
                        f"{over_by} day(s) past the {stale_days}-day freshness SLA. The likely "
                        f"cause is that the source changed (or was expected to) without a "
                        f"re-ingest, so retrieval is serving stale embeddings and graph nodes."
                    ),
                    rca_confidence=95.0,
                    rca_signals_count=1,
                    contributing_factors=[
                        ContributingFactor(label="No re-ingest since last successful build",
                                           category="Data", weight=70.0),
                        ContributingFactor(label="No scheduled refresh / CDC trigger on collection",
                                           category="Infra", weight=30.0),
                    ],
                    evidence=[
                        Evidence(kind="METRIC", label="last build age",
                                 detail=f"{int(age_days)}d (SLA {stale_days}d) on '{name}'"),
                    ],
                    runbook_title="Refresh stale collection",
                    runbook_steps=[
                        RunbookStep(id=1, text=f"Confirm the source documents behind '{name}' are current."),
                        RunbookStep(id=2, text=f"Re-upload any changed sources into '{name}'."),
                        RunbookStep(id=3, text=f"Re-run cognify on '{name}' to rebuild embeddings + graph."),
                        RunbookStep(id=4, text="Verify freshness clears, then resolve the alert."),
                    ],
                    suggested_actions=[
                        SuggestedAction(
                            id="recognify", title=f"Re-run cognify on '{name}'",
                            description=("Rebuild embeddings and graph from the current sources to "
                                         "clear the freshness breach."),
                            confidence=90.0, impact="resets age to 0d", eta="~2-5m",
                            risk="low", reversible=True, approvals="none",
                        ),
                    ],
                    ownership=Ownership(escalation_policy=_ESCALATION, runbook="Refresh stale collection"),
                    tags=["freshness"],
                )
            )
        return drafts


class _StubDetector(Detector):
    """Documented no-op for capabilities not yet available inside EM."""

    _reason = "not implemented in EM; fed by an external detector via POST /api/v1/alerts"

    async def run(self, *, collections: list[dict[str, Any]]) -> list[AlertCreate]:
        logger.debug("detector %s skipped: %s", self.type, self._reason)
        return []


# ── Duplicate detection (graph-level, EM-native) ──────────────────────
# These pure helpers work off the upstream graph JSON that EM already pulls
# (id/label/type/file_path/description — see backends.cognee._normalize_node).
# They cover *structural* duplication: redundant entity nodes within a
# collection and the same source document ingested into multiple
# collections. Semantic near-duplicate CHUNKS (cosine >= tau over embeddings)
# ARE now covered too — see ``alerts.semdup`` + ``DuplicateDetector._semantic_
# drafts``, which ask the upstream wrapper (``/api/v1/chunks/duplicates``) to
# embed + cluster chunks server-side by cosine similarity (only clusters cross
# the wire). Invoked by ``run_detectors`` for SCOPED (single-collection) scans.
_WS = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s]")


def _norm_label(value: str | None) -> str:
    s = (value or "").lower().strip()
    s = _PUNCT.sub(" ", s)
    return _WS.sub(" ", s).strip()


def _basename(path: str | None) -> str:
    if not path:
        return ""
    return path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].lower()


def _nodes(graph_json: dict[str, Any]) -> list[dict[str, Any]]:
    return ((graph_json or {}).get("subgraph") or {}).get("nodes") or []


async def _fetch_nodes(name: str) -> list[dict[str, Any]]:
    """Best-effort fetch of a collection's graph nodes (advisory scans)."""
    from ..upstream import get_upstream
    try:
        graph = await get_upstream().get_graph_json(name)
    except Exception as exc:  # noqa: BLE001 — advisory scan must not raise
        logger.debug("get_graph_json(%s) failed: %s", name, exc)
        return []
    return _nodes(graph)


def duplicate_entity_groups(
    nodes: list[dict[str, Any]],
    *,
    min_group: int = 2,
    chunk_types: Iterable[str] = DEFAULT_CHUNK_TYPES,
    document_types: Iterable[str] = DEFAULT_DOCUMENT_TYPES,
) -> dict[str, list[str]]:
    """Entity nodes that collapse to the same normalised label.

    Chunk/document nodes are excluded; only groups with ``>= min_group``
    *distinct* node ids are returned (a real entity-resolution gap, not a
    single node seen twice). ``chunk_types`` / ``document_types`` classify
    node ``type`` strings (case-insensitive) and are backend-configurable.
    """
    non_entity = {str(t).lower() for t in chunk_types} | {str(t).lower() for t in document_types}
    groups: dict[str, list[str]] = {}
    for n in nodes:
        t = str(n.get("type") or "").lower()
        if t in non_entity:
            continue
        key = _norm_label(n.get("label") or n.get("description"))
        if not key:
            continue
        nid = str(n.get("id") or "")
        if nid and nid not in groups.setdefault(key, []):
            groups[key].append(nid)
    return {k: v for k, v in groups.items() if len(v) >= min_group}


def document_basenames(
    nodes: list[dict[str, Any]],
    *,
    chunk_types: Iterable[str] = DEFAULT_CHUNK_TYPES,
    document_types: Iterable[str] = DEFAULT_DOCUMENT_TYPES,
) -> set[str]:
    """Distinct source-document file names referenced by a collection's graph."""
    doc_like = {str(t).lower() for t in chunk_types} | {str(t).lower() for t in document_types}
    out: set[str] = set()
    for n in nodes:
        t = str(n.get("type") or "").lower()
        if t in doc_like:
            b = _basename(n.get("file_path"))
            if b:
                out.add(b)
    return out


def cross_collection_duplicate_docs(
    doc_index: dict[str, set[str]],
) -> dict[str, list[str]]:
    """Source documents that appear in more than one collection.

    ``doc_index`` maps collection name → set of document basenames; the
    result maps each shared basename → the (sorted) collections it spans.
    """
    inverted: dict[str, set[str]] = {}
    for collection, names in doc_index.items():
        for name in names:
            inverted.setdefault(name, set()).add(collection)
    return {name: sorted(cols) for name, cols in inverted.items() if len(cols) >= 2}


def intra_collection_duplicate_docs(
    nodes: list[dict[str, Any]],
    *,
    document_types: Iterable[str] = DEFAULT_DOCUMENT_TYPES,
) -> dict[str, list[str]]:
    """The SAME source document ingested more than once into ONE collection.

    Keyed by document basename → the distinct document-node ids that share
    it (only basenames with ``>= 2`` distinct document nodes are returned).
    Only ``document_types`` nodes are considered — chunk nodes legitimately
    repeat a ``file_path`` (many chunks per document), so they're excluded.
    """
    document_set = {str(t).lower() for t in document_types}
    by_key: dict[str, list[str]] = {}
    for n in nodes:
        t = str(n.get("type") or "").lower()
        if t not in document_set:
            continue
        key = _basename(n.get("file_path")) or _norm_label(n.get("label"))
        if not key:
            continue
        nid = str(n.get("id") or "")
        if nid and nid not in by_key.setdefault(key, []):
            by_key[key].append(nid)
    return {k: v for k, v in by_key.items() if len(v) >= 2}


def _intra_doc_alert(name: str, basename: str, copies: int) -> AlertCreate:
    """Enriched alert: the same source file ingested twice into ONE collection."""
    return AlertCreate(
        type=AlertType.duplicate,
        title=f"'{basename}' ingested {copies}× in '{name}'",
        severity=Severity.medium,
        source_agent="EM duplicate detector",
        detector_rule="graph.document_intra_collection",
        sub_type="Duplicate document",
        fingerprint=f"duplicate:intradoc:{name}:{basename}",
        correlation_id=_collection_correlation(name),
        collection=name,
        document=basename,
        ai_summary=(
            f"Source document '{basename}' appears as {copies} separate document nodes in "
            f"'{name}', so it was ingested more than once. Remove the redundant copy and "
            f"re-cognify to de-duplicate."
        ),
        key_signals=[KeySignal(label="Copies", value=str(copies), trend="up")],
        rca_summary=(
            f"'{basename}' resolves to {copies} document nodes in '{name}', meaning the same "
            f"file was ingested {copies} times. This usually happens when an upload/cognify "
            f"runs more than once for a file with no ingest-time de-duplication guard."
        ),
        rca_confidence=90.0,
        rca_signals_count=1,
        contributing_factors=[
            ContributingFactor(label="Same file path ingested multiple times",
                               category="Data", weight=70.0),
            ContributingFactor(label="No ingest-time de-duplication guard",
                               category="Infra", weight=30.0),
        ],
        evidence=[
            Evidence(kind="GRAPH", label="duplicate document nodes",
                     detail=f"{copies} nodes share basename '{basename}' in '{name}'"),
        ],
        runbook_title="De-duplicate ingested document",
        runbook_steps=[
            RunbookStep(id=1, text=f"Identify the {copies} document nodes for '{basename}' in '{name}'."),
            RunbookStep(id=2, text="Delete the redundant copies, keeping one canonical node."),
            RunbookStep(id=3, text=f"Re-run cognify on '{name}' to rebuild a clean graph."),
            RunbookStep(id=4, text="Verify a single document node remains, then resolve."),
        ],
        suggested_actions=[
            SuggestedAction(
                id="dedupe-doc", title="Remove redundant document copies",
                description=f"Keep one '{basename}' node and drop the other {copies - 1}.",
                confidence=92.0, impact="-{} duplicate node(s)".format(copies - 1),
                eta="~2m", risk="low", reversible=True, approvals="none",
            ),
        ],
        ownership=Ownership(escalation_policy=_ESCALATION, runbook="De-duplicate ingested document"),
        tags=["duplicate", "documents"],
    )


def _entity_dup_alert(name: str, groups: dict[str, list[str]]) -> AlertCreate:
    """Enriched alert: entity-label collisions (entity-resolution gap)."""
    redundant = sum(len(ids) - 1 for ids in groups.values())
    examples = ", ".join(sorted(groups)[:5])
    sev = Severity.high if redundant >= 20 else Severity.medium
    return AlertCreate(
        type=AlertType.duplicate,
        title=f"{len(groups)} duplicate entit{'y' if len(groups) == 1 else 'ies'} in '{name}'",
        severity=sev,
        source_agent="EM duplicate detector",
        detector_rule="graph.entity_label_collision",
        sub_type="Redundant entities",
        fingerprint=f"duplicate:entities:{name}",
        correlation_id=_collection_correlation(name),
        collection=name,
        ai_summary=(
            f"{len(groups)} entity label(s) in '{name}' resolve to more than one graph node "
            f"({redundant} redundant node(s)). This usually signals an entity-resolution gap "
            f"or repeated ingestion. Examples: {examples}."
        ),
        key_signals=[
            KeySignal(label="Duplicate groups", value=str(len(groups))),
            KeySignal(label="Redundant nodes", value=str(redundant), trend="up"),
        ],
        rca_summary=(
            f"{len(groups)} normalised entity label(s) in '{name}' map to multiple graph nodes "
            f"({redundant} redundant). The graph's entity-resolution step did not merge surface "
            f"variants (casing/punctuation/whitespace), often amplified by repeated ingestion of "
            f"overlapping content."
        ),
        rca_confidence=80.0,
        rca_signals_count=len(groups),
        contributing_factors=[
            ContributingFactor(label="Entity-resolution gap (label collisions)",
                               category="Model", weight=60.0),
            ContributingFactor(label="Repeated ingestion of overlapping content",
                               category="Data", weight=40.0),
        ],
        evidence=[
            Evidence(kind="GRAPH", label="colliding entity labels",
                     detail=f"{len(groups)} group(s), {redundant} redundant node(s). e.g. {examples}"),
        ],
        runbook_title="Resolve duplicate entities",
        runbook_steps=[
            RunbookStep(id=1, text=f"Review the colliding entity labels in '{name}' (e.g. {examples})."),
            RunbookStep(id=2, text="Merge the redundant nodes into one canonical entity."),
            RunbookStep(id=3, text="Tune entity-resolution thresholds if collisions recur."),
            RunbookStep(id=4, text="Re-run cognify and confirm the groups collapse."),
        ],
        suggested_actions=[
            SuggestedAction(
                id="merge-entities", title="Merge redundant entity nodes",
                description=f"Collapse {redundant} redundant node(s) across {len(groups)} label group(s).",
                confidence=85.0, impact=f"-{redundant} node(s)", eta="~3m",
                risk="medium", reversible=False, approvals="none",
            ),
        ],
        ownership=Ownership(escalation_policy=_ESCALATION, runbook="Resolve duplicate entities"),
        tags=["duplicate", "entities"],
    )


def _cross_doc_alert(basename: str, cols: list[str]) -> AlertCreate:
    """Enriched alert: the same source file ingested across multiple collections."""
    return AlertCreate(
        type=AlertType.duplicate,
        title=f"'{basename}' ingested into {len(cols)} collections",
        severity=Severity.medium,
        source_agent="EM duplicate detector",
        detector_rule="graph.document_cross_collection",
        sub_type="Duplicate document",
        fingerprint=f"duplicate:document:{basename}",
        collection=cols[0],
        document=basename,
        ai_summary=(
            f"Source document '{basename}' is present in {len(cols)} collections "
            f"({', '.join(cols)}). Consolidate or de-duplicate to avoid divergent copies and "
            f"redundant storage."
        ),
        key_signals=[KeySignal(label="Collections", value=str(len(cols)))],
        rca_summary=(
            f"'{basename}' was ingested into {len(cols)} collections ({', '.join(cols)}). "
            f"Without a single source-of-truth collection, copies can diverge as one is refreshed "
            f"and the others go stale, and storage/compute is spent indexing the same content twice."
        ),
        rca_confidence=85.0,
        rca_signals_count=len(cols),
        contributing_factors=[
            ContributingFactor(label="Same source ingested into multiple collections",
                               category="Data", weight=100.0),
        ],
        evidence=[
            Evidence(kind="GRAPH", label="cross-collection document",
                     detail=f"'{basename}' found in: {', '.join(cols)}"),
        ],
        runbook_title="Consolidate cross-collection duplicates",
        runbook_steps=[
            RunbookStep(id=1, text=f"Decide the canonical collection for '{basename}'."),
            RunbookStep(id=2, text="Remove the document from the non-canonical collections."),
            RunbookStep(id=3, text="Re-run cognify on the affected collections."),
            RunbookStep(id=4, text="Verify the document lives in exactly one collection."),
        ],
        suggested_actions=[
            SuggestedAction(
                id="consolidate-doc", title="Consolidate to one collection",
                description=f"Keep '{basename}' in '{cols[0]}' and remove it from the other {len(cols) - 1}.",
                confidence=80.0, impact=f"-{len(cols) - 1} redundant copy(ies)", eta="~3m",
                risk="medium", reversible=True, approvals="none",
            ),
        ],
        ownership=Ownership(escalation_policy=_ESCALATION, runbook="Consolidate cross-collection duplicates"),
        tags=["duplicate", "documents"],
    )


class DuplicateDetector(Detector):
    """Flag structural duplication visible in the knowledge graph.

    1. **Redundant entities** — within a collection, entity nodes sharing a
       normalised label (an entity-resolution gap that bloats the graph).
    2. **Duplicate documents (intra-collection)** — the same source file
       ingested more than once into ONE collection.
    3. **Duplicate documents (cross-collection)** — the same source file
       ingested into two or more collections (redundant ingestion).
    4. **Near-duplicate content (semantic)** — chunks whose embeddings are
       highly similar (cosine >= threshold), within or across files. Requires
       the upstream chunk-export wrapper; gated by ``EM_ALERTS_SEMDUP_ENABLED``.

    Runs over the upstream graph JSON (fetched concurrently, best-effort);
    the semantic step makes one extra chunk-export round-trip per collection.
    """

    type = AlertType.duplicate

    async def run(self, *, collections: list[dict[str, Any]]) -> list[AlertCreate]:
        built = [c for c in collections if c.get("cognify_status") == "succeeded"]
        if not built:
            return []

        sem = asyncio.Semaphore(max(1, settings.metrics_max_concurrency))

        async def _fetch(rec: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
            name = rec.get("name") or "(unknown)"
            async with sem:
                return name, await _fetch_nodes(name)

        fetched = await asyncio.gather(*[_fetch(c) for c in built])

        chunk_types = settings.metrics_chunk_types
        document_types = settings.metrics_document_types
        drafts: list[AlertCreate] = []
        doc_index: dict[str, set[str]] = {}
        for name, nodes in fetched:
            doc_index[name] = document_basenames(
                nodes, chunk_types=chunk_types, document_types=document_types
            )
            # Same document ingested twice INTO THIS collection.
            for basename, ids in intra_collection_duplicate_docs(
                nodes, document_types=document_types
            ).items():
                drafts.append(_intra_doc_alert(name, basename, len(ids)))
            groups = duplicate_entity_groups(
                nodes, chunk_types=chunk_types, document_types=document_types
            )
            if groups:
                drafts.append(_entity_dup_alert(name, groups))

        # Cross-collection document duplication (needs >= 2 collections).
        for basename, cols in cross_collection_duplicate_docs(doc_index).items():
            drafts.append(_cross_doc_alert(basename, cols))

        # NOTE: semantic near-duplicate CONTENT (cosine over chunk embeddings)
        # is NOT run here. It re-embeds the whole collection upstream, which
        # must not fan out across every dataset in a broad scan — so it's
        # invoked only for a *scoped* (single-collection) scan by
        # ``run_detectors`` via ``_semantic_drafts``.
        return drafts

    async def _semantic_drafts(
        self, built: list[dict[str, Any]]
    ) -> list[AlertCreate]:
        """Per-collection semantic near-duplicate alerts (cosine over chunks).

        Asks the upstream ``/chunks/duplicates`` wrapper to embed + cluster each
        collection's chunks server-side (only clusters cross the wire), then
        delegates rendering to ``alerts.semdup``. Degrades to nothing if the
        wrapper is unavailable (older upstream → BackendError), so it never
        breaks the duplicate scan.
        """
        from ..upstream import get_upstream
        backend = get_upstream()
        sem = asyncio.Semaphore(max(1, settings.metrics_max_concurrency))
        threshold = settings.alerts_semdup_threshold
        min_chars = settings.alerts_semdup_min_chars
        max_chunks = settings.alerts_semdup_max_chunks

        async def _one(rec: dict[str, Any]) -> AlertCreate | None:
            name = rec.get("name") or "(unknown)"
            async with sem:
                try:
                    payload = await backend.get_chunk_duplicates(
                        name, threshold=threshold, min_chars=min_chars, limit=max_chunks
                    )
                except Exception as exc:  # noqa: BLE001 — wrapper optional/best-effort
                    logger.debug("get_chunk_duplicates(%s) failed: %s", name, exc)
                    return None
            clusters = semdup_mod.clusters_from_payload(payload)
            if not clusters:
                return None
            return semdup_mod.build_alert(
                name, clusters, model=(payload or {}).get("model", ""), threshold=threshold
            )

        results = await asyncio.gather(*[_one(c) for c in built])
        return [r for r in results if r is not None]


class HallucinationDetector(_StubDetector):
    type = AlertType.hallucination
    _reason = "needs a retrieval-eval harness + LLM judge"


class PIIDetector(Detector):
    """Config-driven PII/PHI scanner over the collection's graph text.

    Thin cognify-phase adapter: it fetches each collection's graph node text and
    delegates the rollup + alert shaping to ``alerts.pii`` (the single source of
    truth shared with the upload guard). Uses the pluggable scanner in
    ``server/alerts/pii.py`` (regex today, Presidio later via
    ``EM_ALERTS_PII_SCANNER``). Scans each node's ``label`` + ``description`` —
    the text every backend exposes via ``get_graph_json``. Emits one alert per
    collection. No-op when ``EM_ALERTS_PII_ENABLED=false``.
    """

    type = AlertType.pii_flag

    async def run(self, *, collections: list[dict[str, Any]]) -> list[AlertCreate]:
        if not settings.alerts_pii_enabled:
            logger.debug("pii detector disabled (EM_ALERTS_PII_ENABLED=false)")
            return []
        built = [c for c in collections if c.get("cognify_status") == "succeeded"]
        if not built:
            return []

        scanner = pii_mod.get_scanner()
        sem = asyncio.Semaphore(max(1, settings.metrics_max_concurrency))

        async def _fetch(rec: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
            name = rec.get("name") or "(unknown)"
            async with sem:
                return name, await _fetch_nodes(name)

        fetched = await asyncio.gather(*[_fetch(c) for c in built])

        drafts: list[AlertCreate] = []
        for name, nodes in fetched:
            texts = (
                str(t)
                for n in nodes
                for t in (n.get("label"), n.get("description"))
                if t
            )
            agg = pii_mod.aggregate(texts, scanner)
            if agg:
                drafts.append(
                    pii_mod.build_alert(name, agg, scanner_name=scanner.name, scope="cognify")
                )
        return drafts


class PolicyDetector(Detector):
    """Config-driven governance detector over collection metadata + metrics.

    Thin cognify-phase adapter: it builds a :class:`policy.PolicyContext` from
    collection metrics + graph documents, runs the pluggable engine, then
    delegates alert shaping to ``alerts.policy`` (the single source of truth
    shared with the upload guard). Uses the pluggable engine in
    ``server/alerts/policy.py`` (built-in rule engine today, external governance
    engine later via ``EM_ALERTS_POLICY_ENGINE``). Emits one alert per
    (collection, rule) that fires. No-op when ``EM_ALERTS_POLICY_ENABLED=false``.
    """

    type = AlertType.policy

    async def run(self, *, collections: list[dict[str, Any]]) -> list[AlertCreate]:
        if not settings.alerts_policy_enabled:
            logger.debug("policy detector disabled (EM_ALERTS_POLICY_ENABLED=false)")
            return []
        built = [c for c in collections if c.get("cognify_status") == "succeeded"]
        if not built:
            return []

        engine = policy_mod.get_engine()
        chunk_types = settings.metrics_chunk_types
        document_types = settings.metrics_document_types
        sem = asyncio.Semaphore(max(1, settings.metrics_max_concurrency))

        async def _fetch(rec: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
            name = rec.get("name") or "(unknown)"
            async with sem:
                return rec, await _fetch_nodes(name)

        fetched = await asyncio.gather(*[_fetch(c) for c in built])

        drafts: list[AlertCreate] = []
        for rec, nodes in fetched:
            name = rec.get("name") or "(unknown)"
            stats = M.derive_stats(
                {"subgraph": {"nodes": nodes, "edges": []}},
                chunk_types=chunk_types, document_types=document_types,
            )
            ctx = policy_mod.PolicyContext(
                collection=name,
                cognify_status=rec.get("cognify_status"),
                documents=sorted(document_basenames(
                    nodes, chunk_types=chunk_types, document_types=document_types
                )),
                trust=M.trust_score(rec.get("cognify_status"), stats),
            )
            grouped: dict[str, list[policy_mod.PolicyViolation]] = {}
            labels: dict[str, str] = {}
            for v in engine.evaluate(ctx):
                grouped.setdefault(v.rule, []).append(v)
                labels[v.rule] = v.label
            for rule_name, violations in grouped.items():
                drafts.append(
                    policy_mod.build_alert(
                        name, rule_name, labels[rule_name], violations,
                        engine_name=engine.name, scope="cognify",
                    )
                )
        return drafts


# Registry — order is the scan order.
REGISTRY: dict[AlertType, Detector] = {
    d.type: d for d in (
        StaleContentDetector(),
        DuplicateDetector(),
        HallucinationDetector(),
        PIIDetector(),
        PolicyDetector(),
    )
}


async def run_detectors(
    *,
    collection: str | None = None,
    types: list[AlertType] | None = None,
) -> list[AlertCreate]:
    """Run the selected detectors and return all emitted alert drafts.

    ``collection`` limits scanning to one collection; ``types`` limits which
    detectors run (default: all registered).
    """
    records = await base_store.list_all()
    if collection:
        records = [r for r in records if r.get("name") == collection]
    selected = types or list(REGISTRY.keys())
    drafts: list[AlertCreate] = []
    for t in selected:
        det = REGISTRY.get(t)
        if det is None:
            continue
        try:
            drafts.extend(await det.run(collections=records))
        except Exception as exc:  # noqa: BLE001 — one detector must not break the scan
            logger.warning("detector %s failed: %s", t, exc)

    # Semantic near-duplicate is only run for a SCOPED (single-collection) scan
    # — e.g. the post-cognify scan ``run_scan(collection=n)``. It re-embeds the
    # whole collection upstream, so we deliberately skip it for the broad
    # all-datasets sweep to avoid fanning embedding cost across every dataset.
    if (
        collection
        and settings.alerts_semdup_enabled
        and AlertType.duplicate in selected
    ):
        dup = REGISTRY.get(AlertType.duplicate)
        built = [r for r in records if r.get("cognify_status") == "succeeded"]
        if isinstance(dup, DuplicateDetector) and built:
            try:
                drafts.extend(await dup._semantic_drafts(built))
            except Exception as exc:  # noqa: BLE001 — best-effort, must not break the scan
                logger.warning("semantic dedup failed for %s: %s", collection, exc)
    return drafts
