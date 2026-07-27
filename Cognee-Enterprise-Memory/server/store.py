"""Postgres-backed registry of collection metadata.

Cognee upstream creates a dataset lazily on first ``/add`` call. We
need the rich "collection" metadata (description, visibility, doc type,
metadata-config) BEFORE any files exist, so we persist it in our own
Postgres table and join with the upstream dataset list on read.

Why Postgres (and not the previous JSON file):
    * upstream Cognee already runs on Postgres in this stack \u2014 same DB
      family, same ops playbook, same backup story.
    * safe for multi-worker (asyncpg pool + UNIQUE constraint on name).
    * JSONB columns let us keep ``document_types`` and ``metadata_fields``
      schemaless without an extra migration per change.

Schema is created/repaired on startup via :func:`init_store`.
"""
from __future__ import annotations

import json
import logging
import secrets
from datetime import datetime, timezone
from typing import Any

import asyncpg

from .config import settings

# Public-facing collection identifier: ``EM-DS-`` + 6 random digits.
# ~1M space; on collision we retry up to ``_ID_MAX_RETRIES`` times.
_ID_PREFIX = "EM-DS-"
_ID_MAX_RETRIES = 20


def _new_external_id() -> str:
    return f"{_ID_PREFIX}{secrets.randbelow(1_000_000):06d}"

logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None
_TABLE: str = '"em".em_collections'  # set in init_store()
_JOBS_TABLE: str = '"em".em_repo_jobs'  # set in init_store()
_FILES_TABLE: str = '"em".em_files'  # set in init_store()
_PROFILES_TABLE: str = '"em".em_collection_profiles'  # set in init_store()

# Valid per-document store types. ``vector`` embeds chunks only; ``vector_graph``
# also builds the entity/relationship graph (see store-routing docs).
STORE_TYPES = ("vector", "vector_graph")
DEFAULT_STORE_TYPE = "vector_graph"
# Sentinel store_type for files awaiting a deferred (dataset-mode) decision:
# recorded at upload with NO per-file classification; overwritten for the whole
# collection at cognify by the dataset-level majority vote. It is NOT a real
# store type — composition/retrieval treat it as "unknown" until cognify runs.
PENDING_STORE_TYPE = "pending"


def normalize_store_type(value: str | None) -> str:
    """Coerce an arbitrary string to a valid store type (default on miss)."""
    v = (value or "").strip().lower()
    if v in ("vector_graph", "graph", "both", "vector+graph", "vectorgraph"):
        return "vector_graph"
    if v in ("vector", "vector_only", "vectoronly"):
        return "vector"
    return DEFAULT_STORE_TYPE


def _validate_ident(name: str) -> str:
    if not name or not all(c.isalnum() or c == "_" for c in name):
        raise ValueError(f"invalid Postgres identifier: {name!r}")
    return name

_SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS {schema};
CREATE TABLE IF NOT EXISTS {schema}.em_collections (
    name             TEXT PRIMARY KEY,
    description      TEXT NOT NULL DEFAULT '',
    visibility       TEXT NOT NULL DEFAULT 'private',
    document_types   JSONB NOT NULL DEFAULT '[]'::jsonb,
    metadata_fields  JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS cognify_status      TEXT;
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS cognify_started_at  TIMESTAMPTZ;
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS cognify_finished_at TIMESTAMPTZ;
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS cognify_error       TEXT;
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS external_id         TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS em_collections_external_id_uq
    ON {schema}.em_collections (external_id);

-- Repo/codify ingest jobs. ``job_type`` distinguishes the text path
-- (``repo`` -> upstream /add + /cognify) from the structural path
-- (``codify`` -> upstream /code/datapoints). ``counts`` is a free-form
-- JSONB progress blob written by the routers.
CREATE TABLE IF NOT EXISTS {schema}.em_repo_jobs (
    job_id          TEXT PRIMARY KEY,
    collection_name TEXT NOT NULL,
    job_type        TEXT NOT NULL DEFAULT 'repo',
    source          TEXT,
    status          TEXT NOT NULL DEFAULT 'queued',
    message         TEXT NOT NULL DEFAULT '',
    error           TEXT,
    counts          JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS em_repo_jobs_collection_idx
    ON {schema}.em_repo_jobs (collection_name);

-- Per-upload file records. Cognee does not attribute an app/NodeSet to its
-- Data items, so we record (collection, app_id, filename) here at upload time
-- to power the per-app file dashboard. ``app_id`` is NULL for untagged uploads.
--
-- Document structure-aware store routing (see docs/document_routing_store_types.md):
-- each file also carries a ``store_type`` decided at upload by the classifier
-- (``vector`` = embed only; ``vector_graph`` = embed + build the entity graph).
-- ``docset_id`` is a stable per-document handle linking this row to its dataset
-- and store_type; ``classify_source`` records which stage decided it
-- (filetype|shape|ontology|ner|llm|default|manual), ``classify_confidence`` the
-- 0..1 confidence, and ``classify_detail`` the per-stage signals (graph_value,
-- predicate/class coverage, table_ratio, …) used to explain the decision.
CREATE TABLE IF NOT EXISTS {schema}.em_files (
    id              BIGSERIAL PRIMARY KEY,
    collection_name TEXT NOT NULL,
    app_id          TEXT,
    filename        TEXT NOT NULL,
    content_type    TEXT,
    size_bytes      BIGINT NOT NULL DEFAULT 0,
    uploaded_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS em_files_collection_idx
    ON {schema}.em_files (collection_name);
CREATE INDEX IF NOT EXISTS em_files_app_idx
    ON {schema}.em_files (collection_name, app_id);
-- Online migrations for the store-routing columns (CREATE TABLE IF NOT EXISTS
-- won't add columns to a pre-existing em_files table).
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS docset_id           TEXT;
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS store_type          TEXT NOT NULL DEFAULT 'vector_graph';
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS classify_source     TEXT;
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS classify_confidence DOUBLE PRECISION;
-- ``classify_detail`` holds the per-stage routing signals (graph_value,
-- predicate_coverage, table_ratio, shape_source, relations/entities, …) so the UI
-- can explain WHY a document was routed the way it was.
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS classify_detail     JSONB NOT NULL DEFAULT '{{}}'::jsonb;
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS draft_uri           TEXT;
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS final_uri           TEXT;
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS content_hash        TEXT;
ALTER TABLE {schema}.em_files ADD COLUMN IF NOT EXISTS pipeline_status     TEXT NOT NULL DEFAULT 'promoted';
CREATE INDEX IF NOT EXISTS em_files_docset_idx
    ON {schema}.em_files (collection_name, docset_id);
-- Re-upload semantics: a filename is unique within a collection, so re-uploading
-- REPLACES the prior version (see record_files ON CONFLICT) instead of creating a
-- duplicate row. Dedupe any legacy duplicates (keep newest id) before enforcing.
DELETE FROM {schema}.em_files a
    USING {schema}.em_files b
    WHERE a.collection_name = b.collection_name
      AND a.filename = b.filename
      AND a.id < b.id;
CREATE UNIQUE INDEX IF NOT EXISTS em_files_collection_filename_key
    ON {schema}.em_files (collection_name, filename);

-- Per-collection profile: ontology template (RDF/OWL/TTL) + routing policy.
-- When an ontology template is attached, the classifier validates each document
-- against it (conforms -> vector_graph, ontology-guided extraction) and the
-- routed cognify passes the ontology to upstream cognee for graph docs.
-- ``ontology_template`` holds the raw bytes; ``ontology_format`` is an rdflib
-- parse format hint (xml|turtle|n3|...); ``default_store_type`` is the fallback
-- when the classifier is inconclusive; ``classifier_config`` is a free-form
-- JSONB blob for future tuning knobs.
CREATE TABLE IF NOT EXISTS {schema}.em_collection_profiles (
    collection_name    TEXT PRIMARY KEY,
    ontology_template  BYTEA,
    ontology_filename  TEXT,
    ontology_format    TEXT,
    default_store_type TEXT NOT NULL DEFAULT 'vector_graph',
    classifier_config  JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Online migrations for em_repo_jobs tables created before these columns
-- existed (CREATE TABLE IF NOT EXISTS won't add columns to an old table).
ALTER TABLE {schema}.em_repo_jobs ADD COLUMN IF NOT EXISTS job_type   TEXT NOT NULL DEFAULT 'repo';
ALTER TABLE {schema}.em_repo_jobs ADD COLUMN IF NOT EXISTS source     TEXT;
ALTER TABLE {schema}.em_repo_jobs ADD COLUMN IF NOT EXISTS error      TEXT;
ALTER TABLE {schema}.em_repo_jobs ADD COLUMN IF NOT EXISTS counts     JSONB NOT NULL DEFAULT '{{}}'::jsonb;
ALTER TABLE {schema}.em_repo_jobs ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();
ALTER TABLE {schema}.em_repo_jobs ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now();

-- EM tenant + policy bindings (Common Policy Engine integration)
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS tenant_id TEXT;
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS policy_bindings JSONB NOT NULL DEFAULT '[]'::jsonb;
-- Cached graph-derived stats snapshot (documents, chunks, entities, edges, nodes)
-- persisted at cognify completion. The datasets list serves these instead of
-- re-reading each dataset's graph, so listing N collections no longer fans out
-- N upstream /visualize graph reads against the shared Neptune graph.
ALTER TABLE {schema}.em_collections ADD COLUMN IF NOT EXISTS cognify_stats JSONB NOT NULL DEFAULT '{{}}'::jsonb;
"""

_SELECT_COLS = (
    "external_id AS id, name, description, visibility, document_types, metadata_fields,"
    " tenant_id, policy_bindings,"
    " created_at, updated_at,"
    " cognify_status, cognify_started_at, cognify_finished_at, cognify_error,"
    " cognify_stats"
)


def _utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _row_to_dict(row: asyncpg.Record) -> dict[str, Any]:
    d = dict(row)
    for k in ("document_types", "metadata_fields", "policy_bindings"):
        v = d.get(k)
        if isinstance(v, str):
            try:
                d[k] = json.loads(v)
            except ValueError:
                d[k] = []
        elif v is None:
            d[k] = []
    if d.get("policy_bindings") is None:
        d["policy_bindings"] = []
    cs = d.get("cognify_stats")
    if isinstance(cs, str):
        try:
            d["cognify_stats"] = json.loads(cs)
        except ValueError:
            d["cognify_stats"] = {}
    elif cs is None:
        d["cognify_stats"] = {}
    d["created_at"] = _utc_iso(d.get("created_at"))
    d["updated_at"] = _utc_iso(d.get("updated_at"))
    d["cognify_started_at"]  = _utc_iso(d.get("cognify_started_at"))
    d["cognify_finished_at"] = _utc_iso(d.get("cognify_finished_at"))
    return d


def _safe_dsn(dsn: str) -> str:
    try:
        scheme, rest = dsn.split("://", 1)
        if "@" in rest and ":" in rest.split("@", 1)[0]:
            creds, tail = rest.split("@", 1)
            user, _ = creds.split(":", 1)
            return f"{scheme}://{user}:***@{tail}"
    except ValueError:
        pass
    return dsn


async def init_store() -> None:
    """Create the asyncpg pool and ensure the schema. Idempotent."""
    global _pool, _TABLE, _JOBS_TABLE, _FILES_TABLE, _PROFILES_TABLE
    if _pool is not None:
        return
    dsn = settings.local_db_dsn
    schema = _validate_ident(settings.local_db_schema)
    _TABLE = f'"{schema}".em_collections'
    _JOBS_TABLE = f'"{schema}".em_repo_jobs'
    _FILES_TABLE = f'"{schema}".em_files'
    _PROFILES_TABLE = f'"{schema}".em_collection_profiles'
    logger.info(
        "connecting local metadata store \u2014 %s schema=%s", _safe_dsn(dsn), schema
    )
    _pool = await asyncpg.create_pool(
        dsn=dsn,
        min_size=1,
        max_size=settings.local_db_pool_max,
        command_timeout=settings.local_db_command_timeout,
    )
    async with _pool.acquire() as conn:
        await conn.execute(_SCHEMA_SQL.format(schema=f'"{schema}"'))
        # Backfill external_id for any legacy rows (pre-id schema).
        legacy = await conn.fetch(
            f"SELECT name FROM {_TABLE} WHERE external_id IS NULL"
        )
        for row in legacy:
            for _ in range(_ID_MAX_RETRIES):
                new_id = _new_external_id()
                try:
                    await conn.execute(
                        f"UPDATE {_TABLE} SET external_id = $1 WHERE name = $2",
                        new_id, row["name"],
                    )
                    break
                except asyncpg.UniqueViolationError:
                    continue
        if legacy:
            logger.info("backfilled external_id for %d legacy collection(s)", len(legacy))
    logger.info("local metadata store ready (%s)", _TABLE)


async def shutdown_store() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def _get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("store not initialised \u2014 call init_store() at app startup")
    return _pool


def get_pool() -> asyncpg.Pool:
    """Public accessor for the shared asyncpg pool.

    Used by sibling modules (e.g. ``server.alerts.store``) that persist into
    the same Postgres DB + ``em`` schema and want to reuse the one pool
    created by :func:`init_store` rather than opening their own.
    """
    return _get_pool()


def get_schema() -> str:
    """Validated ``em`` schema name (matches the tables created here)."""
    return _validate_ident(settings.local_db_schema)


# \u2500\u2500 Public API (unchanged signatures vs. previous JSON store) \u2500\u2500\u2500\u2500\u2500
async def list_all() -> list[dict[str, Any]]:
    pool = _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"SELECT {_SELECT_COLS} FROM {_TABLE} ORDER BY created_at"
        )
    return [_row_to_dict(r) for r in rows]


async def get(name: str) -> dict[str, Any] | None:
    pool = _get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT {_SELECT_COLS} FROM {_TABLE} WHERE name = $1",
            name,
        )
    return _row_to_dict(row) if row else None


async def get_by_id(external_id: str) -> dict[str, Any] | None:
    """Look up by the public ``EM-DS-NNNNNN`` identifier."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT {_SELECT_COLS} FROM {_TABLE} WHERE external_id = $1",
            external_id,
        )
    return _row_to_dict(row) if row else None


async def create(record: dict[str, Any]) -> dict[str, Any]:
    pool = _get_pool()
    name = record["name"]
    async with pool.acquire() as conn:
        row = None
        for attempt in range(_ID_MAX_RETRIES):
            new_id = _new_external_id()
            try:
                row = await conn.fetchrow(
                    f"""
                    INSERT INTO {_TABLE}
                        (name, external_id, description, visibility,
                         document_types, metadata_fields, tenant_id, policy_bindings)
                    VALUES ($1, $2, $3, $4, $5::jsonb, $6::jsonb, $7, $8::jsonb)
                    RETURNING {_SELECT_COLS}
                    """,
                    name,
                    new_id,
                    record.get("description", "") or "",
                    record.get("visibility", "private"),
                    json.dumps(record.get("document_types") or []),
                    json.dumps(record.get("metadata_fields") or []),
                    record.get("tenant_id"),
                    json.dumps(record.get("policy_bindings") or []),
                )
                break
            except asyncpg.UniqueViolationError as exc:
                # Distinguish the two unique constraints (name vs external_id).
                msg = str(exc).lower()
                if "em_collections_external_id_uq" in msg or "external_id" in msg:
                    if attempt == _ID_MAX_RETRIES - 1:
                        raise RuntimeError(
                            "could not allocate a unique EM-DS-XXXXXX id after retries"
                        ) from exc
                    continue
                raise ValueError(f"collection {name!r} already exists") from exc
    return _row_to_dict(row)


async def update(name: str, patch: dict[str, Any]) -> dict[str, Any]:
    pool = _get_pool()
    fields: list[str] = []
    values: list[Any] = []
    for k in ("description", "visibility"):
        if k in patch:
            fields.append(f"{k} = ${len(values) + 1}")
            values.append(patch[k])
    for k in ("document_types", "metadata_fields"):
        if k in patch:
            fields.append(f"{k} = ${len(values) + 1}::jsonb")
            values.append(json.dumps(patch[k] or []))
    if not fields:
        existing = await get(name)
        if existing is None:
            raise KeyError(name)
        return existing
    fields.append("updated_at = now()")
    values.append(name)
    sql = (
        f"UPDATE {_TABLE} SET {', '.join(fields)} WHERE name = ${len(values)} "
        f"RETURNING {_SELECT_COLS}"
    )
    async with pool.acquire() as conn:
        row = await conn.fetchrow(sql, *values)
    if row is None:
        raise KeyError(name)
    return _row_to_dict(row)


async def delete(name: str) -> bool:
    pool = _get_pool()
    async with pool.acquire() as conn:
        # Drop the per-app file records + collection profile alongside the row.
        await conn.execute(f"DELETE FROM {_FILES_TABLE} WHERE collection_name = $1", name)
        await conn.execute(f"DELETE FROM {_PROFILES_TABLE} WHERE collection_name = $1", name)
        res = await conn.execute(f"DELETE FROM {_TABLE} WHERE name = $1", name)
    try:
        return int(res.split()[-1]) > 0
    except (ValueError, IndexError):
        return False


# ── Per-app uploaded files ────────────────────────────────────────────
async def record_files(
    collection_name: str,
    app_id: str | None,
    files: list[tuple[str, int, str | None]],
    routing: dict[str, dict[str, Any]] | None = None,
    deferred: bool = False,
    *,
    draft_meta: dict[str, dict[str, Any]] | None = None,
) -> None:
    """Insert one row per uploaded file (``(filename, size_bytes, content_type)``).

    ``app_id`` is the NodeSet tag for this batch (NULL/None when untagged).

    ``routing`` optionally carries the store-routing decision per filename.
    ``draft_meta`` optional per-filename: ``{draft_uri, content_hash, pipeline_status}``.

    ``deferred=True`` (dataset-mode upload): record files WITHOUT a per-file
    decision — ``store_type`` is set to the ``pending`` sentinel.
    """
    if not files:
        return
    pool = _get_pool()
    routing = routing or {}
    draft_meta = draft_meta or {}
    rows = []
    for (fn, size, ctype) in files:
        info = routing.get(fn) or {}
        dmeta = draft_meta.get(fn) or {}
        if deferred:
            store_type = PENDING_STORE_TYPE
            classify_source = "deferred"
        else:
            store_type = normalize_store_type(info.get("store_type"))
            classify_source = info.get("classify_source")
        detail = dict(info.get("classify_detail") or {})
        if dmeta.get("text_preview") is not None:
            detail["policy_text_preview"] = dmeta.get("text_preview")
        if dmeta.get("extraction_status"):
            detail["policy_extraction_status"] = dmeta.get("extraction_status")
        rows.append((
            collection_name,
            app_id,
            fn,
            ctype,
            int(size or 0),
            info.get("docset_id"),
            store_type,
            classify_source,
            info.get("classify_confidence"),
            json.dumps(detail),
            dmeta.get("draft_uri"),
            dmeta.get("content_hash"),
            dmeta.get("pipeline_status") or "promoted",
        ))
    async with pool.acquire() as conn:
        await conn.executemany(
            f"""
            INSERT INTO {_FILES_TABLE}
                (collection_name, app_id, filename, content_type, size_bytes,
                 docset_id, store_type, classify_source, classify_confidence,
                 classify_detail, draft_uri, content_hash, pipeline_status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::jsonb, $11, $12, $13)
            ON CONFLICT (collection_name, filename) DO UPDATE SET
                app_id = EXCLUDED.app_id,
                content_type = EXCLUDED.content_type,
                size_bytes = EXCLUDED.size_bytes,
                store_type = EXCLUDED.store_type,
                classify_source = EXCLUDED.classify_source,
                classify_confidence = EXCLUDED.classify_confidence,
                classify_detail = EXCLUDED.classify_detail,
                draft_uri = EXCLUDED.draft_uri,
                content_hash = EXCLUDED.content_hash,
                pipeline_status = EXCLUDED.pipeline_status,
                -- docset_id is a STABLE per-document handle: keep the one assigned
                -- at first upload; never overwrite it (classifier re-runs at
                -- cognify would otherwise churn it) and only set it if still null.
                docset_id = COALESCE(em_files.docset_id, EXCLUDED.docset_id),
                uploaded_at = now()
            """,
            rows,
        )


async def set_file_pipeline_status(
    collection_name: str,
    filename: str,
    pipeline_status: str,
) -> None:
    pool = _get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"""
            UPDATE {_FILES_TABLE}
            SET pipeline_status = $3
            WHERE collection_name = $1 AND filename = $2
            """,
            collection_name,
            filename,
            pipeline_status,
        )


async def finalize_file_to_final_store(
    collection_name: str,
    filename: str,
    *,
    final_uri: str,
    content_hash: str | None = None,
) -> None:
    """Move file metadata from draft → final store (draft object deleted separately)."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"""
            UPDATE {_FILES_TABLE}
            SET final_uri = $3,
                draft_uri = NULL,
                pipeline_status = 'promoted',
                content_hash = COALESCE($4, content_hash)
            WHERE collection_name = $1 AND filename = $2
            """,
            collection_name,
            filename,
            final_uri,
            content_hash,
        )


async def list_files(
    collection_name: str, app_id: str | None = None
) -> list[dict[str, Any]]:
    """List uploaded files for a collection, optionally scoped to one app."""
    pool = _get_pool()
    params: list[Any] = [collection_name]
    where = "collection_name = $1"
    if app_id is not None:
        params.append(app_id)
        where += " AND app_id = $2"
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""
            SELECT id, collection_name, app_id, filename, content_type,
                   size_bytes, uploaded_at,
                   docset_id, store_type, classify_source, classify_confidence,
                   classify_detail, draft_uri, final_uri, content_hash, pipeline_status
            FROM {_FILES_TABLE}
            WHERE {where}
            ORDER BY uploaded_at DESC, id DESC
            """,
            *params,
        )
    out: list[dict[str, Any]] = []
    for r in rows:
        d = dict(r)
        d["uploaded_at"] = _utc_iso(d.get("uploaded_at"))
        detail = d.get("classify_detail")
        if isinstance(detail, str):
            try:
                d["classify_detail"] = json.loads(detail)
            except (ValueError, TypeError):
                d["classify_detail"] = {}
        elif detail is None:
            d["classify_detail"] = {}
        out.append(d)
    return out


async def get_file_store_types(collection_name: str) -> dict[str, str]:
    """Return ``{filename: store_type}`` for a collection.

    Used by the routed cognify to decide, per document, whether to build the
    entity graph or only embed. The latest row wins when a filename was
    re-uploaded.
    """
    pool = _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""
            SELECT DISTINCT ON (filename) filename, store_type
            FROM {_FILES_TABLE}
            WHERE collection_name = $1
            ORDER BY filename, uploaded_at DESC, id DESC
            """,
            collection_name,
        )
    out: dict[str, str] = {}
    for r in rows:
        raw = r["store_type"]
        # Preserve the ``pending`` sentinel (deferred dataset-mode files) so
        # callers can tell "not yet decided" from a real store type; everything
        # else is normalised to a valid store type.
        out[r["filename"]] = (
            PENDING_STORE_TYPE if raw == PENDING_STORE_TYPE
            else normalize_store_type(raw)
        )
    return out


async def set_file_store_type(
    collection_name: str, filename: str, store_type: str
) -> int:
    """Manually override the store_type for a file (UI override). Returns rows hit."""
    pool = _get_pool()
    st = normalize_store_type(store_type)
    async with pool.acquire() as conn:
        res = await conn.execute(
            f"""
            UPDATE {_FILES_TABLE}
            SET store_type = $3, classify_source = 'manual'
            WHERE collection_name = $1 AND filename = $2
            """,
            collection_name, filename, st,
        )
    try:
        return int(res.split()[-1])
    except (ValueError, IndexError):
        return 0


async def delete_file(collection_name: str, filename: str) -> int:
    """Delete a single file's bookkeeping row from em_files. Returns rows hit."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        res = await conn.execute(
            f"DELETE FROM {_FILES_TABLE} WHERE collection_name = $1 AND filename = $2",
            collection_name, filename,
        )
    try:
        return int(res.split()[-1])
    except (ValueError, IndexError):
        return 0


async def set_all_store_types(collection_name: str, store_type: str) -> int:
    """Stamp EVERY file in a collection with one store_type. Returns rows hit.

    Used by dataset-mode cognify after the majority vote: all files (sampled or
    not, including ``pending`` ones) get the single dataset decision so retrieval
    sees a homogeneous collection. ``classify_source`` is set to ``dataset``.
    """
    pool = _get_pool()
    st = normalize_store_type(store_type)
    async with pool.acquire() as conn:
        res = await conn.execute(
            f"""
            UPDATE {_FILES_TABLE}
            SET store_type = $2, classify_source = 'dataset'
            WHERE collection_name = $1
            """,
            collection_name, st,
        )
    try:
        return int(res.split()[-1])
    except (ValueError, IndexError):
        return 0


# ── Per-collection profile (ontology template + routing policy) ───────
async def get_collection_profile(collection_name: str) -> dict[str, Any] | None:
    """Return the collection profile row (without the ontology bytes) or None."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            SELECT collection_name, ontology_filename, ontology_format,
                   default_store_type, classifier_config,
                   (ontology_template IS NOT NULL) AS has_ontology,
                   octet_length(ontology_template) AS ontology_size,
                   created_at, updated_at
            FROM {_PROFILES_TABLE}
            WHERE collection_name = $1
            """,
            collection_name,
        )
    if row is None:
        return None
    d = dict(row)
    cfg = d.get("classifier_config")
    if isinstance(cfg, str):
        try:
            d["classifier_config"] = json.loads(cfg)
        except ValueError:
            d["classifier_config"] = {}
    elif cfg is None:
        d["classifier_config"] = {}
    d["created_at"] = _utc_iso(d.get("created_at"))
    d["updated_at"] = _utc_iso(d.get("updated_at"))
    return d


async def get_ontology_template(collection_name: str) -> tuple[bytes, str | None, str | None] | None:
    """Return ``(bytes, filename, format)`` for the attached ontology, or None."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            SELECT ontology_template, ontology_filename, ontology_format
            FROM {_PROFILES_TABLE}
            WHERE collection_name = $1
            """,
            collection_name,
        )
    if row is None or row["ontology_template"] is None:
        return None
    return bytes(row["ontology_template"]), row["ontology_filename"], row["ontology_format"]


async def upsert_collection_profile(
    collection_name: str,
    *,
    default_store_type: str | None = None,
    classifier_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create/patch the routing policy fields of a collection profile."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"""
            INSERT INTO {_PROFILES_TABLE} (collection_name) VALUES ($1)
            ON CONFLICT (collection_name) DO NOTHING
            """,
            collection_name,
        )
        sets: list[str] = []
        values: list[Any] = []
        if default_store_type is not None:
            sets.append(f"default_store_type = ${len(values) + 1}")
            values.append(normalize_store_type(default_store_type))
        if classifier_config is not None:
            sets.append(f"classifier_config = ${len(values) + 1}::jsonb")
            values.append(json.dumps(classifier_config))
        if sets:
            sets.append("updated_at = now()")
            values.append(collection_name)
            await conn.execute(
                f"UPDATE {_PROFILES_TABLE} SET {', '.join(sets)} "
                f"WHERE collection_name = ${len(values)}",
                *values,
            )
    return (await get_collection_profile(collection_name)) or {}


async def set_ontology_template(
    collection_name: str,
    data: bytes | None,
    *,
    filename: str | None = None,
    fmt: str | None = None,
) -> dict[str, Any]:
    """Attach (or, with ``data=None``, clear) the ontology template for a collection."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"""
            INSERT INTO {_PROFILES_TABLE}
                (collection_name, ontology_template, ontology_filename, ontology_format)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (collection_name) DO UPDATE SET
                ontology_template = EXCLUDED.ontology_template,
                ontology_filename = EXCLUDED.ontology_filename,
                ontology_format   = EXCLUDED.ontology_format,
                updated_at        = now()
            """,
            collection_name, data, filename, fmt,
        )
    return (await get_collection_profile(collection_name)) or {}


async def list_apps(collection_name: str) -> list[dict[str, Any]]:
    """Distinct app_ids for a collection with file counts (NULL -> '')."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""
            SELECT COALESCE(app_id, '') AS app_id, COUNT(*) AS count
            FROM {_FILES_TABLE}
            WHERE collection_name = $1
            GROUP BY COALESCE(app_id, '')
            ORDER BY count DESC, app_id
            """,
            collection_name,
        )
    return [{"app_id": r["app_id"], "count": int(r["count"])} for r in rows]


async def set_cognify_status(
    name: str,
    status: str,
    *,
    error: str | None = None,
    started: bool = False,
    finished: bool = False,
    stats: dict[str, Any] | None = None,
) -> None:
    """Update the cognify state machine for a collection.

    status: 'running' | 'succeeded' | 'failed'
    started=True  → set cognify_started_at = now()
    finished=True → set cognify_finished_at = now()
    stats         → cache the graph-derived stats snapshot (JSONB) so the
                    datasets list can serve them without re-reading the graph.
    """
    pool = _get_pool()
    sets = ["cognify_status = $1", "cognify_error = $2"]
    params: list[Any] = [status, error]
    if started:
        sets.append("cognify_started_at = now()")
        sets.append("cognify_finished_at = NULL")
    if finished:
        sets.append("cognify_finished_at = now()")
    if stats is not None:
        params.append(json.dumps(stats))
        sets.append(f"cognify_stats = ${len(params)}::jsonb")
    params.append(name)
    sql = f"UPDATE {_TABLE} SET {', '.join(sets)} WHERE name = ${len(params)}"
    async with pool.acquire() as conn:
        await conn.execute(sql, *params)


# ── Repo / codify ingest jobs ─────────────────────────────────────────
_JOB_SELECT_COLS = (
    "job_id, collection_name, job_type, source, status, message, error,"
    " counts, created_at, updated_at"
)


def _job_row_to_dict(row: asyncpg.Record) -> dict[str, Any]:
    d = dict(row)
    counts = d.get("counts")
    if isinstance(counts, str):
        try:
            d["counts"] = json.loads(counts)
        except ValueError:
            d["counts"] = {}
    elif counts is None:
        d["counts"] = {}
    d["created_at"] = _utc_iso(d.get("created_at"))
    d["updated_at"] = _utc_iso(d.get("updated_at"))
    return d


async def create_repo_job(
    job_id: str,
    collection_name: str,
    *,
    source: str | None = None,
    status: str = "queued",
    message: str = "",
    job_type: str = "repo",
) -> None:
    """Insert a new ingest job row (text ``repo`` or structural ``codify``)."""
    pool = _get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"""
            INSERT INTO {_JOBS_TABLE}
                (job_id, collection_name, job_type, source, status, message)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (job_id) DO UPDATE SET
                collection_name = EXCLUDED.collection_name,
                job_type        = EXCLUDED.job_type,
                source          = EXCLUDED.source,
                status          = EXCLUDED.status,
                message         = EXCLUDED.message,
                updated_at      = now()
            """,
            job_id, collection_name, job_type, source, status, message[:2000],
        )


async def update_repo_job(
    job_id: str,
    *,
    status: str | None = None,
    message: str | None = None,
    counts: dict[str, Any] | None = None,
    error: str | None = None,
) -> None:
    """Patch the mutable fields of an ingest job. Unset args are skipped."""
    pool = _get_pool()
    sets: list[str] = []
    values: list[Any] = []
    if status is not None:
        sets.append(f"status = ${len(values) + 1}")
        values.append(status)
    if message is not None:
        sets.append(f"message = ${len(values) + 1}")
        values.append(message[:2000])
    if counts is not None:
        sets.append(f"counts = ${len(values) + 1}::jsonb")
        values.append(json.dumps(counts))
    if error is not None:
        sets.append(f"error = ${len(values) + 1}")
        values.append(error[:2000])
    sets.append("updated_at = now()")
    values.append(job_id)
    sql = f"UPDATE {_JOBS_TABLE} SET {', '.join(sets)} WHERE job_id = ${len(values)}"
    async with pool.acquire() as conn:
        await conn.execute(sql, *values)


async def get_repo_job(job_id: str) -> dict[str, Any] | None:
    pool = _get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT {_JOB_SELECT_COLS} FROM {_JOBS_TABLE} WHERE job_id = $1",
            job_id,
        )
    return _job_row_to_dict(row) if row else None


async def list_repo_jobs(collection_name: str) -> list[dict[str, Any]]:
    pool = _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"SELECT {_JOB_SELECT_COLS} FROM {_JOBS_TABLE} "
            f"WHERE collection_name = $1 ORDER BY created_at DESC",
            collection_name,
        )
    return [_job_row_to_dict(r) for r in rows]
