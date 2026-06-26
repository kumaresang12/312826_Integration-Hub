"""Profile-aware AUTO retrieval router.

`FEELING_LUCKY` lets cognee's LLM pick a search type from the *query text alone* —
it is blind to what's actually stored. In a mixed collection (vector-only tabular
docs + vector+graph prose docs) that's unsafe: a salary lookup whose data lives
only in a vector-only CSV can be routed to `GRAPH_COMPLETION`, which then finds no
matching triplets and answers from empty context.

AUTO fixes this with **classification only** — it never builds a custom retriever.
It inspects the collection's store-type composition (from `em_files.store_type`)
plus the query intent, then selects ONE cognee built-in search type:

* pure-vector collection  → `RAG_COMPLETION` (the graph is empty)
* pure-graph collection   → `GRAPH_COMPLETION`
* mixed collection        → STRUCTURED query (tabular/records/numbers) →
                            `RAG_COMPLETION`; UNSTRUCTURED query (entity
                            relationships) → `FEELING_LUCKY`

The query is classified with the SAME structured-vs-unstructured framing as the
upload document classifier — so a salary/records/comparison question (e.g. "who
earns more than employee 1010") is treated as structured and routed to vectors,
NOT to the graph just because it "sounds" relational. The mixed case is biased
toward `RAG_COMPLETION` because vector search covers *every* document (all chunks
are embedded, both store types); the graph path uses `FEELING_LUCKY` so cognee can
still fall back to vectors. When composition can't be determined AUTO defaults to
`RAG_COMPLETION` (universal coverage). See docs/document_routing_store_types.md.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

from . import store
from .config import settings
from .upstream import get_upstream

logger = logging.getLogger(__name__)

AUTO = "AUTO"

# We classify the QUERY the same way documents are classified: STRUCTURED
# (tabular/records/numbers -> answer lives in vector-only data -> RAG) vs
# UNSTRUCTURED (entity-relationship/multi-hop -> graph). This mirrors the upload
# classifier (server/ingest/document_classifier.py) so a salary/records question
# is never routed to the graph just because it "sounds" relational.

# Strong ENTITY-RELATIONSHIP cues -> unstructured (graph territory). Kept narrow:
# generic comparison words ("compare", "more than") are intentionally NOT here
# because they usually describe tabular data.
_GRAPH_CUE_PATTERNS = (
    r"\brelationship\b", r"\brelated to\b", r"\brelation between\b",
    r"\bconnection(s)?\b", r"\bconnected to\b", r"\blinked to\b",
    r"\bhow (is|are|was|were) .+ (related|connected|linked|associated)\b",
    r"\breports? to\b", r"\bwork(s|ed)? with\b", r"\bcollaborat",
    r"\breporting (line|structure|chain)\b", r"\borg(anization)? chart\b",
    r"\bnetwork of\b", r"\bdepend(s|ency|encies) (on|between)\b",
    r"\bpath (from|between)\b", r"\btrace .+ (path|chain|link|route)\b",
    r"\bwho (manages|leads|owns|reports)\b",
)
_GRAPH_CUE_RE = re.compile("|".join(_GRAPH_CUE_PATTERNS), re.IGNORECASE)

# Strong STRUCTURED/TABULAR cues -> records/numbers/aggregations (vector/RAG).
_TABULAR_CUE_PATTERNS = (
    r"\bhow many\b", r"\bhow much\b", r"\bcount\b", r"\btotal\b", r"\bsum\b",
    r"\baverage\b", r"\bmean\b", r"\bmedian\b", r"\bmin(imum)?\b", r"\bmax(imum)?\b",
    r"\bmore than\b", r"\bless than\b", r"\bgreater than\b", r"\bhigher than\b",
    r"\blower than\b", r"\bat least\b", r"\btop \d", r"\bhighest\b", r"\blowest\b",
    r"\bsalary\b", r"\bsalaries\b", r"\bsalaried\b", r"\bprice(s)?\b", r"\bcost(s)?\b",
    r"\bamount\b", r"\bquantity\b", r"\brevenue\b", r"\bid[: ]?\d", r"\b\d{3,}\b",
    r"\blist (all|the|every)\b", r"\bhow old\b", r"\bwhen (did|was)\b",
)
_TABULAR_CUE_RE = re.compile("|".join(_TABULAR_CUE_PATTERNS), re.IGNORECASE)


async def _collection_composition(collection_name: str) -> tuple[bool, bool, int]:
    """Return ``(has_graph, has_vector, n_files)`` for the collection.

    ``has_graph`` is True when any document is ``vector_graph`` (so the knowledge
    graph holds entities); ``has_vector`` is True when any document is ``vector``.
    """
    store_types = await store.get_file_store_types(collection_name)
    if not store_types:
        return (False, False, 0)
    has_graph = any(v == "vector_graph" for v in store_types.values())
    has_vector = any(v == "vector" for v in store_types.values())
    return (has_graph, has_vector, len(store_types))


def _store_lookup(store_types: dict[str, str]) -> dict[str, str]:
    """``{filename + extension-less stem -> store_type}`` for chunk→doc matching.

    cognee strips extensions from document names, so we index each filename by
    both its full form and its stem (mirrors the routed-cognify matcher).
    """
    lookup: dict[str, str] = {}
    for fn, st in store_types.items():
        k = (fn or "").lower()
        if not k:
            continue
        lookup[k] = st
        stem = os.path.splitext(k)[0]
        if stem and stem not in lookup:
            lookup[stem] = st
    return lookup


def _doc_keys_from_chunk(chunk: dict[str, Any]) -> set[str]:
    """Candidate document identifiers (lower-cased) for one CHUNKS search hit.

    cognee chunk payloads vary by build, so we look across the chunk and its
    metadata for any document-name-ish field (``is_part_of`` is the canonical one
    — the parent Document, whose ``name`` is the extension-less stem).
    """
    raw: set[str] = set()
    md = chunk.get("metadata") if isinstance(chunk, dict) else None
    for obj in (chunk, md):
        if not isinstance(obj, dict):
            continue
        for key in (
            "is_part_of", "document", "document_name", "document_id",
            "source_document", "file_name", "filename", "file_path",
            "source", "name",
        ):
            val = obj.get(key)
            if val is None:
                continue
            if isinstance(val, dict):
                for nk in ("name", "file_name", "filename", "raw_data_location", "id"):
                    if val.get(nk):
                        raw.add(str(val[nk]))
            elif isinstance(val, (str, int)):
                raw.add(str(val))
    out: set[str] = set()
    for k in raw:
        k = k.strip()
        if not k:
            continue
        base = os.path.basename(k)
        out.add(k.lower())
        out.add(base.lower())
        out.add(os.path.splitext(base)[0].lower())
    return out


async def _probe_store_types(
    collection_name: str, query: str, store_types: dict[str, str]
) -> tuple[str | None, dict[str, Any]]:
    """Identify which document(s) the query targets and return their store_type.

    Runs a cheap ``CHUNKS`` vector search, maps each hit back to its source
    document, and aggregates the store types. Returns
    ``("vector" | "vector_graph" | "both" | None, detail)`` — ``None`` means the
    chunks couldn't be mapped to documents (caller should fall back).
    """
    if not store_types:
        return None, {"probe": "no_store_types"}
    lookup = _store_lookup(store_types)
    try:
        chunks = await get_upstream().search(
            dataset_name=collection_name,
            query=query,
            query_type="CHUNKS",
            top_k=settings.auto_search_probe_top_k,
        )
    except Exception as exc:  # noqa: BLE001 — probe is best-effort
        logger.warning("auto-search probe failed for %s: %s", collection_name, exc)
        return None, {"probe": "error"}

    vec = graph = unmapped = 0
    for ch in (chunks or []):
        matched = None
        for k in _doc_keys_from_chunk(ch if isinstance(ch, dict) else {}):
            if k in lookup:
                matched = lookup[k]
                break
        if matched == "vector":
            vec += 1
        elif matched == "vector_graph":
            graph += 1
        else:
            unmapped += 1

    detail = {
        "probe_hits": len(chunks or []),
        "probe_vector": vec, "probe_graph": graph, "probe_unmapped": unmapped,
    }
    if vec == 0 and graph == 0:
        return None, {**detail, "probe": "unmapped"}
    if vec and not graph:
        return "vector", {**detail, "probe": "matched"}
    if graph and not vec:
        return "vector_graph", {**detail, "probe": "matched"}
    return "both", {**detail, "probe": "matched"}


def _heuristic_query_kind(query: str) -> str | None:
    """Cheap structured-vs-unstructured guess from cue words.

    Returns ``"structured"`` (tabular/records -> vector), ``"unstructured"``
    (entity-relationship -> graph), or ``None`` to defer to the LLM. When both
    kinds of cues appear it defers (the LLM arbitrates).
    """
    q = query or ""
    tab = bool(_TABULAR_CUE_RE.search(q))
    graph = bool(_GRAPH_CUE_RE.search(q))
    if tab and not graph:
        return "structured"
    if graph and not tab:
        return "unstructured"
    return None


async def _llm_query_kind(query: str) -> tuple[str, float] | None:
    """Classify a query as structured/unstructured via the shared LiteLLM (Sonnet).

    Uses the SAME framing as the document classifier: structured = the answer
    lives in tabular/record data (best from vectors); unstructured = it needs
    entity relationships (best from the graph). Returns ``(kind, confidence)``
    or ``None`` on any failure.
    """
    if not (
        settings.auto_search_llm_enabled
        and settings.store_routing_llm_enabled
        and settings.store_routing_llm_url
    ):
        return None
    import httpx

    from .ingest.document_classifier import _extract_json

    system = (
        "You route a question in a hybrid RAG system. Decide what the answer "
        "DEPENDS ON. Answer STRUCTURED if it needs tabular/record data — rows, "
        "IDs, names, salaries, prices, dates, counts, averages, or comparisons "
        "across records (e.g. 'who earns more than employee 1010', 'how many "
        "employees', 'list all products'); this is best served by vector search. "
        "Answer UNSTRUCTURED if it needs entity relationships or multi-hop "
        "reasoning — how people/teams/concepts connect, reporting lines, "
        "org structure (e.g. 'how is engineering related to the Berlin office', "
        "'who works with Maria'); this is best served by a knowledge graph. "
        "When unsure, prefer STRUCTURED. Reply with ONLY a JSON object, no prose: "
        '{"kind": "structured" | "unstructured", "confidence": 0..1}.'
    )
    headers = {"Content-Type": "application/json"}
    if settings.store_routing_llm_key:
        headers["Authorization"] = f"Bearer {settings.store_routing_llm_key}"
    body = {
        "model": settings.store_routing_llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": query},
        ],
        "temperature": 0,
    }
    url = settings.store_routing_llm_url
    if not url.endswith("/chat/completions"):
        url = f"{url}/chat/completions"
    try:
        async with httpx.AsyncClient(timeout=settings.store_routing_llm_timeout) as cli:
            resp = await cli.post(url, json=body, headers=headers)
        if resp.status_code >= 400:
            logger.warning("auto-search LLM HTTP %s: %s", resp.status_code, resp.text[:200])
            return None
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = _extract_json(content)
    except Exception as exc:  # noqa: BLE001 — never let routing break search
        logger.warning("auto-search LLM call failed: %s", exc)
        return None
    if not parsed:
        return None
    kind = str(parsed.get("kind", "")).lower()
    conf = float(parsed.get("confidence", 0.5) or 0.5)
    if kind in ("structured", "unstructured"):
        return kind, conf
    return None


async def resolve_auto_search_type(
    collection_name: str, query: str
) -> tuple[str, dict[str, Any]]:
    """Resolve AUTO to a concrete cognee built-in search type.

    Returns ``(search_type, detail)`` where ``detail`` explains the decision
    (composition + query kind + reason) for surfacing in the API response/UI.
    """
    vec_type = settings.auto_search_vector_type            # vector doc -> RAG
    graph_type = settings.auto_search_graph_type           # pure-graph collection
    mixed_graph_type = settings.auto_search_mixed_graph_type  # graph/unstructured
    fallback = settings.auto_search_fallback_type

    # ── DATASET granularity: one decision was made for the whole dataset at
    # cognify and persisted in the collection profile. Resolve AUTO straight from
    # that single value — no file scan, no per-query chunk probe — so every query
    # reuses the dataset's search type. Falls through to the per-file logic below
    # only when no decision is persisted yet (collection not cognified).
    if settings.store_routing_granularity == "dataset":
        try:
            prof = await store.get_collection_profile(collection_name)
        except Exception as exc:  # noqa: BLE001
            prof = None
            logger.warning("auto-search profile lookup failed for %s: %s", collection_name, exc)
        cfg = prof.get("classifier_config") if isinstance(prof, dict) else None
        ds = cfg.get("dataset_routing") if isinstance(cfg, dict) else None
        if isinstance(ds, dict) and ds.get("decision") in ("vector", "vector_graph"):
            decision = ds["decision"]
            chosen = vec_type if decision == "vector" else graph_type
            return chosen, {
                "reason": "dataset_decision",
                "granularity": "dataset",
                "decision": decision,
                "files": ds.get("files"),
                "prose_fraction": ds.get("prose_fraction"),
            }

    try:
        store_types = await store.get_file_store_types(collection_name)
    except Exception as exc:  # noqa: BLE001
        logger.warning("auto-search store lookup failed for %s: %s", collection_name, exc)
        return fallback, {"reason": "composition_error", "fell_back_to": fallback}

    # Ignore files still awaiting a dataset-mode decision (``pending`` sentinel)
    # so a not-yet-cognified collection isn't mis-read as homogeneous.
    store_types = {k: v for k, v in store_types.items() if v in ("vector", "vector_graph")}

    n_files = len(store_types)
    has_graph = any(v == "vector_graph" for v in store_types.values())
    has_vector = any(v == "vector" for v in store_types.values())

    # No per-file routing metadata recorded -> safest universal mode (vectors
    # cover everything) rather than risking a graph-only guess on unknown data.
    if n_files == 0:
        return vec_type, {"reason": "no_store_metadata", "defaulted_to": vec_type}

    base = {"has_graph": has_graph, "has_vector": has_vector, "files": n_files}

    # Homogeneous PURE-VECTOR collection: the graph is empty, so graph search
    # would return nothing. Always use vector retrieval (covers everything).
    if has_vector and not has_graph:
        return vec_type, {**base, "reason": "pure_vector"}

    # Homogeneous PURE-GRAPH collection: every doc has both graph + vector
    # chunks, so FEELING_LUCKY is safe (it can pick either).
    if has_graph and not has_vector:
        return graph_type, {**base, "reason": "pure_graph"}

    # ── MIXED collection ────────────────────────────────────────────────
    # Step 1: identify the document the query targets via a cheap CHUNKS probe,
    # then route on THAT document's store_type:
    #   vector doc       -> RAG (graph has nothing for it)
    #   vector_graph doc -> FEELING_LUCKY (cognee picks graph or vectors)
    #   spans both       -> FEELING_LUCKY (covers everything)
    # In dataset granularity a collection is homogeneous by construction, so a
    # mixed collection only happens transiently (mid-migration); skip the probe.
    if settings.auto_search_probe_enabled and settings.store_routing_granularity != "dataset":
        signal, probe_detail = await _probe_store_types(
            collection_name, query, store_types
        )
        if signal is not None:
            chosen = vec_type if signal == "vector" else mixed_graph_type
            return chosen, {
                **base, **probe_detail,
                "reason": "mixed_probe",
                "target_store": signal,
            }
    else:
        probe_detail = {"probe": "disabled"}

    # Step 2 (fallback): probe couldn't map chunks -> document. Classify the
    # query as structured (-> RAG, covers vector-only docs) vs unstructured
    # (-> FEELING_LUCKY). Bias to structured/RAG when uncertain.
    kind = _heuristic_query_kind(query)
    kind_source = "heuristic"
    confidence = 0.9 if kind else 0.0
    if kind is None:
        llm = await _llm_query_kind(query)
        if llm is not None:
            kind, confidence = llm
            kind_source = "llm"
        else:
            kind, kind_source, confidence = "structured", "default", 0.5

    chosen = mixed_graph_type if kind == "unstructured" else vec_type
    return chosen, {
        **base,
        **(probe_detail if isinstance(probe_detail, dict) else {}),
        "reason": "mixed_fallback",
        "kind": kind,
        "kind_source": kind_source,
        "kind_confidence": round(confidence, 3),
    }
