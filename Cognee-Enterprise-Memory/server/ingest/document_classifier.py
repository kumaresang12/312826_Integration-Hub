"""Document structure-aware store router.

Decides, for each uploaded document, whether it should be stored as:

* ``vector``        — embed chunks only (tabular / record / CSV / structured data
                      whose facts decompose poorly into a knowledge graph), or
* ``vector_graph``  — embed AND build the entity/relationship graph (entity-rich
                      prose / narrative documents).

The decision is a hybrid cascade (cheap -> expensive), short-circuiting as soon
as a stage is confident. There are two distinct questions, asked in order:

  SHAPE  — is this tabular (structured) or prose (unstructured)?
  VALUE  — for prose, does it have enough entities/relationships to justify a
           knowledge graph?

  0. filetype   — unambiguously tabular extensions (csv/xlsx/parquet/json/...)
                  -> ``vector``.  [SHAPE]
  1. shape      — Docling layout analysis for PDF/DOCX (table-vs-narrative ratio),
                  else a cheap regex "table ratio". High table-ness -> ``vector``;
                  prose/ambiguous -> fall through.  [SHAPE]
  2a. ontology  — if the collection has an ontology template, score how many of its
                  terms appear, WEIGHTING relationship predicates (object
                  properties) far above class nouns. Conforms -> ``vector_graph``
                  (ontology-guided).  [VALUE]
  2b. ner       — entity/relationship DENSITY via spaCy (subject-verb-object
                  relations + NER) or GLiNER. High density -> ``vector_graph``;
                  low -> ``vector``; middle band -> stage 3.  [VALUE]
  3. llm        — zero-shot structured/unstructured label via an OpenAI-compatible
                  chat endpoint (the LiteLLM proxy). Disabled/unconfigured ->
                  fall back to shape (prose -> vector_graph) / collection default.

All "graph-value" stages score on ONE axis: 1.0 = relationship-rich prose
(``vector_graph``), 0.0 = pure table (``vector``). This module is
dependency-tolerant: Docling / spaCy / GLiNER / rdflib are used when installed
and every stage degrades gracefully to the next, so the service runs even if the
heavy NLP extras are trimmed.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from dataclasses import dataclass, field
from typing import Any

from ..config import settings
from ..store import DEFAULT_STORE_TYPE, normalize_store_type

logger = logging.getLogger(__name__)

# Extensions whose content is plain text we can decode directly (no library).
_TEXT_LIKE = {
    "txt", "text", "md", "markdown", "rst", "log", "csv", "tsv",
    "json", "jsonl", "ndjson", "yaml", "yml", "xml", "html", "htm", "ini",
}


@dataclass
class Classification:
    """Outcome of the routing cascade for one document."""

    store_type: str
    source: str            # filetype | shape | ontology | ner | llm | default
    confidence: float
    detail: dict[str, Any] = field(default_factory=dict)

    def as_record(self) -> dict[str, Any]:
        return {
            "store_type": self.store_type,
            "classify_source": self.source,
            "classify_confidence": round(float(self.confidence), 4),
            "classify_detail": self.detail or {},
        }


def _ext(filename: str) -> str:
    return os.path.splitext(filename or "")[1].lower().lstrip(".")


# ── Text extraction (best-effort, optional deps) ──────────────────────
def _decode(content: bytes) -> str:
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return content.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return content.decode("utf-8", errors="ignore")


def _extract_text(filename: str, content: bytes, ext: str) -> str | None:
    """Return decoded/extracted text, or None when extraction isn't possible."""
    if ext in _TEXT_LIKE or not ext:
        return _decode(content)

    if ext == "pdf":
        try:
            import io
            import pdfplumber  # type: ignore

            with pdfplumber.open(io.BytesIO(content)) as pdf:
                return "\n\n".join(p.extract_text() or "" for p in pdf.pages)
        except Exception:  # noqa: BLE001 — optional dependency / parse failure
            return None

    if ext in ("docx",):
        try:
            import io
            import docx  # type: ignore

            d = docx.Document(io.BytesIO(content))
            return "\n".join(p.text for p in d.paragraphs)
        except Exception:  # noqa: BLE001
            return None

    # Last resort: try the heavyweight partitioners if installed.
    for mod_name in ("unstructured", "docling"):
        try:
            __import__(mod_name)
        except Exception:  # noqa: BLE001
            continue
        # Present but we don't hard-wire their APIs here; the text path above
        # covers the common cases. Treat as not-extractable to keep this light.
        return None
    return None


# ── Stage 2 heuristic: "table ratio" ──────────────────────────────────
_MD_TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
_MD_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}.*$")
# Labeled-record exports (e.g. cognee's CSV->text rendering): "Row 12:" /
# "Record 3:" style separator lines, and "key: value, key: value, ..." rows.
_RECORD_LABEL = re.compile(r"^\s*(?:row|record|entry|item)\s*\d+\s*:?\s*$", re.IGNORECASE)
_KV_COLON = re.compile(r":\s")


def table_ratio(text: str, ext: str) -> float:
    """Estimate how "tabular" a document is, in [0, 1].

    Combines several cheap signals: HTML <table> density, markdown table rows,
    delimiter-consistent CSV-ish lines, and JSON arrays-of-objects.
    """
    if not text or not text.strip():
        return 0.0
    sample = text[: settings.store_routing_sample_chars]
    lowered = sample.lower()

    # HTML tables.
    if ext in ("html", "htm") or "<table" in lowered:
        tables = lowered.count("<table")
        paras = lowered.count("<p") + lowered.count("<li") + 1
        if tables:
            return min(1.0, tables / (tables + paras) + 0.5)

    # JSON array-of-objects -> records.
    stripped = sample.lstrip()
    if ext in ("json", "jsonl", "ndjson") or stripped[:1] in ("[", "{"):
        try:
            obj = json.loads(sample)
            if isinstance(obj, list) and obj and isinstance(obj[0], dict):
                return 0.9
        except ValueError:
            if ext in ("jsonl", "ndjson"):
                return 0.9

    lines = [ln for ln in sample.splitlines() if ln.strip()]
    if not lines:
        return 0.0

    # Markdown tables.
    md_rows = sum(1 for ln in lines if _MD_TABLE_ROW.match(ln))
    if md_rows >= 2 and any(_MD_TABLE_SEP.match(ln) for ln in lines):
        return min(1.0, md_rows / len(lines) + 0.3)

    # Delimiter-consistent rows (CSV/TSV-like): lines with the same, high count
    # of a column delimiter are strong evidence of a table.
    best = 0.0
    for delim in (",", "\t", "|", ";"):
        counts = [ln.count(delim) for ln in lines]
        delim_lines = [c for c in counts if c >= 2]
        if len(delim_lines) >= max(3, 0.5 * len(lines)):
            best = max(best, len(delim_lines) / len(lines))

    # Labeled-record text (structured exports rendered as prose, e.g. cognee's
    # CSV->text "Row N: key: value, ..."). Drop "Row/Record N:" label lines from
    # the denominator and count lines carrying >=2 "key: value" pairs as rows, so
    # a converted CSV still reads as tabular (-> vector) instead of prose. The
    # 0.6 majority keeps ordinary prose with a stray colon (e.g. "Note: ...")
    # from being mistaken for a table.
    content_lines = [ln for ln in lines if not _RECORD_LABEL.match(ln)]
    if content_lines:
        record_rows = sum(1 for ln in content_lines if len(_KV_COLON.findall(ln)) >= 2)
        if record_rows >= max(3, 0.6 * len(content_lines)):
            best = max(best, record_rows / len(content_lines))
    return best


# ── Shape stage: Docling layout analysis (optional) ───────────────────
def _docling_table_ratio(filename: str, content: bytes, ext: str) -> float | None:
    """Table-vs-narrative ratio from Docling's element labels, or None.

    Docling does *element-level* classification (Table / NarrativeText / Title /
    ListItem / ...). We aggregate it into one shape score: a CSV/clean-table PDF
    is dominated by Table elements (-> ~1.0); a report is dominated by narrative
    (-> low). Heavy dependency, so it's wrapped and best-effort.
    """
    import tempfile

    path = None
    try:
        from docling.document_converter import DocumentConverter  # type: ignore

        fd, path = tempfile.mkstemp(suffix=f".{ext}" if ext else "", prefix="em_shape_")
        with os.fdopen(fd, "wb") as fh:
            fh.write(content)
        doc = DocumentConverter().convert(path).document
        n_tables = len(getattr(doc, "tables", []) or [])
        narrative = 0
        for item in getattr(doc, "texts", []) or []:
            label = str(getattr(item, "label", "")).lower()
            if any(k in label for k in ("text", "paragraph", "list", "title", "header", "caption")):
                narrative += 1
        # Weight a table element heavier than one narrative element (a table packs
        # many rows of structured data) so a few tables in mostly-prose stay prose.
        table_weight = n_tables * 3
        denom = table_weight + narrative
        if denom == 0:
            return None
        return min(1.0, table_weight / denom)
    except Exception as exc:  # noqa: BLE001 — optional dep / conversion failure
        logger.debug("docling shape analysis unavailable for %s: %s", filename, exc)
        return None
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass


def _shape_ratio(
    filename: str, content: bytes, ext: str, text: str | None
) -> tuple[float | None, str]:
    """Unified "table-ness" score in [0,1] (1 = tabular), and its source.

    Prefers Docling for complex binary docs (PDF/DOCX/PPTX) where regex can't see
    tables; otherwise uses the regex table_ratio over extracted text.
    """
    if (
        settings.store_routing_docling_enabled
        and ext in set(settings.store_routing_docling_extensions)
    ):
        r = _docling_table_ratio(filename, content, ext)
        if r is not None:
            return r, "docling"
    if text:
        return table_ratio(text, ext), "regex"
    return None, "none"


# ── Ontology stage: relationship-weighted term coverage ───────────────
_XML_TERM = re.compile(
    r'(?:rdf:about|rdf:ID|rdf:resource)\s*=\s*"([^"]+)"', re.IGNORECASE
)
_LABEL = re.compile(r"<rdfs:label[^>]*>([^<]+)</rdfs:label>", re.IGNORECASE)
_LOCAL_NAME = re.compile(r"[#/]([A-Za-z][A-Za-z0-9_]+)$")


def _tokenize_terms(terms: set[str]) -> set[str]:
    """Split CamelCase / snake_case ontology names into lowercase tokens >=3 chars."""
    out: set[str] = set()
    for t in terms:
        for piece in re.split(r"[\s_]+", t.strip()):
            for word in re.findall(r"[A-Z]?[a-z]{2,}|[A-Z]{2,}", piece) or [piece]:
                if len(word) >= 3:
                    out.add(word.lower())
    return out


def _ontology_terms_by_kind(
    data: bytes, fmt: str | None
) -> tuple[set[str], set[str]]:
    """Return ``(class_terms, predicate_terms)`` as tokenized word sets.

    ``predicate_terms`` are ``owl:ObjectProperty`` names (the relationships) —
    the strong "graph-worthy" signal; ``class_terms`` are the entity nouns. When
    rdflib is unavailable we regex-scrape and treat everything as classes (no
    predicate distinction possible).
    """
    class_uris: set[str] = set()
    pred_uris: set[str] = set()
    label_map: dict[str, set[str]] = {}
    try:
        import rdflib  # type: ignore
        from rdflib import OWL, RDF, RDFS  # type: ignore

        g = rdflib.Graph()
        g.parse(data=data.decode("utf-8", errors="ignore"), format=fmt or None)
        for s in g.subjects(RDF.type, OWL.Class):
            class_uris.add(str(s))
        for s in g.subjects(RDF.type, RDFS.Class):
            class_uris.add(str(s))
        for s in g.subjects(RDF.type, OWL.ObjectProperty):
            pred_uris.add(str(s))
        for s, _, o in g.triples((None, RDFS.label, None)):
            label_map.setdefault(str(s), set()).add(str(o))
        # If the ontology declared nothing typed (sparse file), fall back to all
        # subjects as classes so coverage still works.
        if not class_uris and not pred_uris:
            class_uris = {str(s) for s in set(g.subjects())}
    except Exception:  # noqa: BLE001 — no rdflib / parse error -> regex scrape
        text = data.decode("utf-8", errors="ignore")
        for uri in _XML_TERM.findall(text):
            class_uris.add(uri)
        for lbl in _LABEL.findall(text):
            class_uris.add(lbl)

    def _strs(uris: set[str]) -> set[str]:
        out: set[str] = set()
        for u in uris:
            local = _LOCAL_NAME.search(u)
            out.add(local.group(1) if local else u)
            out.update(label_map.get(u, ()))
        return out

    return _tokenize_terms(_strs(class_uris)), _tokenize_terms(_strs(pred_uris))


def _coverage(terms: set[str], hay: str) -> float:
    return (sum(1 for t in terms if t in hay) / len(terms)) if terms else 0.0


def ontology_graph_value(text: str, data: bytes, fmt: str | None) -> dict[str, Any]:
    """Relationship-weighted ontology conformance score in [0,1].

    A table matches the class NOUNS but not the relationship PREDICATES; prose
    that describes the domain matches both. Weighting predicates separates them:
    ``score = w*predicate_coverage + (1-w)*class_coverage``.
    """
    classes, predicates = _ontology_terms_by_kind(data, fmt)
    hay = text[: settings.store_routing_sample_chars].lower()
    class_cov = _coverage(classes, hay)
    pred_cov = _coverage(predicates, hay)
    if predicates:
        w = settings.store_routing_ontology_predicate_weight
        score = w * pred_cov + (1.0 - w) * class_cov
    else:
        score = class_cov
    return {
        "score": round(score, 4),
        "class_coverage": round(class_cov, 4),
        "predicate_coverage": round(pred_cov, 4),
        "n_classes": len(classes),
        "n_predicates": len(predicates),
    }


# ── Graph-value stage: entity/relationship density (NER) ──────────────
_SPACY_NLP: Any = None
_GLINER_MODEL: Any = None


def _get_spacy() -> Any:
    global _SPACY_NLP
    if _SPACY_NLP is None:
        import spacy  # type: ignore

        _SPACY_NLP = spacy.load(
            settings.store_routing_spacy_model, disable=["lemmatizer"]
        )
    return _SPACY_NLP


def _get_gliner() -> Any:
    global _GLINER_MODEL
    if _GLINER_MODEL is None:
        from gliner import GLiNER  # type: ignore

        _GLINER_MODEL = GLiNER.from_pretrained(settings.store_routing_gliner_model)
    return _GLINER_MODEL


def _spacy_density(text: str) -> dict[str, Any]:
    """Graph-value from spaCy: subject-verb-object relations + named entities."""
    nlp = _get_spacy()
    doc = nlp(text)
    sents = list(doc.sents) or [doc]
    n_sent = max(1, len(sents))
    entities = {e.text.strip().lower() for e in doc.ents if len(e.text.strip()) > 1}
    n_ent = len(entities)
    relations = 0
    for tok in doc:
        if tok.dep_ in ("nsubj", "nsubjpass") and tok.head.pos_ in ("VERB", "AUX"):
            verb = tok.head
            if any(
                c.dep_ in ("dobj", "obj", "attr", "pobj", "dative", "oprd", "prep")
                for c in verb.children
            ):
                relations += 1
    rel_ratio = min(1.0, relations / n_sent)
    ent_ratio = min(1.0, n_ent / n_sent)
    w = settings.store_routing_relation_weight
    graph_value = w * rel_ratio + (1.0 - w) * ent_ratio
    return {
        "provider": "spacy", "graph_value": round(graph_value, 4),
        "relations": relations, "entities": n_ent, "sentences": n_sent,
        "rel_ratio": round(rel_ratio, 4), "ent_ratio": round(ent_ratio, 4),
    }


def _gliner_density(text: str) -> dict[str, Any]:
    """Graph-value from GLiNER zero-shot NER (entities + type diversity).

    GLiNER yields no relations, so we approximate graph-value from entity density
    and the diversity of entity types (a relationship-rich doc mentions many
    kinds of things). Weaker than spaCy; used as a fallback provider.
    """
    model = _get_gliner()
    labels = list(settings.store_routing_gliner_labels)
    ents = model.predict_entities(text, labels, threshold=0.5)
    sents = [s for s in re.split(r"[.!?]\s+", text) if s.strip()]
    n_sent = max(1, len(sents))
    distinct = {e["text"].strip().lower() for e in ents if e.get("text")}
    types = {e.get("label") for e in ents}
    ent_ratio = min(1.0, len(distinct) / n_sent)
    diversity = min(1.0, len(types) / 5.0)
    graph_value = 0.6 * ent_ratio + 0.4 * diversity
    return {
        "provider": "gliner", "graph_value": round(graph_value, 4),
        "entities": len(distinct), "entity_types": len(types), "sentences": n_sent,
        "ent_ratio": round(ent_ratio, 4), "diversity": round(diversity, 4),
    }


def relationship_density(text: str) -> dict[str, Any] | None:
    """Entity/relationship density score, trying configured NER providers in order."""
    if not settings.store_routing_ner_enabled or not text:
        return None
    provider = settings.store_routing_ner_provider
    order: list[str] = []
    if provider in ("spacy", "auto"):
        order.append("spacy")
    if provider in ("gliner", "auto"):
        order.append("gliner")
    sample = text[: settings.store_routing_sample_chars]
    for p in order:
        try:
            return _spacy_density(sample) if p == "spacy" else _gliner_density(sample)
        except Exception as exc:  # noqa: BLE001 — provider missing / model load
            logger.warning("NER provider %r unavailable: %s", p, exc)
    return None


def ontology_coverage(text: str, terms: set[str]) -> float:
    """Fraction of ontology terms that appear in the document text (legacy helper)."""
    if not terms or not text:
        return 0.0
    hay = text[: settings.store_routing_sample_chars].lower()
    hit = sum(1 for t in terms if t in hay)
    return hit / len(terms)


# ── Stage 3: LLM zero-shot (optional, OpenAI-compatible) ──────────────
async def _llm_classify(filename: str, text: str) -> tuple[str, float] | None:
    """Ask an OpenAI-compatible endpoint to label the doc. None when unavailable."""
    if not (settings.store_routing_llm_enabled and settings.store_routing_llm_url):
        return None
    import httpx

    sample = text[: settings.store_routing_sample_chars]
    system = (
        "You route documents in a RAG system. Classify whether a document is "
        "STRUCTURED (tabular/records/forms/specs whose facts are best kept as "
        "embedded chunks) or UNSTRUCTURED (entity-rich prose/narrative that "
        "benefits from a knowledge graph). Reply with ONLY a JSON object, no prose: "
        '{"kind": "structured" | "unstructured", "confidence": 0..1}.'
    )
    user = f"Filename: {filename}\n\nContent sample:\n{sample}"
    headers = {"Content-Type": "application/json"}
    if settings.store_routing_llm_key:
        headers["Authorization"] = f"Bearer {settings.store_routing_llm_key}"
    # NOTE: no response_format — Bedrock/Claude via the LiteLLM proxy can reject
    # it; we parse tolerantly instead.
    body = {
        "model": settings.store_routing_llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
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
            logger.warning("store-routing LLM HTTP %s: %s", resp.status_code, resp.text[:200])
            return None
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = _extract_json(content)
    except Exception as exc:  # noqa: BLE001 — never let classification break upload
        logger.warning("store-routing LLM call failed: %s", exc)
        return None
    if not parsed:
        return None
    kind = str(parsed.get("kind", "")).lower()
    conf = float(parsed.get("confidence", 0.5) or 0.5)
    if kind == "structured":
        return "vector", conf
    if kind == "unstructured":
        return "vector_graph", conf
    return None


def _extract_json(content: str) -> dict | None:
    """Parse a JSON object from an LLM reply (tolerant of code fences / prose)."""
    if not content:
        return None
    try:
        return json.loads(content)
    except (ValueError, TypeError):
        pass
    m = re.search(r"\{[^{}]*\}", content, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except ValueError:
            return None
    return None


# ── Public API ────────────────────────────────────────────────────────
async def classify_document(
    filename: str,
    content: bytes,
    content_type: str | None = None,
    *,
    ontology: tuple[bytes, str | None] | None = None,
    default_store_type: str | None = None,
) -> Classification:
    """Run the hybrid cascade and return the routing decision for one document.

    ``ontology`` is ``(bytes, rdflib_format)`` when the collection has a template
    attached; ``default_store_type`` overrides the global fallback.
    """
    ext = _ext(filename)
    fallback = normalize_store_type(
        default_store_type or settings.store_routing_default or DEFAULT_STORE_TYPE
    )

    # Extract text once (used by shape + ontology + ner + llm stages).
    text = _extract_text(filename, content, ext)

    # ── Stage 0 (SHAPE): unambiguous tabular file types -> vector ─────────
    if ext in set(settings.store_routing_tabular_extensions):
        return Classification("vector", "filetype", 0.9, {"ext": ext})

    # ── Stage 1 (SHAPE): table-ness gate (Docling for PDF/DOCX, else regex).
    # Only a HIGH table ratio short-circuits to vector; prose/ambiguous fall
    # through to the graph-value stages. (Heavy: offload to a worker thread.)
    shape, shape_src = await asyncio.to_thread(_shape_ratio, filename, content, ext, text)
    shape_detail: dict[str, Any] = {"ext": ext}
    if shape is not None:
        shape_detail.update({"table_ratio": round(shape, 4), "shape_source": shape_src})
        if shape >= settings.store_routing_table_ratio_high:
            return Classification("vector", "shape", shape, shape_detail)

    # ── Stage 2a (VALUE): ontology relationship-weighted conformance ─────
    if ontology is not None and text:
        try:
            ov = await asyncio.to_thread(
                ontology_graph_value, text, ontology[0], ontology[1]
            )
            if ov["score"] >= settings.store_routing_ontology_min_coverage:
                return Classification(
                    "vector_graph", "ontology", min(1.0, 0.5 + ov["score"]),
                    {**shape_detail, **ov},
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("ontology scoring failed for %s: %s", filename, exc)

    # ── Stage 2b (VALUE): entity/relationship density (NER) ──────────────
    if text:
        dens = await asyncio.to_thread(relationship_density, text)
        if dens is not None:
            gv = float(dens["graph_value"])
            if gv >= settings.store_routing_graph_value_high:
                return Classification("vector_graph", "ner", gv, {**shape_detail, **dens})
            if gv <= settings.store_routing_graph_value_low:
                return Classification("vector", "ner", 1.0 - gv, {**shape_detail, **dens})
            # middle band -> LLM
            shape_detail.update(dens)

        # ── Stage 3: LLM zero-shot structured/unstructured label ─────────
        llm = await _llm_classify(filename, text)
        if llm is not None:
            return Classification(llm[0], "llm", llm[1], shape_detail)

        # No confident signal: lean on shape — clearly-prose -> graph; else default.
        if shape is not None and shape <= settings.store_routing_table_ratio_low:
            return Classification(
                "vector_graph", "default", 0.55,
                {**shape_detail, "reason": "prose_no_signal"},
            )
        return Classification(fallback, "default", 0.5, {**shape_detail, "ambiguous": True})

    # No extractable text: prose-candidate binaries (e.g. unparsable PDF) take
    # the prose mapping; otherwise the configured fallback.
    if ext in set(settings.store_routing_prose_extensions):
        return Classification("vector_graph", "filetype", 0.6, {"ext": ext, "no_text": True})
    return Classification(fallback, "default", 0.5, {"ext": ext, "no_text": True})
