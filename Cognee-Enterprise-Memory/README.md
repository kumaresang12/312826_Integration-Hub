# Cognee Enterprise Memory

A lightweight, self-contained service that lets users **create collections** (datasets with rich metadata), **upload documents**, **build a knowledge graph**, and **visualise it** — talking **directly** to upstream Cognee over HTTP. No SDK calls, no intermediate proxy hop.

```
┌──────────────────────────────────────────────┐
│  UI  (static index.html)                       │
│  tabs: Collections │ Knowledge Graph │ Traces  │
└───────────────────────┬────────────────────────┘
                        │  HTTP (JSON / multipart)
┌───────────────────────▼────────────────────────┐
│  FastAPI server  (:8095)                         │
│  - Postgres metadata store (schema "em")         │
│  - pluggable memory backend (registry)           │
│  - rate limit + concurrency cap middleware       │
│  - in-memory request/response trace buffer       │
└───────────────────────┬────────────────────────┘
                        │  HTTP + JWT (auto-registered service account)
┌───────────────────────▼────────────────────────┐
│  Upstream Cognee (:8091)                         │
│  /add  /cognify  /improve  /datasets             │
│  /visualize  /auth/*  /search                     │
│  /code/datapoints  ← structural-graph wrapper    │
│  /code/impact  /code/fix-plan  ← retrieval wrap   │
└──────────────────────────────────────────────────┘
```

The upstream `/api/v1/code/*` routes are thin **wrappers** that the
upstream launcher (`Cognee-Service/run_upstream_cognee.py`) mounts onto the
cognee app via `upstream_ext/code_router.py`. They are the **only** place the
structural code-graph + code-retrieval logic touches the cognee SDK —
siblings reach them over plain HTTP, so EM stays SDK-free. `/code/datapoints`
writes the structural graph; `/code/impact` + `/code/fix-plan` read it
(`upstream_ext/impact_analyzer.py` + `fix_planner.py`). Knowledge search
proxies straight to the native cognee `/api/v1/search`.

## Why this exists

`Cognee-Service` proxies upstream Cognee. For enterprise-memory use-cases we don't need that extra hop — we want our app to own the **collection metadata** (description, visibility, document types, metadata schema) **and** talk directly to upstream for the heavy lifting (ingestion, cognify, graph). The backend layer is **pluggable**: Cognee is the only adapter today, but the router/store/UI are vendor-agnostic so another graph-RAG backend can be dropped in with no changes outside `server/backends/`.

## Layout

```
Cognee-Enterprise-Memory/
├── README.md
├── requirements.txt
├── .env.example
├── start_server.py             # uvicorn entrypoint
├── server/
│   ├── __init__.py
│   ├── config.py               # env-driven settings (dataclass)
│   ├── main.py                 # FastAPI app, lifespan, middleware, static mount
│   ├── store.py                # Postgres registry of collection metadata (asyncpg)
│   ├── tracing.py              # in-memory request/response ring buffer
│   ├── rate_limit.py           # per-IP sliding window + global concurrency cap
│   ├── upstream.py             # back-compat shim → server/backends
│   ├── backends/
│   │   ├── __init__.py         # MemoryBackend ABC + registry + factory
│   │   └── cognee.py           # Cognee adapter (httpx, JWT, retries, graph extraction)
│   ├── code/                   # SDK-free code-repo ingestion helpers
│   │   ├── config.py           # repo-loader settings shim (→ server.config)
│   │   └── services/
│   │       ├── repo_loader.py          # git clone + source-file walk (GitPython)
│   │       ├── graph_builder.py        # symbol resolution → JSON nodes/edges
│   │       └── language_adapters/      # tree-sitter parsers (py/js/ts/java)
│   └── routers/
│       ├── __init__.py
│       ├── collections.py      # create/read/delete + upload + cognify + graph
│       ├── repos.py            # /repos — clone → upload source as TEXT (semantic)
│       ├── codify.py           # /codify — clone → tree-sitter → structural graph
│       ├── search.py           # /search — knowledge/document retrieval (proxy)
│       ├── code_search.py      # /impact + /fix-plan — code-graph retrieval (proxy)
│       └── traces.py           # read-only trace inspection
└── ui/
    └── index.html              # single-file three-tab UI (Collections / Graph / Traces)
```

## HTTP API

Collections are addressed by their **public id** (`EM-DS-NNNNNN`), returned as `id` on create/list. The human-readable `name` is still unique, but the routes key off the id.

| Method | Path | Purpose |
|---|---|---|
| `GET`    | `/health`                                              | liveness + upstream URL |
| `POST`   | `/api/v1/collections`                                  | **create collection** (metadata only) |
| `GET`    | `/api/v1/collections`                                  | **list collections** (joined with upstream status) |
| `GET`    | `/api/v1/datasets`                                      | list collections **enriched with live graph stats + trust/health** |
| `GET`    | `/api/v1/collections/{id}`                             | read one collection |
| `DELETE` | `/api/v1/collections/{id}`                             | delete local metadata (+ optionally purge upstream) |
| `POST`   | `/api/v1/collections/{id}/files`                       | upload one+ files (multipart, field `files`) → upstream `/add` |
| `POST`   | `/api/v1/collections/{id}/cognify`                     | **start** a knowledge-graph build (async, returns `202`) |
| `GET`    | `/api/v1/collections/{id}/cognify/status`              | poll cognify state machine |
| `GET`    | `/api/v1/collections/{id}/graph?max_nodes=N`           | **loadgraph** — JSON `{subgraph:{nodes,edges},…}` for the D3 viz |
| `GET`    | `/api/v1/collections/{id}/graph/html`                  | raw upstream visualize HTML (iframe fallback) |
| `POST`   | `/api/v1/collections/{id}/repos`                       | **ingest repo as text** — clone → upload source via `/add` (`202`) |
| `GET`    | `/api/v1/collections/{id}/repos/{job_id}`             | poll a repo (text) ingest job |
| `GET`    | `/api/v1/collections/{id}/repos`                      | list a collection's repo (text) jobs |
| `POST`   | `/api/v1/collections/{id}/codify`                     | **ingest repo as structural graph** — clone → tree-sitter → `/code/datapoints` (`202`) |
| `GET`    | `/api/v1/collections/{id}/codify/{job_id}`           | poll a codify (structural) job |
| `GET`    | `/api/v1/collections/{id}/codify`                    | list a collection's codify (structural) jobs |
| `POST`   | `/api/v1/collections/{id}/search`                     | **knowledge search** over the dataset (proxy to upstream `/search`) |
| `POST`   | `/api/v1/collections/{id}/impact`                     | **code impact** — reverse-edge traversal over the code graph |
| `POST`   | `/api/v1/collections/{id}/fix-plan`                   | **fix plan** — impact analysis + one LLM call (graph-evidenced) |
| `GET`    | `/api/v1/collections/{id}/metrics`                    | **per-collection metrics** — stats, quality index, trust, health, freshness |
| `GET`    | `/api/v1/metrics`                                      | metrics for **all** collections + aggregate `summary` block |
| `GET`    | `/api/v1/alerts/summary`                              | **alerts dashboard cards** + by-type/severity/status breakdowns |
| `GET`    | `/api/v1/alerts`                                       | **list alerts** (filters: type, severity, status, source, collection) |
| `POST`   | `/api/v1/alerts`                                       | **create / ingest** an alert (detectors + external systems; fingerprint dedup) |
| `GET`    | `/api/v1/alerts/{uid}`                                | full alert detail (RCA, remediation, SLA, lifecycle) |
| `POST`   | `/api/v1/alerts/{uid}/acknowledge` · `/resolve` · `/dismiss` · `/assign` | lifecycle transitions |
| `GET`/`POST` | `/api/v1/alerts/{uid}/activity`                  | activity log (list / add note) |
| `POST`   | `/api/v1/alerts/scan` · `/seed`                       | run detectors / seed demo data — see **[ALERTS.md](ALERTS.md)** |
| `GET`    | `/api/v1/_traces?limit=N`                              | recent request/response traces (newest first) |
| `DELETE` | `/api/v1/_traces`                                      | clear the trace buffer |

### Create-collection payload

```json
{
  "name": "retail_banking_kyc",
  "description": "KYC compliance rules, onboarding…",
  "visibility": "private",
  "document_types": ["mixed"],
  "metadata_fields": [
    { "key": "title", "required": true, "source": "system" },
    { "key": "policy_id", "required": false, "source": "tenant" }
  ]
}
```

`name` must be 1–80 chars of letters, digits, hyphen, or underscore. `visibility` is `private` | `public`; `metadata_fields[].source` is `system` | `tenant`.

### Delete query params

| Param | Default | Effect |
|---|---|---|
| `purge_upstream` | `true`  | also delete the upstream dataset (files, chunks, graph) |
| `wait_upstream`  | `false` | block until upstream delete finishes; otherwise it runs in the background |

### Cognify is asynchronous

`POST …/cognify` returns `202` immediately and runs the build in a background task. Poll `GET …/cognify/status` until `status` is `succeeded` or `failed`. Once `succeeded`, the status response also carries a `stats` block derived from the freshly-built graph (it's `null` while `running` or on `failed`):

```json
{ "id": "EM-DS-123456", "collection": "retail_banking_kyc",
  "status": "succeeded", "started_at": "…", "finished_at": "…", "error": null,
  "stats": { "documents": 3, "chunks": 42, "entities": 118, "edges": 205, "nodes": 163 } }
```

A second cognify while one is already `running` returns `409`. If `EM_RUN_IMPROVE_AFTER_COGNIFY=true` (default), an upstream `/improve` refinement pass runs after a successful cognify (non-fatal if it fails).

### Datasets view — stats, trust & health

`GET /api/v1/datasets` returns the same collections as `/collections` but **enriched** for the dashboard. For each cognified collection it derives, concurrently (bounded to 5 at a time), a `stats` block from the live upstream graph plus two heuristic signals:

- **`stats`** — `{documents, chunks, entities, edges, nodes}`. Documents are distinct `file_path`s across chunk/document node types; everything else counts as an entity. Failures degrade silently to zeros (stats are advisory, not authoritative).
- **`trust`** — a `0–100` score from cognify state + graph density (`entities / documents`). `0` unless cognify `succeeded` with at least one document.
- **`health`** — `active` (succeeded, has entities) · `review` (succeeded, no entities) · `pending` (not yet built) · `failed`.

These are heuristics meant for the UI; replace them with a real signal when one is available.

### Metrics API — per-collection analytics

`GET /api/v1/collections/{id}/metrics` returns a full, **live** metric bundle for one
collection; `GET /api/v1/metrics` returns the same per-collection objects for every
collection plus an aggregate `summary` (totals, averages, health & freshness breakdowns)
for dashboards. Everything is derived on-read from data the stack already has — the
upstream knowledge graph + the collection's local timestamps — so **nothing is persisted
and no external services are called**.

Per-collection shape:

```json
{
  "id": "EM-DS-123456", "name": "retail_banking_kyc",
  "health": "active", "trust": 88,
  "quality_index": { "score": 72.4, "components": { "extraction": 0.9, "connectivity": 0.6, "richness": 0.71 } },
  "stats": { "documents": 3, "chunks": 42, "entities": 118, "edges": 205, "nodes": 163 },
  "ratios": { "chunks_per_document": 14.0, "entities_per_document": 39.33, "edges_per_entity": 1.74, "graph_density": 1.26 },
  "freshness": { "bucket": "fresh", "age_days": 2.1, "last_built_at": "2026-06-16T…" },
  "build": { "status": "succeeded", "started_at": "…", "finished_at": "…", "duration_seconds": 41.2, "error": null }
}
```

Formulas (see `server/metrics.py`):

- **stats** — `documents` = distinct `file_path` across chunk/document nodes; `chunks`/`entities` = node counts by type; `edges`/`nodes` = list lengths.
- **quality_index** — `100 · (w₁·q_extract + w₂·q_connect + w₃·q_rich)` where `q_extract=min(1, chunks/(docs·C*))`, `q_connect=min(1, edges/(entities·K*))`, `q_rich=min(1, entities/(docs·E*))`. Targets `C*/K*/E*` and weights `w₁,w₂,w₃` are operator-tunable (see below).
- **trust** — `0` unless cognify `succeeded` with ≥1 doc; else `min(99, 70 + ⌊min(25, 1.5·entities/docs)⌋)` (parity with `/datasets`).
- **health** — `active`/`review`/`pending`/`failed` (same rules as `/datasets`).
- **freshness** — collection-level: bucket by age of the **last successful build** — `fresh ≤ FRESH_DAYS < aging ≤ AGING_DAYS < stale`; `unknown` if never cognified.

**Out of scope** (need external tooling / per-document timestamps, not provided here):
hallucination rate (LLM-judge eval), PII detections (PII scanner at ingest), and
per-document ingestion throughput. Freshness is therefore collection-level, not per-doc.

Tunables (env, with defaults):

| Setting | Default | Meaning |
|---|---|---|
| `EM_METRICS_FRESH_DAYS` | `30` | fresh/aging boundary (days) |
| `EM_METRICS_AGING_DAYS` | `90` | aging/stale boundary (days) |
| `EM_METRICS_TARGET_CHUNKS_PER_DOC` | `5.0` | `C*` — extraction saturation |
| `EM_METRICS_TARGET_EDGES_PER_ENTITY` | `1.5` | `K*` — connectivity saturation |
| `EM_METRICS_TARGET_ENTITIES_PER_DOC` | `10.0` | `E*` — richness saturation |
| `EM_METRICS_QUALITY_WEIGHTS` | `0.3,0.4,0.3` | weights (extraction, connectivity, richness); normalised at use |
| `EM_METRICS_MAX_CONCURRENCY` | `5` | bound on concurrent graph fetches for `/metrics` |

### Loadgraph response

Matches the shape the D3 UI consumes (and the existing `Cognee-CodeGraph` shape):

```json
{
  "subgraph": {
    "nodes": [{"id": "...", "label": "...", "type": "...", "file_path": "...", "description": "...", "role": "default"}],
    "edges": [{"source": "...", "target": "...", "type": "..."}]
  },
  "total_nodes_in_dataset": 123,
  "total_edges_in_dataset": 456
}
```

Internally `loadgraph` calls upstream `GET /api/v1/visualize?dataset_id=<uuid>` (an HTML page), extracts the embedded `nodes` / `links` JS arrays, normalises them, drops dangling edges, and returns the canonical JSON. `max_nodes` (1–5000, default 500) caps the result. Use `/graph/html` if extraction fails for a non-standard upstream build.

## Code ingestion — two SDK-free paths

EM can ingest a git repo into a collection's dataset two complementary
ways. Both clone the repo **in EM's own process** (GitPython, no SDK) and
write into the same owner-scoped dataset (`collection.name`), so code and
documents share one graph.

| Path | Endpoint | What it builds | How |
|---|---|---|---|
| **Text** (semantic) | `POST …/repos` | Entity/Summary graph (LLM-extracted, like documents) | walks source files and uploads them as **text** through the upstream `/add` (+ optional `/cognify`) proxy |
| **Structural** (precise) | `POST …/codify` | Files / classes / functions / imports / calls / inheritance / tests / API routes / config keys | **tree-sitter** parses each file, resolves symbols into JSON nodes/edges, and POSTs them to the upstream `/api/v1/code/datapoints` wrapper |

The structural path keeps EM **SDK-free**: EM emits plain JSON; the upstream
wrapper (`upstream_ext/code_router.py`) rebuilds typed cognee `DataPoint`s
and calls `add_data_points` (plus optional `summarize_code` when
`run_summaries=true`). Node IDs are deterministic `uuid5` values, so
re-ingesting a repo updates the same nodes instead of duplicating them.

Both endpoints return `202` + a `job_id`; poll `GET …/repos/{job_id}` or
`GET …/codify/{job_id}`. Request body (both): one of `github_url` /
`local_path` (+ optional `github_token`, `branch`, `languages`, `paths`,
`excludes`); `/repos` takes `run_cognify`, `/codify` takes `run_summaries`.

> The legacy `Cognee-CodeGraph` (`:8093`) service is a POC: its parsing now
> lives in EM (`server/code/`) and its SDK writes live in the upstream
> wrapper. Production runs **two servers only** — EM and upstream cognee.

## Retrieval — three SDK-free read paths

Once a collection is built, three synchronous (request/response, no jobs)
endpoints read it back. All stay **SDK-free** in EM: each proxies to the
upstream cognee server, which owns every SDK call.

| Path | Endpoint | What it returns | Backed by |
|---|---|---|---|
| **Knowledge search** | `POST …/search` | `chunks: [{text, score, metadata}]` | native cognee `/api/v1/search` |
| **Code impact** | `POST …/impact` | `seeds`, `impacted_files`, `subgraph` | `upstream_ext/impact_analyzer.py` |
| **Fix plan** | `POST …/fix-plan` | `plan{summary,steps,risks,test_strategy}`, `seeds`, `subgraph` | `impact_analyzer` + `fix_planner` (LLM) |

### Knowledge search

```json
POST /api/v1/collections/{id}/search
{ "query": "How does auth work?", "query_type": "GRAPH_COMPLETION", "top_k": 10 }
```

`query_type` is the upstream cognee retrieval mode: `GRAPH_COMPLETION` (LLM
answer grounded in the graph), `CHUNKS` (raw evidence), `RAG_COMPLETION`,
`INSIGHTS`, etc. The adapter normalises cognee's heterogeneous response
shapes (bare completion strings, `CHUNKS` dicts, and the 1.1 per-dataset
`search_result` envelope) into one flat `chunks` list. Completion modes call
the LLM upstream, so the proxy disables its per-call timeout.

### Code impact & fix-plan

Both run over a repo's **structural code graph** (build it first with
`/codify`). `target` selects the seed(s) — set at least one of `file`,
`symbol`, or `description` (resolution priority: exact `file`+`symbol` →
`file`-only → `description` via CodeSummary vector search):

```json
POST /api/v1/collections/{id}/impact
{ "target": { "file": "src/auth/login.py", "symbol": "verify_password" },
  "depth": 3, "max_nodes": 50 }
```

`/impact` walks `calls`/`imports`/`inherits`/… edges **in reverse** ("who
depends on me?"), bounded by `depth` (1–8) and `max_nodes` (5–200), and
returns the subgraph inline plus a per-file impacted breakdown. `/fix-plan`
adds an `intent` string and, after the same traversal, makes **one LLM call**
(via cognee's `LLMGateway` upstream) for a structured plan whose steps each
carry an `impact_edge_path` (the seed→file evidence chain). For `/fix-plan`,
`target` is **optional** — omit it to seed the traversal straight from
`intent` (free-text, matched via the `CodeSummary` index, so `/codify` must
have run with `run_summaries=true`).

Status mapping: `400` empty target (`/impact` only) · `404` dataset/graph
not found · `502` LLM/graph fetch failed.

## Alerts & governance

The alerts plane (`server/alerts/`) turns collection signals into a triagable
inbox: persisted alerts with severity, lifecycle, RCA / remediation / key
signals, and a per-collection **correlation id** (`em:collection:<name>`) that
links siblings into "related alerts" at read time. Alerts are persisted in
Postgres (`em.em_alerts`, same schema as collections), deduped by
**fingerprint**, and surfaced via `/api/v1/alerts*` and the dashboard cards.
Full design + ops detail lives in **[ALERTS.md](ALERTS.md)**.

### Two-phase detection

Signals fire at the **earliest** point they can be known — governance and PII
don't need the graph, so they run **at upload**, before content is chunked,
embedded and made retrievable:

| Phase | When | Module | Signals |
|---|---|---|---|
| **Ingest guard** | file **upload** | `alerts/ingest_guard.py` | `policy` (banned filetype / restricted filename) · `pii_flag` (raw text of text-like files) |
| **Detectors** | after **cognify** / on `/scan` | `alerts/detectors.py` | `stale_content` · `duplicate` (intra-doc, entity, cross-collection) · `pii_flag` (graph text) · `policy` (metrics + node metadata) |

Upload-phase enforcement is **config-driven** (no hard-coded route):
`off | alert | block | block_alert` per family — so a banned filetype can be
rejected at the door while PII is allowed-but-flagged, purely from `.env`.

### Pluggable, single-source engines

`pii_flag` and `policy` are backed by swappable engines that are the **single
source of truth** for both their core logic *and* how a finding renders as an
alert — the upload guard and the cognify detector are thin adapters that call
the same `build_alert(..., scope="upload"|"cognify")`:

| Family | Engine module | Today | Drop-in later (via env) |
|---|---|---|---|
| **PII** | `alerts/pii.py` | regex/heuristic scanner (email, SSN, credit card w/ Luhn, phone, IP, AWS key) | Presidio — `EM_ALERTS_PII_SCANNER` |
| **Policy** | `alerts/policy.py` | built-in rule engine (`restricted_document`, `banned_filetype`, `low_trust`) | external governance (e.g. OPA) — `EM_ALERTS_POLICY_ENGINE` |

`stale_content` and `duplicate` are self-contained (deterministic over the
metrics + graph JSON, no external dependency on the roadmap). All detectors
no-op when their feature flag is off, and one failing detector never breaks the
scan. See `.env.example` for every `EM_ALERTS_*` / `EM_METRICS_*` key; key flags:

| Variable | Default | Purpose |
|---|---|---|
| `EM_ALERTS_ENABLED` | `true` | master switch for the alerts plane |
| `EM_ALERTS_SCAN_ON_UPLOAD` | `true` | run the ingest guard at file upload |
| `EM_ALERTS_UPLOAD_POLICY_ACTION` | `block_alert` | upload policy enforcement (`off`/`alert`/`block`/`block_alert`) |
| `EM_ALERTS_UPLOAD_PII_ACTION` | `alert` | upload PII enforcement |
| `EM_ALERTS_PII_ENABLED` / `EM_ALERTS_PII_SCANNER` | `true` / `regex` | PII detector + scanner backend |
| `EM_ALERTS_POLICY_ENABLED` / `EM_ALERTS_POLICY_ENGINE` | `true` / `rules` | policy detector + engine backend |

## How upstream auth works

We talk to upstream as a **service-account user**. On the first call, the Cognee adapter:

1. tries `POST /api/v1/auth/login` (form-encoded)
2. on failure, registers via `POST /api/v1/auth/register`, then logs in again
3. caches the JWT for the process lifetime, refreshing once on a `401`

Configure credentials via `COGNEE_UPSTREAM_AUTH_EMAIL` / `COGNEE_UPSTREAM_AUTH_PASSWORD` (`.env`). The email must contain a dot and cannot end in `.local`/`.localhost`/`.test`/`.invalid`. A legacy static `COGNEE_UPSTREAM_TOKEN` can be supplied instead, in which case the JWT dance is skipped.

Transient upstream failures (`408/502/503/504` or transport errors) are retried with exponential backoff + jitter (`COGNEE_UPSTREAM_RETRY_*`).

## Storage

Collection metadata lives in **Postgres**, in a dedicated schema (default `em`) inside the **same database as upstream Cognee** (`cognee_db`) — same DB family, same ops/backup story, no collision with Cognee's tables or migrations. The schema (`em.em_collections`) is created/repaired on startup by `init_store()`.

- The Postgres registry is the source of truth for **collection metadata** (id, name, description, visibility, doc types, metadata schema, cognify state).
- Upstream Cognee tracks the **dataset payload** (files, chunks, graph) and is materialised lazily on the first `/files` upload.
- List/read responses **join** local metadata with the live upstream dataset list, surfacing `upstream_status` (`registered` once the dataset exists upstream, else `pending`).

## Operational hardening

- **Rate limiting** (`rate_limit.py`): per-IP sliding 60s window + a global in-flight concurrency cap. Breaches get a generic `429` with `Retry-After`. Health/UI/static/trace endpoints bypass it. Toggle with `EM_RATE_LIMIT_ENABLED`.
- **Tracing** (`tracing.py`): an in-memory ring buffer (last 200) records both incoming requests and outgoing upstream calls, with bodies truncated and multipart uploads summarised (not stored). Surfaced in the UI **Traces** tab and at `/api/v1/_traces`.

## Running

```powershell
# from this folder
pip install -r requirements.txt
Copy-Item .env.example .env       # then edit upstream URL/creds + DB DSN
python start_server.py
```

Requires a reachable Postgres (the `EM_DB_DSN` target) and a running upstream Cognee (`COGNEE_UPSTREAM_URL`). Open `http://localhost:8095/`:

- **Collections** — create a collection, upload files, kick off cognify.
- **Knowledge Graph** — pick a cognified collection and visualise it.
- **Traces** — inspect recent request/response pairs for debugging.

Interactive API docs are at `http://localhost:8095/docs`.

## Configuration

All settings are env-driven (loaded from `.env` if present) — see `.env.example` for the full list and `server/config.py` for defaults. Highlights:

| Variable | Default | Purpose |
|---|---|---|
| `EM_HOST` / `EM_PORT` | `0.0.0.0` / `8095` | bind address for this service |
| `EM_MEMORY_BACKEND` | `cognee` | which backend adapter to load |
| `EM_DB_DSN` | `postgresql://postgres:…@localhost:5432/cognee_db` | metadata Postgres |
| `EM_DB_SCHEMA` | `em` | dedicated schema for our tables |
| `COGNEE_UPSTREAM_URL` | `http://localhost:8091` | upstream Cognee base URL |
| `COGNEE_UPSTREAM_AUTH_EMAIL` / `_PASSWORD` | service-account creds | auto-registered on first use |
| `EM_RUN_IMPROVE_AFTER_COGNIFY` | `true` | run `/improve` after a successful cognify |
| `EM_RATE_LIMIT_ENABLED` | `true` | enable per-IP + concurrency limiting |
| `COGNEE_UPSTREAM_RETRY_ATTEMPTS` | `3` | retries for transient upstream errors |
| `COGNEE_UPSTREAM_CODE_DATAPOINTS_PATH` | `/api/v1/code/datapoints` | upstream structural-graph wrapper endpoint |
| `COGNEE_UPSTREAM_SEARCH_PATH` | `/api/v1/search` | upstream knowledge-search endpoint (`/search`) |
| `COGNEE_UPSTREAM_CODE_IMPACT_PATH` | `/api/v1/code/impact` | upstream code-impact wrapper endpoint |
| `COGNEE_UPSTREAM_CODE_FIX_PLAN_PATH` | `/api/v1/code/fix-plan` | upstream fix-plan wrapper endpoint |
| `EM_CODE_DEFAULT_LANGUAGES` | `py,js,jsx,ts,tsx,java` | file-extension allow-list for `/repos` + `/codify` |
| `EM_CODE_MAX_FILES` / `EM_CODE_MAX_FILE_BYTES` | `5000` / `204800` | clone-walk caps |
| `EM_CODE_WRITE_BATCH_SIZE` | `500` | nodes/edges per upstream `add_data_points` batch (`/codify`) |

## Adding another backend

The router only ever talks to a `MemoryBackend` (`server/backends/__init__.py`). To add one (e.g. LightRAG, GraphRAG, your own service):

1. Create `server/backends/mything.py` with a class subclassing `MemoryBackend` and implementing every abstract method (`list_datasets`, `delete_dataset`, `add_files`, `cognify`, `get_graph_json`). The retrieval + structural methods are optional and default to `501`: `search` (powers `/search`), `code_impact` / `code_fix_plan` (power `/impact` + `/fix-plan`), `add_data_points` (powers `/codify`), plus `improve` / `get_graph_html`.
2. Register it in the `_REGISTRY` dict in `server/backends/__init__.py`.
3. Set `EM_MEMORY_BACKEND=mything` in `.env`.

No router, store, or UI changes required.

## Notes

- The graph viz is canvas-2D + D3 v7 force layout (Barnes-Hut θ=0.9) — comfortably handles a few hundred nodes at 60 fps. Sidebar filters: node type, edge type, min degree, hide isolated, labels-only.
- Multi-worker (`EM_UVICORN_WORKERS > 1`) is **not** safe today: the upstream JWT cache and the in-memory rate-limit/trace state are per-process. The Postgres store itself is multi-worker safe (asyncpg pool + UNIQUE constraints); share the JWT and limiter state (e.g. via Redis) before scaling out.
