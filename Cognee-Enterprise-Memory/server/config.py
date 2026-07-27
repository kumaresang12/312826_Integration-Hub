"""Environment-driven settings for the Enterprise Memory service.

Reads everything from process env (loaded from .env if present). The
service connects DIRECTLY to upstream Cognee — no proxy hop.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from .metrics import DEFAULT_CHUNK_TYPES, DEFAULT_DOCUMENT_TYPES

try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _floats(name: str, default: tuple[float, ...]) -> tuple[float, ...]:
    """Parse a comma-separated env var into a tuple of floats."""
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        parts = tuple(float(p.strip()) for p in raw.split(",") if p.strip())
    except ValueError:
        return default
    return parts or default


def _csv(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    """Parse a comma-separated env var into a tuple (frozen-dataclass safe)."""
    raw = os.getenv(name)
    if not raw:
        return default
    parts = tuple(p.strip().lower() for p in raw.split(",") if p.strip())
    return parts or default


def _frozenset(name: str, default: frozenset[str]) -> frozenset[str]:
    """Parse a comma-separated env var into a lowercased frozenset."""
    raw = os.getenv(name)
    if not raw:
        return default
    parts = frozenset(p.strip().lower() for p in raw.split(",") if p.strip())
    return parts or default


@dataclass(frozen=True)
class Settings:
    # This service
    host: str = os.getenv("EM_HOST", "0.0.0.0")
    port: int = _int("EM_PORT", 8095)
    log_level: str = os.getenv("EM_LOG_LEVEL", "INFO")

    # Pluggable memory backend — see server/backends/__init__.py registry
    memory_backend: str = os.getenv("EM_MEMORY_BACKEND", "cognee")

    # Local metadata store (Postgres — same instance + DB as upstream Cognee).
    # We live inside cognee_db but in a DEDICATED schema (default: em) so we
    # never collide with Cognee's tables or Alembic migrations.
    local_db_dsn: str = os.getenv(
        "EM_DB_DSN",
        "postgresql://postgres:postgres123@localhost:5432/cognee_db",
    )
    local_db_schema: str = os.getenv("EM_DB_SCHEMA", "em")
    local_db_pool_max: int = _int("EM_DB_POOL_MAX", 10)
    local_db_command_timeout: int = _int("EM_DB_COMMAND_TIMEOUT", 30)

    # Upstream Cognee
    upstream_url: str = os.getenv("COGNEE_UPSTREAM_URL", "http://localhost:8091").rstrip("/")
    upstream_timeout: int = _int("COGNEE_UPSTREAM_TIMEOUT", 120)
    upstream_max_connections: int = _int("COGNEE_UPSTREAM_MAX_CONNECTIONS", 50)
    upstream_max_keepalive: int = _int("COGNEE_UPSTREAM_MAX_KEEPALIVE_CONNECTIONS", 10)
    # TCP keepalive on the EM->upstream socket. cognify/add hold a single HTTP
    # request open for minutes while upstream sends NO bytes; an idle gateway/LB
    # or OS cutoff (~5 min) can silently reset that connection. Enabling
    # SO_KEEPALIVE (+ per-OS TCP_KEEPIDLE/INTVL/CNT when available) keeps the
    # socket active at the network layer so it survives the long silent wait.
    upstream_tcp_keepalive: bool = os.getenv("COGNEE_UPSTREAM_TCP_KEEPALIVE", "true").lower() == "true"
    upstream_tcp_keepalive_idle_s: int = _int("COGNEE_UPSTREAM_TCP_KEEPALIVE_IDLE_S", 60)
    upstream_tcp_keepalive_interval_s: int = _int("COGNEE_UPSTREAM_TCP_KEEPALIVE_INTERVAL_S", 30)
    upstream_tcp_keepalive_count: int = _int("COGNEE_UPSTREAM_TCP_KEEPALIVE_COUNT", 5)

    # Upstream paths
    upstream_add_path: str = os.getenv("COGNEE_UPSTREAM_ADD_PATH", "/api/v1/add")
    upstream_cognify_path: str = os.getenv("COGNEE_UPSTREAM_COGNIFY_PATH", "/api/v1/cognify")
    upstream_improve_path: str = os.getenv("COGNEE_UPSTREAM_IMPROVE_PATH", "/api/v1/improve")
    run_improve_after_cognify: bool = os.getenv("EM_RUN_IMPROVE_AFTER_COGNIFY", "true").lower() == "true"
    # Incremental cognification (Cognee-native state sync). When true (default),
    # EM tells upstream Cognee to process ONLY new/changed documents on every
    # cognify (``incremental_loading=True``) and the policy-scan flow SKIPS the
    # whole-dataset wipe+rebuild — surviving files keep their vectors/graph, only
    # newly added files are built. Set false to restore the legacy behaviour
    # (policy flow wipes the upstream dataset and rebuilds every file each time).
    cognify_incremental: bool = os.getenv("EM_COGNIFY_INCREMENTAL", "true").lower() == "true"
    # Reconcile a cognify whose EM->upstream connection dropped mid-run. Upstream
    # keeps processing and finishes even after the connection is lost, so instead
    # of failing (or, worse, re-firing the heavy cognify), EM polls the upstream
    # graph until it is built and stable, then reports success. Only triggers on
    # a transport drop — real HTTP errors still fail fast.
    cognify_reconcile_enabled: bool = os.getenv("EM_COGNIFY_RECONCILE_ENABLED", "true").lower() == "true"
    cognify_reconcile_timeout_s: int = _int("EM_COGNIFY_RECONCILE_TIMEOUT_S", 1800)
    cognify_reconcile_poll_interval_s: int = _int("EM_COGNIFY_RECONCILE_POLL_INTERVAL_S", 15)
    # Heartbeat while EM holds the (silent) cognify request open. Upstream sends
    # NO bytes until it finishes, so without this EM logs nothing for minutes and
    # a stuck run is indistinguishable from a working one. Every N seconds we log
    # elapsed time + the live upstream node/edge counts, so cloud logs show EM is
    # alive AND whether upstream is still building. 0 disables the heartbeat.
    cognify_heartbeat_interval_s: int = _int("EM_COGNIFY_HEARTBEAT_INTERVAL_S", 30)
    # Finite read timeout (seconds) for the cognify request itself. THE GAP this
    # closes: with no timeout, a silently dropped connection that TCP keepalive
    # fails to detect (common behind cloud LBs/ingress) hangs EM forever, so the
    # background task never finishes and cognify_status is stuck at "running" —
    # exactly the "upstream done, EM still processing" symptom. A finite ceiling
    # forces httpx to raise a transport error, which routes into the reconcile
    # path that confirms real completion via the graph. Must exceed the longest
    # legitimate cognify. 0 = no timeout (legacy; relies solely on keepalive).
    cognify_request_timeout_s: int = _int("EM_COGNIFY_REQUEST_TIMEOUT_S", 1800)
    upstream_datasets_path: str = os.getenv("COGNEE_UPSTREAM_DATASETS_PATH", "/api/v1/datasets")
    upstream_visualize_path: str = os.getenv("COGNEE_UPSTREAM_VISUALIZE_PATH", "/api/v1/visualize")
    # Native cognee retrieval endpoint (knowledge/document search).
    upstream_search_path: str = os.getenv("COGNEE_UPSTREAM_SEARCH_PATH", "/api/v1/search")
    upstream_delete_dataset_path: str = os.getenv(
        "COGNEE_UPSTREAM_DELETE_DATASET_PATH", "/api/v1/datasets/{dataset_id}"
    )
    # Per-document delete wrapper (upstream_ext/data_delete_router.py): removes
    # one file's vectors + graph nodes/edges via Cognee-native delete_data (soft).
    upstream_delete_data_path: str = os.getenv(
        "COGNEE_UPSTREAM_DELETE_DATA_PATH", "/api/v1/data/delete"
    )
    upstream_login_path: str = os.getenv("COGNEE_UPSTREAM_AUTH_LOGIN_PATH", "/api/v1/auth/login")
    upstream_register_path: str = os.getenv("COGNEE_UPSTREAM_AUTH_REGISTER_PATH", "/api/v1/auth/register")
    # Structural code-graph wrapper endpoint (mounted on the upstream
    # cognee server by run_upstream_cognee.py). EM POSTs node/edge JSON
    # here; the upstream side rebuilds cognee DataPoints + add_data_points.
    upstream_code_datapoints_path: str = os.getenv(
        "COGNEE_UPSTREAM_CODE_DATAPOINTS_PATH", "/api/v1/code/datapoints"
    )
    # Code-graph retrieval wrappers (same upstream_ext mount as datapoints):
    # reverse-edge impact traversal + LLM-grounded fix plan.
    upstream_code_impact_path: str = os.getenv(
        "COGNEE_UPSTREAM_CODE_IMPACT_PATH", "/api/v1/code/impact"
    )
    upstream_code_fix_plan_path: str = os.getenv(
        "COGNEE_UPSTREAM_CODE_FIX_PLAN_PATH", "/api/v1/code/fix-plan"
    )
    # Document structure-aware routed cognify wrapper (mounted upstream by
    # run_upstream_cognee.py). Runs a per-document task list: ``vector`` docs
    # skip graph extraction (embed only); ``vector_graph`` docs run the full
    # pipeline (optionally ontology-guided). Absent on older upstreams, in which
    # case EM falls back to the plain /api/v1/cognify path.
    upstream_cognify_routed_path: str = os.getenv(
        "COGNEE_UPSTREAM_COGNIFY_ROUTED_PATH", "/api/v1/cognify/routed"
    )
    # SDK-free semantic near-duplicate endpoint: the upstream wrapper embeds +
    # clusters a dataset's chunks server-side and returns only the clusters (no
    # embeddings on the wire). Mounted upstream by run_upstream_cognee.py;
    # absent on older upstreams (detector degrades to a no-op).
    upstream_chunks_duplicates_path: str = os.getenv(
        "COGNEE_UPSTREAM_CHUNKS_DUPLICATES_PATH", "/api/v1/chunks/duplicates"
    )
    # Dataset-level routing: sample a dataset's document text so EM can classify a
    # subset and decide ONE store_type for the whole dataset. Mounted upstream by
    # run_upstream_cognee.py; absent on older upstreams (dataset-mode cognify then
    # falls back to the default store_type).
    upstream_dataset_sample_path: str = os.getenv(
        "COGNEE_UPSTREAM_DATASET_SAMPLE_PATH", "/api/v1/datasets/sample_text"
    )

    # Upstream multipart / payload field names
    add_file_field: str = os.getenv("COGNEE_UPSTREAM_ADD_FILE_FIELD", "data")
    add_dataset_param: str = os.getenv("COGNEE_UPSTREAM_ADD_DATASET_PARAM", "datasetName")
    dataset_field: str = os.getenv("COGNEE_UPSTREAM_DATASET_FIELD", "datasets")
    # NodeSet tag field on /add (multipart form) and the matching filter field
    # on /search (JSON body). Lets multiple apps share one dataset, tagged at
    # ingest by app_id and scoped at query time. See get_add_router /
    # get_search_router upstream.
    add_node_set_field: str = os.getenv("COGNEE_UPSTREAM_ADD_NODE_SET_FIELD", "node_set")
    search_node_name_field: str = os.getenv(
        "COGNEE_UPSTREAM_SEARCH_NODE_NAME_FIELD", "node_name"
    )
    # Field name carrying the conversation session id in the upstream /search
    # JSON body. The upstream cognee server (run_upstream_cognee.py) patches its
    # SearchPayloadDTO to accept this and forwards it into cognee.search so
    # session/short-term conversational memory engages.
    search_session_id_field: str = os.getenv(
        "COGNEE_UPSTREAM_SEARCH_SESSION_FIELD", "session_id"
    )

    # Upstream service-account credentials (auto-registered on first use)
    upstream_email: str = os.getenv(
        "COGNEE_UPSTREAM_AUTH_EMAIL", "enterprise_memory@cognee.example.com"
    )
    upstream_password: str = os.getenv(
        "COGNEE_UPSTREAM_AUTH_PASSWORD", "enterprise_memory_password_change_me"
    )
    upstream_static_token: str = os.getenv("COGNEE_UPSTREAM_TOKEN", "")

    # Retry
    retry_attempts: int = _int("COGNEE_UPSTREAM_RETRY_ATTEMPTS", 3)
    retry_backoff_base_ms: int = _int("COGNEE_UPSTREAM_RETRY_BACKOFF_BASE_MS", 150)
    retry_max_backoff_ms: int = _int("COGNEE_UPSTREAM_RETRY_MAX_BACKOFF_MS", 5000)

    # Concurrency.
    # NOTE: multi-worker (>1) requires moving the local JSON store to SQLite
    # and sharing the upstream JWT cache; keep default 1 until then.
    uvicorn_workers: int = _int("EM_UVICORN_WORKERS", 1)
    uvicorn_keep_alive: int = _int("EM_UVICORN_KEEP_ALIVE", 120)
    anyio_threads: int = _int("EM_ANYIO_THREADS", 64)

    # App-level rate limiting (sliding-window per client IP) + global concurrency cap.
    # Set rate_limit_enabled=false to disable entirely.
    rate_limit_enabled: bool = os.getenv("EM_RATE_LIMIT_ENABLED", "true").lower() == "true"
    rate_limit_per_minute: int = _int("EM_RATE_LIMIT_PER_MINUTE", 120)
    rate_limit_max_concurrent: int = _int("EM_RATE_LIMIT_MAX_CONCURRENT", 32)
    rate_limit_retry_after_seconds: int = _int("EM_RATE_LIMIT_RETRY_AFTER_SECONDS", 30)

    # ── Code-repo ingestion (server/code/) ──────────────────────────
    # Pure-Python clone + walk + tree-sitter parse, then proxied to the
    # upstream cognee server. Hard caps keep a runaway clone from
    # flooding the graph store. ``code_clone_root``/``code_github_token``
    # are empty by default (OS temp dir / anonymous clone).
    code_max_files: int = _int("EM_CODE_MAX_FILES", 5000)
    code_max_file_bytes: int = _int("EM_CODE_MAX_FILE_BYTES", 200 * 1024)
    code_default_languages: tuple[str, ...] = _csv(
        "EM_CODE_DEFAULT_LANGUAGES", ("py", "js", "jsx", "ts", "tsx", "java")
    )
    # /repos (text path): how many files per upstream /add multipart POST.
    code_upload_batch_size: int = _int("EM_CODE_UPLOAD_BATCH_SIZE", 50)
    # /codify (structural path): how many nodes/edges per add_data_points
    # batch (upstream chunks at this size to avoid Ladybug CSR assertions).
    code_write_batch_size: int = _int("EM_CODE_WRITE_BATCH_SIZE", 500)
    code_clone_root: str = os.getenv("EM_CODE_CLONE_ROOT", "")
    code_github_token: str = os.getenv("EM_CODE_GITHUB_TOKEN", "")

    # ── Document structure-aware routing — MASTER feature flag ───────────
    # Single switch for the whole feature set: per-document classification on
    # ADD, the routed/custom cognify pipeline (vector vs vector+graph), and the
    # AUTO search router. When OFF, EM behaves like the legacy build end-to-end:
    #   * add     -> no classification (every file defaults to vector_graph)
    #   * cognify -> plain /cognify (everything embedded + graphed)
    #   * search  -> no AUTO routing (uses the fallback search type)
    # ...regardless of the granular flags below. When ON, the granular flags
    # apply, so individual stages can still be toggled independently.
    feature_doc_routing_enabled: bool = (
        os.getenv("EM_FEATURE_DOC_ROUTING", "true").lower() == "true"
    )

    # ── Document structure-aware store routing (server/ingest/) ──────
    # At upload, classify each document and route it to ``vector`` (embed only,
    # for tabular/record/CSV/structured data) or ``vector_graph`` (embed + build
    # the entity graph, for entity-rich prose). The decision is stored per file
    # and applied by the routed cognify. See docs/document_routing_store_types.md.
    # Disable to keep the legacy behaviour (everything -> vector_graph via the
    # plain /cognify path). Gated by the master feature flag above.
    store_routing_enabled: bool = (
        feature_doc_routing_enabled
        and os.getenv("EM_STORE_ROUTING_ENABLED", "true").lower() == "true"
    )
    # Fallback when the classifier is inconclusive and no collection default is set.
    store_routing_default: str = os.getenv(
        "EM_STORE_ROUTING_DEFAULT", "vector_graph"
    ).strip().lower()
    # ── Routing granularity: per-document vs per-dataset ─────────────────
    # ``document`` (default): classify every file at upload and route each one
    # independently (vector vs vector_graph). ``dataset``: skip per-file
    # classification at upload; at COGNIFY, pull a SAMPLE of the dataset's
    # documents back from upstream, classify the sample, take a majority vote,
    # and apply ONE store_type to the whole dataset (homogeneous collection).
    # See docs/document_routing_store_types.md.
    store_routing_granularity: str = os.getenv(
        "EM_STORE_ROUTING_GRANULARITY", "document"
    ).strip().lower()
    # Dataset-mode sampling size: how many documents to classify to decide the
    # whole dataset. k = clamp(round(fraction * n_files), sample_min, sample_max),
    # then capped at n_files.
    store_routing_sample_fraction: float = _float(
        "EM_STORE_ROUTING_SAMPLE_FRACTION", 0.3
    )
    store_routing_sample_min: int = _int("EM_STORE_ROUTING_SAMPLE_MIN", 3)
    store_routing_sample_max: int = _int("EM_STORE_ROUTING_SAMPLE_MAX", 25)
    # Fraction of the SAMPLE that must classify as vector_graph (prose) for the
    # whole dataset to be vector_graph; otherwise vector. 0.5 = simple majority.
    # Raise toward 1.0 to bias toward vector (cheaper — needs a strong prose
    # majority to build a graph); lower toward 0 to bias toward graph (safer
    # recall — a prose minority pulls the whole dataset into the graph).
    store_routing_dataset_graph_min_fraction: float = _float(
        "EM_STORE_ROUTING_DATASET_GRAPH_MIN_FRACTION", 0.5
    )
    # File extensions (no dot) that are unambiguously tabular/structured and go
    # straight to ``vector`` without deeper inspection.
    store_routing_tabular_extensions: tuple[str, ...] = _csv(
        "EM_STORE_ROUTING_TABULAR_EXTENSIONS",
        ("csv", "tsv", "xlsx", "xls", "parquet", "json", "jsonl", "ndjson"),
    )
    # Extensions (no dot) treated as candidate prose -> inspected by the
    # heuristic (and LLM) stages to decide vector vs vector_graph.
    store_routing_prose_extensions: tuple[str, ...] = _csv(
        "EM_STORE_ROUTING_PROSE_EXTENSIONS",
        ("pdf", "docx", "doc", "txt", "md", "markdown", "html", "htm", "rtf", "rst"),
    )
    # Heuristic table-area thresholds (fraction of partitioned elements that are
    # tables). At/above ``high`` -> vector; at/below ``low`` -> vector_graph; the
    # band between is "ambiguous" and handed to the LLM stage (when enabled).
    store_routing_table_ratio_high: float = _float("EM_STORE_ROUTING_TABLE_RATIO_HIGH", 0.6)
    store_routing_table_ratio_low: float = _float("EM_STORE_ROUTING_TABLE_RATIO_LOW", 0.2)
    # Use the LLM zero-shot classifier for ambiguous docs (hybrid mode). When
    # false (or the endpoint below is unset), ambiguous docs fall back to the
    # collection/global default. EM is SDK-free, so the LLM stage calls an
    # OpenAI-compatible chat endpoint (e.g. the LiteLLM proxy already in the
    # stack) over httpx; leave the URL empty to disable.
    store_routing_llm_enabled: bool = (
        os.getenv("EM_STORE_ROUTING_LLM_ENABLED", "true").lower() == "true"
    )
    # URL/key fall back to the shared LiteLLM proxy vars (LITELLM_URL /
    # LITELLM_API_KEY) so the LLM stage works with the keys already in the
    # environment without re-entering them.
    store_routing_llm_url: str = (
        os.getenv("EM_STORE_ROUTING_LLM_URL") or os.getenv("LITELLM_URL", "")
    ).rstrip("/")
    # Default to the Sonnet 4.5 alias on the LiteLLM proxy. NOTE: when calling the
    # proxy's OpenAI-compatible /chat/completions directly, use the bare alias
    # (NO 'openai/' prefix — that prefix is only for the litellm SDK's router).
    store_routing_llm_model: str = os.getenv(
        "EM_STORE_ROUTING_LLM_MODEL", "bedrock-claude-sonnet-4-5"
    )
    store_routing_llm_key: str = (
        os.getenv("EM_STORE_ROUTING_LLM_KEY") or os.getenv("LITELLM_API_KEY", "")
    )
    store_routing_llm_timeout: int = _int("EM_STORE_ROUTING_LLM_TIMEOUT", 30)
    # Max characters of a document sampled for heuristic/LLM classification.
    store_routing_sample_chars: int = _int("EM_STORE_ROUTING_SAMPLE_CHARS", 8000)
    # Ontology coverage (weighted fraction of ontology terms found in the
    # document) at/above which the doc "conforms" -> vector_graph (ontology-guided).
    store_routing_ontology_min_coverage: float = _float(
        "EM_STORE_ROUTING_ONTOLOGY_MIN_COVERAGE", 0.15
    )
    # Ontology scoring weights relationship predicates (owl:ObjectProperty) far
    # above class nouns: a TABLE matches the class nouns (Employee, Department)
    # but rarely expresses the PREDICATES in sentences (reportsTo, partOf) — only
    # prose does. score = w*predicate_coverage + (1-w)*class_coverage.
    store_routing_ontology_predicate_weight: float = _float(
        "EM_STORE_ROUTING_ONTOLOGY_PREDICATE_WEIGHT", 0.7
    )

    # ── Shape stage: Docling layout analysis (PDF/DOCX/PPTX) ──────────────
    # When enabled and docling is installed, the shape (table-vs-narrative) ratio
    # for complex binary docs is computed from docling's element labels instead of
    # the cheap regex (which can't see tables inside a PDF). Degrades to the regex
    # heuristic when docling is absent or conversion fails.
    store_routing_docling_enabled: bool = (
        os.getenv("EM_STORE_ROUTING_DOCLING_ENABLED", "true").lower() == "true"
    )
    store_routing_docling_extensions: tuple[str, ...] = _csv(
        "EM_STORE_ROUTING_DOCLING_EXTENSIONS", ("pdf", "docx", "doc", "pptx", "ppt")
    )

    # ── Graph-value stage: entity/relationship density (NER) ─────────────
    # For prose/ambiguous docs, measure how entity/relationship-rich the text is —
    # the real signal for "will a knowledge graph add value". High -> vector_graph,
    # low -> vector, middle band -> LLM. Degrades to the LLM stage when the chosen
    # NER provider isn't installed.
    store_routing_ner_enabled: bool = (
        os.getenv("EM_STORE_ROUTING_NER_ENABLED", "true").lower() == "true"
    )
    # spacy | gliner | auto (auto tries spaCy then GLiNER). spaCy is the default:
    # it yields subject-verb-object relations (a true relationship signal); GLiNER
    # is zero-shot NER (entities only, relations approximated).
    store_routing_ner_provider: str = os.getenv(
        "EM_STORE_ROUTING_NER_PROVIDER", "spacy"
    ).strip().lower()
    store_routing_spacy_model: str = os.getenv(
        "EM_STORE_ROUTING_SPACY_MODEL", "en_core_web_sm"
    )
    store_routing_gliner_model: str = os.getenv(
        "EM_STORE_ROUTING_GLINER_MODEL", "urchade/gliner_mediumv2.1"
    )
    store_routing_gliner_labels: tuple[str, ...] = _csv(
        "EM_STORE_ROUTING_GLINER_LABELS",
        (
            "person", "organization", "location", "date", "product", "event",
            "role", "department", "project", "system", "technology",
        ),
    )
    # Graph-value thresholds on the unified [0,1] axis (1 = relationship-rich prose,
    # 0 = pure table). At/above high -> vector_graph; at/below low -> vector; the
    # band between is handed to the LLM stage.
    store_routing_graph_value_high: float = _float(
        "EM_STORE_ROUTING_GRAPH_VALUE_HIGH", 0.5
    )
    store_routing_graph_value_low: float = _float(
        "EM_STORE_ROUTING_GRAPH_VALUE_LOW", 0.2
    )
    # Weight of RELATIONS vs entities in the density score (relations justify a
    # graph, so they dominate). score = w*rel_ratio + (1-w)*entity_ratio.
    store_routing_relation_weight: float = _float(
        "EM_STORE_ROUTING_RELATION_WEIGHT", 0.7
    )

    # ── AUTO retrieval router (server/retrieval.py) ──────────────────
    # AUTO inspects the collection's store-type composition (vector vs
    # vector_graph documents) and the query intent, then picks ONE cognee
    # built-in search type — never a custom retriever. This avoids the
    # FEELING_LUCKY failure mode where a relational guess routes a vector-only
    # (e.g. CSV) lookup to GRAPH_COMPLETION, which has no data for it.
    #   * pure-vector collection      -> RAG_COMPLETION (graph would be empty)
    #   * pure-graph collection       -> GRAPH_COMPLETION
    #   * mixed collection            -> relational query -> GRAPH_COMPLETION;
    #                                    factual/lookup query -> RAG_COMPLETION
    #                                    (biased to RAG: it covers EVERY document
    #                                    because all chunks are embedded)
    # Falls back to FEELING_LUCKY when resolution can't be completed.
    auto_search_enabled: bool = (
        feature_doc_routing_enabled
        and os.getenv("EM_AUTO_SEARCH_ENABLED", "true").lower() == "true"
    )
    # Search type AUTO maps to for STRUCTURED/tabular queries (records, numbers,
    # salaries, counts, comparisons) — vector covers every document.
    auto_search_vector_type: str = os.getenv(
        "EM_AUTO_SEARCH_VECTOR_TYPE", "RAG_COMPLETION"
    ).strip().upper()
    # Search type AUTO maps to for a homogeneous PURE-GRAPH collection (every doc
    # is vector_graph). Defaults to FEELING_LUCKY so cognee's own router adapts per
    # query (RAG vs graph). If that FEELING_LUCKY search errors or returns nothing
    # (e.g. its SearchTypeSelector picked NATURAL_LANGUAGE), the search layer
    # automatically RE-RUNS with auto_search_lucky_fallback_type — see below — so
    # we keep cognee's adaptivity without globally banning any search type.
    auto_search_graph_type: str = os.getenv(
        "EM_AUTO_SEARCH_GRAPH_TYPE", "FEELING_LUCKY"
    ).strip().upper()
    # Search type AUTO maps to for a graph-target / entity-relationship query in a
    # MIXED collection. FEELING_LUCKY (same adapt-then-fallback behaviour).
    auto_search_mixed_graph_type: str = os.getenv(
        "EM_AUTO_SEARCH_MIXED_GRAPH_TYPE", "FEELING_LUCKY"
    ).strip().upper()
    # Runtime safety net: when a FEELING_LUCKY search (whether AUTO-resolved or
    # picked manually) ERRORS or returns NO results, transparently re-run the query
    # once with this robust retriever instead. Keeps cognee's per-query routing as
    # the primary path while guaranteeing graph collections still answer.
    auto_search_lucky_fallback_enabled: bool = (
        feature_doc_routing_enabled
        and os.getenv("EM_AUTO_SEARCH_LUCKY_FALLBACK_ENABLED", "true").lower() == "true"
    )
    auto_search_lucky_fallback_type: str = os.getenv(
        "EM_AUTO_SEARCH_LUCKY_FALLBACK_TYPE", "GRAPH_COMPLETION"
    ).strip().upper()
    # Document-identification probe (mixed collections only): run a cheap CHUNKS
    # vector search, find which document(s) the query is most relevant to, read
    # their store_type, and route on THAT (vector doc -> RAG; vector_graph doc ->
    # mixed_graph_type). Falls back to the structured/unstructured query
    # classifier when chunk->document mapping isn't available.
    auto_search_probe_enabled: bool = (
        os.getenv("EM_AUTO_SEARCH_PROBE_ENABLED", "true").lower() == "true"
    )
    auto_search_probe_top_k: int = _int("EM_AUTO_SEARCH_PROBE_TOP_K", 5)
    # Type used when AUTO can't determine composition/intent (e.g. classifier down).
    auto_search_fallback_type: str = os.getenv(
        "EM_AUTO_SEARCH_FALLBACK_TYPE", "FEELING_LUCKY"
    ).strip().upper()
    # ── Conversational (session) search ──────────────────────────────────
    # Cognee only applies session/short-term memory to completion search types
    # (GRAPH_COMPLETION, RAG_COMPLETION, TRIPLET_COMPLETION). When a request
    # carries a session_id but the effective type is not session-aware (e.g.
    # AUTO -> FEELING_LUCKY / CHUNKS), EM coerces it to this type so memory
    # actually engages.
    session_search_default_type: str = os.getenv(
        "EM_SESSION_SEARCH_DEFAULT_TYPE", "GRAPH_COMPLETION"
    ).strip().upper()
    # Use the LLM (Sonnet via LiteLLM, reusing the store-routing creds) to classify
    # query intent for the ambiguous mixed case. Off -> heuristic keywords only.
    auto_search_llm_enabled: bool = (
        os.getenv("EM_AUTO_SEARCH_LLM_ENABLED", "true").lower() == "true"
    )

    # ── Per-collection metrics (server/routers/metrics.py) ───────────
    # All metrics are derived on-read from data we already have (the
    # upstream knowledge graph + local collection timestamps); nothing is
    # persisted and no external tooling is required. Tunables below let an
    # operator calibrate the heuristics to their corpus without code edits.
    #
    # Freshness buckets a collection by the age (in days) of its last
    # successful graph build: fresh <= FRESH_DAYS < aging <= AGING_DAYS < stale.
    metrics_fresh_days: int = _int("EM_METRICS_FRESH_DAYS", 30)
    metrics_aging_days: int = _int("EM_METRICS_AGING_DAYS", 90)
    # Quality-index target baselines: the per-document / per-entity ratios
    # at which each quality sub-score saturates to 1.0. Tune to your corpus.
    #   chunks_per_doc   (C*) — extraction completeness
    #   edges_per_entity (K*) — graph connectivity
    #   entities_per_doc (E*) — entity richness
    metrics_target_chunks_per_doc: float = _float("EM_METRICS_TARGET_CHUNKS_PER_DOC", 5.0)
    metrics_target_edges_per_entity: float = _float("EM_METRICS_TARGET_EDGES_PER_ENTITY", 1.5)
    metrics_target_entities_per_doc: float = _float("EM_METRICS_TARGET_ENTITIES_PER_DOC", 10.0)
    # Quality-index weights (extraction, connectivity, richness). Normalised
    # at use, so they need not sum to 1.
    metrics_quality_weights: tuple[float, ...] = _floats(
        "EM_METRICS_QUALITY_WEIGHTS", (0.3, 0.4, 0.3)
    )
    # Bound the per-collection graph fan-out when computing metrics in bulk.
    metrics_max_concurrency: int = _int("EM_METRICS_MAX_CONCURRENCY", 5)
    # Node ``type`` vocabulary used to classify graph nodes as chunks /
    # documents (everything else is an entity). Defaults match cognee; a
    # different memory backend can override these (comma-separated, lower-cased)
    # so the metrics + duplicate detectors keep working without code changes.
    metrics_chunk_types: frozenset[str] = _frozenset(
        "EM_METRICS_CHUNK_TYPES", DEFAULT_CHUNK_TYPES
    )
    metrics_document_types: frozenset[str] = _frozenset(
        "EM_METRICS_DOCUMENT_TYPES", DEFAULT_DOCUMENT_TYPES
    )

    # ── Alerts module (server/alerts/) ───────────────────────────────
    # A separate alerts plane (persistence + lifecycle + detectors) layered
    # on top of EM. Detectors can run on ingestion (after a successful
    # cognify) and/or on demand via POST /api/v1/alerts/scan; external
    # detectors (PII scanner, hallucination eval, policy guard) feed alerts
    # in via POST /api/v1/alerts.
    alerts_enabled: bool = os.getenv("EM_ALERTS_ENABLED", "true").lower() == "true"
    # Run the built-in detectors automatically after a successful cognify.
    alerts_scan_on_cognify: bool = (
        os.getenv("EM_ALERTS_SCAN_ON_COGNIFY", "true").lower() == "true"
    )
    # Stale-content detector: flag a collection whose last successful build is
    # older than this many days.
    alerts_stale_days: int = _int("EM_ALERTS_STALE_DAYS", 90)
    # Default SLAs (seconds) used when an alert doesn't carry its own.
    alerts_ack_sla_seconds: int = _int("EM_ALERTS_ACK_SLA_SECONDS", 1800)       # 30m
    alerts_resolve_sla_seconds: int = _int("EM_ALERTS_RESOLVE_SLA_SECONDS", 14400)  # 4h

    # ── PII detector (server/alerts/pii.py) ──────────────────────────
    # Config-driven PII/PHI scanner. TODAY this is a dependency-free regex/
    # heuristic scanner over graph node text; the PERMANENT plan is Microsoft
    # Presidio (scanner="presidio"), which swaps in without touching the
    # detector — it only depends on the PiiScanner protocol. If "presidio" is
    # selected but unavailable, we log a warning and fall back to "regex".
    alerts_pii_enabled: bool = os.getenv("EM_ALERTS_PII_ENABLED", "true").lower() == "true"
    alerts_pii_scanner: str = os.getenv("EM_ALERTS_PII_SCANNER", "regex").strip().lower()
    # Active recognizers (comma-separated, lower-cased). Empty/unset = all
    # built-in recognizers. e.g. EM_ALERTS_PII_ENTITIES=email,us_ssn,credit_card
    alerts_pii_entities: tuple[str, ...] = _csv("EM_ALERTS_PII_ENTITIES", ())

    # ── Policy detector (server/alerts/policy.py) ────────────────────
    # Config-driven governance rule engine. TODAY this is a built-in rule
    # engine over collection metadata + metrics; the PERMANENT plan is an
    # external governance engine (e.g. OPA / GxP-Policy-Guard) selected via
    # EM_ALERTS_POLICY_ENGINE=external, which swaps in without touching the
    # detector. If "external" is selected but unavailable, we log a warning and
    # fall back to the built-in "rules" engine (mirrors the PII Presidio path).
    alerts_policy_enabled: bool = os.getenv("EM_ALERTS_POLICY_ENABLED", "true").lower() == "true"
    alerts_policy_engine: str = os.getenv("EM_ALERTS_POLICY_ENGINE", "rules").strip().lower()
    # Active rules (comma-separated). Empty/unset = all built-in rules.
    # Known: restricted_document, banned_filetype, low_trust.
    alerts_policy_rules: tuple[str, ...] = _csv("EM_ALERTS_POLICY_RULES", ())
    # restricted_document: document basenames CONTAINING any of these
    # (case-insensitive substrings) are flagged for governed handling.
    alerts_policy_restricted_patterns: tuple[str, ...] = _csv(
        "EM_ALERTS_POLICY_RESTRICTED_PATTERNS", ("confidential", "restricted", "secret"),
    )
    # banned_filetype: document extensions (no dot) that must not be ingested.
    # Empty = rule is a no-op. e.g. EM_ALERTS_POLICY_BANNED_EXTENSIONS=exe,zip,bin
    alerts_policy_banned_extensions: tuple[str, ...] = _csv(
        "EM_ALERTS_POLICY_BANNED_EXTENSIONS", (),
    )
    # low_trust: flag a built collection whose trust score is below this.
    # 0 disables the rule (default) to avoid noise.
    alerts_policy_min_trust: int = _int("EM_ALERTS_POLICY_MIN_TRUST", 0)

    # ── Semantic near-duplicate detector (server/alerts/semdup.py) ───
    # Cognify-time check: the upstream /api/v1/chunks/duplicates wrapper embeds +
    # clusters a collection's chunks server-side (only clusters cross the wire)
    # and flags chunks whose cosine similarity >= threshold — near-duplicate
    # CONTENT (same or across files) that Cognee's content-hash dedup does NOT
    # catch. Runs only on a SCOPED scan (e.g. after cognify). Requires the
    # upstream wrapper; no-op (logged) if it's unavailable.
    alerts_semdup_enabled: bool = (
        os.getenv("EM_ALERTS_SEMDUP_ENABLED", "true").lower() == "true"
    )
    # Cosine threshold to call two chunks near-duplicates (0..1).
    alerts_semdup_threshold: float = _float("EM_ALERTS_SEMDUP_THRESHOLD", 0.92)
    # Ignore chunks shorter than this (headers/boilerplate over-match).
    alerts_semdup_min_chars: int = _int("EM_ALERTS_SEMDUP_MIN_CHARS", 80)
    # Safety cap on chunks compared per collection (pairwise cosine is O(n²)).
    alerts_semdup_max_chunks: int = _int("EM_ALERTS_SEMDUP_MAX_CHUNKS", 2000)

    # ── Pre-cognify ingest guard (server/alerts/ingest_guard.py) ─────
    # Governance + PII checks run AT FILE UPLOAD (before content is embedded
    # into the graph/vector store), reusing the same policy + pii engines. The
    # enforcement ACTION is config-driven (no hard-coded route):
    #   off | alert | block | block_alert
    # - governance (banned_filetype / restricted_document): defaults to
    #   block_alert (reject the upload AND raise an alert).
    # - pii (raw text of text-like files): defaults to alert (allow + alert).
    alerts_scan_on_upload: bool = os.getenv("EM_ALERTS_SCAN_ON_UPLOAD", "true").lower() == "true"
    alerts_upload_policy_action: str = os.getenv(
        "EM_ALERTS_UPLOAD_POLICY_ACTION", "block_alert"
    ).strip().lower()
    alerts_upload_pii_action: str = os.getenv(
        "EM_ALERTS_UPLOAD_PII_ACTION", "alert"
    ).strip().lower()
    # Extensions (no dot) decoded as UTF-8 for raw PII / policy scan text_preview.
    alerts_pii_text_extensions: tuple[str, ...] = _csv(
        "EM_ALERTS_PII_TEXT_EXTENSIONS",
        ("txt", "md", "markdown", "csv", "tsv", "json", "log", "text",
         "yaml", "yml", "xml", "html", "htm", "ini", "rst"),
    )
    # Raw-phase text extraction for binary/office docs before CPE pii_scan.
    pii_extraction_backend: str = os.getenv(
        "EM_PII_EXTRACTION_BACKEND", "docling"
    ).strip().lower()
    pii_docling_extensions: tuple[str, ...] = _csv(
        "EM_PII_DOCLING_EXTENSIONS",
        (
            "pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx",
            "odt", "odp", "ods", "rtf", "epub",
        ),
    )
    pii_extract_max_chars: int = _int("EM_PII_EXTRACT_MAX_CHARS", 50000)
    # Docling PDF options for policy/PII text extraction (avoid OCR model downloads by default).
    pii_docling_ocr: bool = (
        os.getenv("EM_PII_DOCLING_OCR", "false").lower() == "true"
    )
    pii_docling_table_structure: bool = (
        os.getenv("EM_PII_DOCLING_TABLE_STRUCTURE", "false").lower() == "true"
    )
    pii_pdf_text_fallback: bool = (
        os.getenv("EM_PII_PDF_TEXT_FALLBACK", "true").lower() == "true"
    )

    # ── Common Policy Engine (external governance) ─────────────────────
    policy_engine_enabled: bool = (
        os.getenv("EM_POLICY_ENGINE_ENABLED", "false").lower() == "true"
    )
    policy_engine_url: str = os.getenv("POLICY_ENGINE_URL", "http://localhost:8096").rstrip("/")
    policy_engine_timeout: float = _float("POLICY_ENGINE_TIMEOUT", 15.0)
    # When upload-time CPE call fails: block (fail closed) or allow + log.
    policy_engine_fail_closed: bool = (
        os.getenv("EM_POLICY_ENGINE_FAIL_CLOSED", "true").lower() == "true"
    )
    default_tenant_id: str = os.getenv("EM_DEFAULT_TENANT_ID", "em_tenant_1")
    policy_scan_enabled: bool = (
        os.getenv("EM_POLICY_SCAN_ENABLED", "true").lower() == "true"
    )

    # ── Draft store (MinIO) — Stage-1 raw docs before vector pipeline ──
    draft_store_enabled: bool = (
        os.getenv("EM_DRAFT_STORE_ENABLED", "true").lower() == "true"
    )
    draft_minio_endpoint: str = os.getenv(
        "EM_DRAFT_MINIO_ENDPOINT", "http://localhost:9020"
    ).rstrip("/")
    draft_minio_access_key: str = os.getenv("EM_DRAFT_MINIO_ACCESS_KEY", "minioadmin")
    draft_minio_secret_key: str = os.getenv("EM_DRAFT_MINIO_SECRET_KEY", "minioadmin")
    draft_minio_bucket: str = os.getenv("EM_DRAFT_MINIO_BUCKET", "em-drafts")
    final_minio_bucket: str = os.getenv("EM_FINAL_MINIO_BUCKET", "em-store-final")
    # Run retrieval-stage CPE policies on POST /search results.
    retrieval_policy_enabled: bool = (
        os.getenv("EM_RETRIEVAL_POLICY_ENABLED", "true").lower() == "true"
    )


settings = Settings()
