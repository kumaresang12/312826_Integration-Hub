# Cognee Enterprise Memory + Common Policy Engine — Architecture & Implementation Guide

> Crystal-clear reference for the two governed-memory services in the Integration Hub:
> **Cognee Enterprise Memory (EM)** and the **Common Policy Engine (CPE / Policy-Service)**,
> plus the upstream Cognee runtime they sit on top of.
>
> Companion API collections live in [`docs/api-collections/`](./api-collections/) (Postman v2.1 + environment).

---

## Table of contents

1. [System overview](#1-system-overview)
2. [Service topology & ports](#2-service-topology--ports)
3. [Core concepts & vocabulary](#3-core-concepts--vocabulary)
4. [Cognee Enterprise Memory (EM)](#4-cognee-enterprise-memory-em)
   - [Module map](#41-module-map)
   - [Persistence (Postgres + MinIO)](#42-persistence-postgres--minio)
   - [Upstream Cognee integration](#43-upstream-cognee-integration)
5. [Common Policy Engine (CPE)](#5-common-policy-engine-cpe)
   - [Module map](#51-module-map)
   - [Rule engine](#52-rule-engine)
   - [Seeded policy templates](#53-seeded-policy-templates)
   - [Action & aggregation model](#54-action--aggregation-model)
6. [End-to-end governed flows](#6-end-to-end-governed-flows)
   - [Upload → draft](#61-upload--draft)
   - [Policy scan (raw + temp cognify + ingestion)](#62-policy-scan-raw--temp-cognify--ingestion)
   - [Cognify gate + draft→final promotion](#63-cognify-gate--draftfinal-promotion)
   - [Search + retrieval-policy filtering](#64-search--retrieval-policy-filtering)
7. [Configuration reference](#7-configuration-reference)
8. [API reference (summary)](#8-api-reference-summary)
9. [Local run & smoke test](#9-local-run--smoke-test)
10. [Implementation playbook (extending the system)](#10-implementation-playbook-extending-the-system)
11. [Appendix A — Database design with sample values](#appendix-a--database-design-with-sample-values)

---

## 1. System overview

The Integration Hub adds an **enterprise governance layer** on top of the open-source Cognee
knowledge-graph/RAG engine. Instead of uploading documents straight into Cognee, files pass through
a **policy gate**:

- **Cognee Enterprise Memory (EM)** is the front door. It owns collections, uploads, the draft/final
  object stores, the cognify lifecycle, search, and alerts. It never enforces policy logic itself — it
  *delegates* every policy decision to the Policy Engine.
- **Common Policy Engine (CPE)** is a standalone rule service. It stores policy templates per tenant,
  evaluates inputs against rules (PII, file-type, duplicate, relevance, staleness, …), and returns
  structured violations + an aggregate action (`allow` / `alert` / `block`).
- **Upstream Cognee** is the unmodified engine that does the actual chunking, embedding (Milvus vectors),
  graph building (Memgraph), and search.

```mermaid
flowchart LR
  UI["EM Web UI / API clients"] -->|REST| EM

  subgraph Governance["Governance layer (this repo)"]
    EM["Cognee Enterprise Memory\n:8095"]
    CPE["Common Policy Engine\n:8096"]
    EM -->|"/v1/policies /v1/scan /v1/evaluate"| CPE
  end

  subgraph Storage["State"]
    PG[("Postgres\nschemas: em, policy,\n+ cognee upstream")]
    DRAFT[("MinIO: em-drafts")]
    FINAL[("MinIO: em-store-final")]
  end

  subgraph Engine["Upstream Cognee :8091"]
    COG["Cognee API"]
    MILVUS[("Milvus\nvectors :19530")]
    MEMGRAPH[("Memgraph\ngraph :7687")]
    COG --> MILVUS
    COG --> MEMGRAPH
  end

  EM --> PG
  CPE --> PG
  EM --> DRAFT
  EM --> FINAL
  EM -->|"add / cognify / search"| COG
```

**Golden rule of the design:** *nothing reaches the real (final) knowledge graph until every required
policy stage has been scanned and there are no open blocking alerts.*

---

## 2. Service topology & ports

| Service | Default URL | Bind env | Notes |
|---|---|---|---|
| Cognee Enterprise Memory (EM) | `http://localhost:8095` | `EM_HOST` / `EM_PORT` | Public API + UI (`/`) |
| Common Policy Engine (CPE) | `http://localhost:8096` | `POLICY_HOST` / `POLICY_PORT` | Policy CRUD + evaluate + scan |
| Upstream Cognee | `http://localhost:8091` | (cognee `.env`) | `COGNEE_UPSTREAM_URL` in EM |
| Postgres | `localhost:5432` | — | Shared DB `cognee_db`, separate schemas |
| MinIO (EM object store) | `http://localhost:9020` | `EM_DRAFT_MINIO_ENDPOINT` | Buckets `em-drafts`, `em-store-final` |
| Milvus (vectors) | `localhost:19530` | (cognee `.env`) | `VECTOR_DB_PROVIDER=milvus` |
| Memgraph (graph) | `bolt://localhost:7687` | (cognee `.env`) | `GRAPH_DATABASE_PROVIDER=memgraph` |

Interactive OpenAPI docs are served by each FastAPI app at `/docs` (EM: `http://localhost:8095/docs`,
CPE: `http://localhost:8096/docs`).

---

## 3. Core concepts & vocabulary

| Term | Meaning |
|---|---|
| **Collection** | A governed dataset. Public id `EM-DS-NNNNNN` (`collection_id`); internally maps to an upstream Cognee dataset `name`. |
| **Tenant** | Isolation boundary for policies (`EM_DEFAULT_TENANT_ID`, default `em_tenant_1`). CPE also has platform-default policies under tenant `*`. |
| **Policy template** | A reusable rule definition in CPE (stage + rule_type + parameters + action). |
| **Policy binding** | A policy template *attached* to a collection (snapshot stored in `em_collections.policy_bindings`). |
| **Stage** | Lifecycle point a policy runs at: `upload`, `ingestion`, `retrieval`, `generation`. |
| **Signal class** | What data a policy inspects: `raw` (bytes/text), `vector`, `graph`, `metadata`. Drives raw-vs-vector scan phase routing. |
| **Draft store** | MinIO bucket `em-drafts` — where uploaded bytes land *before* passing the gate. |
| **Final store** | MinIO bucket `em-store-final` — where bytes are promoted *after* passing the gate. |
| **Action** | Template governance action: `block`, `alert`, `flag_redact`, `flag_notify`, `log`. |
| **Enforcement / aggregate action** | Runtime decision: `allow`, `alert`, `block` (derived from the action). |
| **Blocking alert** | An open EM alert tagged `blocking` — cognify refuses to run while any exist. |

---

## 4. Cognee Enterprise Memory (EM)

FastAPI service (`Cognee-Enterprise-Memory/server`). Base path `/api/v1`. Serves the SPA UI at `/`.

### 4.1 Module map

| Module | Responsibility |
|---|---|
| `main.py` | App factory: registers routers, CORS, rate limiting, trace middleware; lifespan `init_store()` / `init_scan_store()` / `init_alerts_store()`; serves UI. |
| `config.py` | Frozen `Settings` dataclass from env (dotenv). Single source of truth for all EM config. Exported as `settings`. |
| `store.py` | Postgres collection registry (schema `em`): collections, files, profiles/ontology, repo/codify jobs. Assigns `EM-DS-NNNNNN`. Tracks cognify lifecycle + policy bindings. |
| `draft_store.py` | MinIO (s3fs) client for `em-drafts` / `em-store-final`. `put_draft`, `put_final`, `read_draft`, `delete_drafts`, `content_hash_bytes`. |
| `policy_pipeline.py` | Stage-1 orchestration: `store_drafts_only` (upload), `run_collection_scan` (raw + temp cognify + ingestion), `validate_cognify_policy_gate`, `cognify_with_policy_flow` (promotion). |
| `policy_client.py` | httpx client to CPE: `GET /v1/policies`, `POST /v1/evaluate`, `POST /v1/scan`. Pydantic models + binding helpers. |
| `retrieval_policy.py` | Post-search CPE evaluation: `apply_retrieval_policies` + `split_chunks_by_evaluation` (drops chunks failing `relevance_threshold`, returns them with `filtered_reason`). |
| `policy_scan/adapters.py` | Builds CPE ingestion context from upstream graph nodes + `/chunks/duplicates`; produces ingestion alert drafts. |
| `policy_scan/orchestrator.py` | Thin wrapper `run_collection_policy_scan` → `policy_pipeline.run_collection_scan`, filtered by requested stages. |
| `policy_scan/scan_mapper.py` | Maps CPE evaluate/scan results → EM `AlertCreate` drafts; identifies violated policy ids. |
| `policy_scan/store.py` | Postgres `em_policy_scan_runs` + `em_policy_scan_state` (per-file `stages_done`). |
| `alerts/*` | Alert store (`em_alerts` / `em_alert_events`), legacy ingest guard, CPE→alert mapper. `count_open_blocking_alerts_for_collection` powers the cognify gate. |
| `ingest/text_extraction.py` | `text_preview_for_scan()` — plain-text/Docling extraction so CPE can scan document content (PII etc). |
| `backends/cognee.py` | `CogneeBackend` — the upstream HTTP client (`get_upstream()`). |

### 4.2 Persistence (Postgres + MinIO)

**Postgres schema `em`** (`EM_DB_SCHEMA`, shares DB `cognee_db` with upstream + CPE):

| Table | Key columns |
|---|---|
| `em_collections` | `name` PK, `external_id` (`EM-DS-*`), `tenant_id`, `policy_bindings` JSONB, `visibility`, `document_types`, `cognify_status/started_at/finished_at/error` |
| `em_files` | `id`, `collection_name`, `app_id`, `filename`, `content_type`, `size_bytes`, `store_type`, `draft_uri`, `final_uri`, `content_hash`, `pipeline_status` (`draft`\|`raw_scanned`\|`promoted`) |
| `em_collection_profiles` | `collection_name` PK, `ontology_template` BYTEA, `default_store_type`, `classifier_config` JSONB |
| `em_repo_jobs` | `job_id` PK, `job_type` (`repo`\|`codify`), `status`, `counts` JSONB |
| `em_policy_scan_runs` | `run_id`, `collection_name`, `stages` JSONB, `status`, `summary` JSONB |
| `em_policy_scan_state` | PK `(collection_name, filename)`, `content_hash`, `stages_done` JSONB, `last_scan_run_id` |
| `em_alerts` / `em_alert_events` | Alert records + activity log (fingerprint dedup, SLA/lifecycle) |

**MinIO buckets:**

| Bucket | Env | Path convention | Lifecycle |
|---|---|---|---|
| `em-drafts` | `EM_DRAFT_MINIO_BUCKET` | `draft/{tenant}/{collection}/{file_id}/{filename}` | Written on upload; deleted on promotion |
| `em-store-final` | `EM_FINAL_MINIO_BUCKET` | `final/{tenant}/{collection}/{file_id}/{filename}` | Written on cognify promotion; source for final upstream re-add |

### 4.3 Upstream Cognee integration

`get_upstream()` → `CogneeBackend` (base `COGNEE_UPSTREAM_URL`, JWT auto-login). Endpoints used:

| EM method | Upstream path | Used by |
|---|---|---|
| `add_files()` | `POST /api/v1/add` | Upload (legacy), temp scan add, final re-add |
| `cognify()` | `POST /api/v1/cognify` | Final cognify |
| `cognify_routed()` | `POST /api/v1/cognify/routed` | Store-routing cognify, **temp scan cognify** |
| `search()` | `POST /api/v1/search` | Search router |
| `get_chunk_duplicates()` | `POST /api/v1/chunks/duplicates` | Ingestion-scan context |
| `delete_dataset()` | `DELETE /api/v1/datasets/{id}` | Delete, promotion wipe |
| `get_graph_html/json()` | `GET /api/v1/visualize` | Graph / metrics |

---

## 5. Common Policy Engine (CPE)

FastAPI service (`Policy-Service/server`). Base `http://localhost:8096`. Pure policy brain — no
knowledge of Cognee internals.

### 5.1 Module map

| Module | Responsibility |
|---|---|
| `main.py` | App factory: `init_store()`, optional `seed_defaults()` (`POLICY_SEED_ON_STARTUP`), routers `policies` / `evaluate` / `scan`, `/health`, UI. |
| `config.py` | Frozen `Settings` from env (host/port/log, Postgres DSN/schema/pool, `seed_on_startup`). |
| `models.py` | The API contract: stage/signal/action literals + all request/response Pydantic models. |
| `store.py` | asyncpg Postgres store, schema `policy`, table `policy_templates` PK `(policy_id, tenant_id)`. Tenant + platform-`*` resolution. |
| `seed.py` | 8 default policy templates, upserted for tenant `*` and `em_tenant_1`. |
| `evaluate.py` | `evaluate_request()` — resolve templates, run rule evaluators, map violations, derive per-policy + aggregate actions. |
| `scan.py` | `run_scan()` — split bindings into raw vs vector phases, evaluate each, produce `ScanResponse`. |
| `action_map.py` | `PolicyAction` → `EnforcementAction` mapping + aggregate resolution. |
| `engine/registry.py` | Maps `rule_type` string → evaluator callable. |
| `engine/rules.py` | The 8 built-in rule evaluators. |
| `engine/pii_rules.py` | Regex PII recognizers (email, us_ssn, credit_card, phone, ip_address, aws_access_key). |

### 5.2 Rule engine

Registered `rule_type` → evaluator (`engine/registry.py`):

| `rule_type` | Stage(s) | Checks | Parameters (default) | Evidence emitted |
|---|---|---|---|---|
| `restricted_document` | upload | filename contains a restricted substring | `patterns: []` | `{matched_pattern}` |
| `banned_filetype` | upload | extension in banned list | `extensions: []` | `{extension}` |
| `allowed_filetypes` | upload / retrieval | extension **not** in allowlist | `extensions: []` | `{extension, allowed}` |
| `pii_scan` | upload / generation | regex PII in `text_preview` | `entities: []` (all), `min_hits: 1` | `{entities, count}` |
| `duplicate_content` | ingestion / generation | pre-computed duplicate groups / semantic clusters in `context` | — | full group/cluster dict |
| `relevance_threshold` | retrieval | chunk score `< min_score` | `min_score: 0.72` | `{score, min_score}` |
| `stale_content` | ingestion | collection `age_days > stale_days` after cognify | `stale_days: 90` | `{age_days, stale_days}` |
| `low_trust` | ingestion | `trust < min_trust` after cognify | `min_trust: 0` | `{trust, min_trust}` |

Behavior: no violations → `status=passed, action=allow`. Unknown rule_type / evaluator error →
`status=error, action=allow`. Several rules bump severity to `high`/`critical` when the template
`severity_default` is `medium`.

### 5.3 Seeded policy templates

Seeded for tenants `*` and `em_tenant_1` on startup (or via `POST /v1/policies/seed`):

| policy_id | stage | rule_type | parameters | action | signal_class | enabled |
|---|---|---|---|---|---|---|
| `pol_upload_allowed_types` | upload | `allowed_filetypes` | `extensions: [pdf,docx,txt,xlsx,csv,md]` | `block` | raw | ✅ |
| `pol_upload_pii` | upload | `pii_scan` | `entities:[email,us_ssn,credit_card,phone], min_hits:1` | `flag_redact` | raw | ✅ |
| `pol_ingestion_duplicate` | ingestion | `duplicate_content` | `{}` | `block` | graph | ✅ |
| `pol_ingestion_stale` | ingestion | `stale_content` | `stale_days: 90` | `alert` | metadata | ✅ |
| `pol_retrieval_sensitivity` | retrieval | `allowed_filetypes` | `extensions: []` | `block` | metadata | ❌ |
| `pol_retrieval_relevance` | retrieval | `relevance_threshold` | `min_score: 0.72` | `log` | vector | ✅ |
| `pol_generation_hallucination` | generation | `duplicate_content` | `{}` | `block` | vector | ❌ |
| `pol_generation_output_pii` | generation | `pii_scan` | `entities:[email,us_ssn,credit_card,phone]` | `flag_notify` | raw | ❌ (review) |

### 5.4 Action & aggregation model

**Template action → runtime enforcement** (`action_map.py`):

| PolicyAction | EnforcementAction |
|---|---|
| `block` | `block` |
| `alert` | `alert` |
| `flag_redact` | `alert` |
| `flag_notify` | `alert` |
| `log` | `allow` |

**Aggregate** across all violated policies: any `block` → `block`; else any `alert` → `alert`; else `allow`.

**`/v1/scan` phase routing by signal class:**
- **Raw phase** — bindings with `signal_class == raw` OR `stage == upload`.
- **Vector phase** — bindings with `signal_class ∈ {vector, graph, metadata}` OR `stage == ingestion`. Requires `context.cognify_status == "succeeded"`, otherwise the phase is skipped with `needs_vector_pipeline`.

---

## 6. End-to-end governed flows

These flows are active when `EM_POLICY_ENGINE_ENABLED=true`, `EM_POLICY_SCAN_ENABLED=true`,
`EM_DRAFT_STORE_ENABLED=true` (the recommended production posture).

### 6.1 Upload → draft

```mermaid
sequenceDiagram
  participant C as Client
  participant EM as EM API
  participant MinIO as em-drafts
  participant PG as Postgres (em_files)
  C->>EM: POST /collections/{id}/files (multipart)
  EM->>MinIO: put_draft(bytes) → draft_uri
  EM->>EM: text_preview_for_scan(bytes)  (for later PII scan)
  EM->>PG: record_files(draft_uri, content_hash, pipeline_status="draft")
  EM-->>C: { draft:true, uploaded:[...], upstream:null }
```

No upstream add, no scan yet. Files simply sit in `em-drafts`, tracked in `em_files`.

### 6.2 Policy scan (raw + temp cognify + ingestion)

`POST /collections/{id}/policy-scan` → `run_collection_scan`. Runs **all stages implied by the attached
policies**, building temporary vectors/graph so ingestion-stage rules (duplicate/stale) have real data.

```mermaid
sequenceDiagram
  participant EM as EM policy_pipeline
  participant CPE as Policy Engine
  participant COG as Upstream Cognee
  Note over EM: build documents from em-drafts (bytes + text)
  EM->>CPE: POST /v1/scan (run_raw=true)  — upload-stage policies
  CPE-->>EM: raw phase results (PII, filetype…)
  EM->>EM: persist upload alerts; stages_done += "upload"
  alt vector/graph policies attached
    EM->>COG: add_files (temp dataset)
    EM->>COG: cognify_routed (temp build → Milvus/Memgraph)
    EM->>COG: get_chunk_duplicates + graph nodes  → ingestion context
    EM->>CPE: POST /v1/scan (run_vector=true, context=dups/entities)
    CPE-->>EM: vector phase results (duplicate_content…)
    EM->>EM: persist ingestion alerts; stages_done += "ingestion"
  end
  EM-->>EM: em_policy_scan_state updated per file
```

The temp upstream dataset stays until final cognify wipes it. Alerts land in `em_alerts`
(blocking ones tagged `blocking`).

### 6.3 Cognify gate + draft→final promotion

```mermaid
sequenceDiagram
  participant C as Client
  participant EM as EM API
  participant PG as scan_state / alerts
  participant MinIO as MinIO
  participant COG as Upstream Cognee
  C->>EM: POST /collections/{id}/cognify
  EM->>PG: validate_cognify_policy_gate
  alt missing required stages OR open blocking alerts
    EM-->>C: 409/422 "clear violations / run policy scan first"
  else gate passes
    EM-->>C: 202 { status:"running", poll:".../cognify/status" }
    EM->>COG: delete_dataset (wipe temp scan vectors/graph)
    EM->>MinIO: read em-drafts → put_final(em-store-final); delete_drafts
    EM->>COG: add_files (from final bytes)
    EM->>COG: cognify (real build)
    EM->>PG: finalize_file_to_final_store (pipeline_status="promoted")
    EM->>PG: set_cognify_status("succeeded")
  end
```

The gate (`validate_cognify_policy_gate`) requires: (1) every file has all required `stages_done`,
and (2) `count_open_blocking_alerts_for_collection == 0`.

### 6.4 Search + retrieval-policy filtering

```mermaid
sequenceDiagram
  participant C as Client
  participant EM as EM search
  participant COG as Upstream Cognee
  participant CPE as Policy Engine
  C->>EM: POST /collections/{id}/search { query, query_type, top_k, app_id?, session_id? }
  EM->>COG: POST /api/v1/search (resolve AUTO, session coercion, fallback)
  COG-->>EM: chunks[]
  EM->>CPE: POST /v1/evaluate (stage=retrieval, inputs=chunks w/ score)
  CPE-->>EM: violations (relevance_threshold …)
  EM->>EM: split_chunks_by_evaluation → kept + filtered(with reason)
  EM-->>C: { chunks, filtered_chunks, chunks_filtered, policy_evaluation }
```

Filtered chunks are returned (not silently dropped) with `filtered_reason.evidence = {score, min_score}`
so the UI can show *which* chunk was cut and why.

---

## 7. Configuration reference

### EM (`Cognee-Enterprise-Memory/.env`)

| Var | Default | Meaning |
|---|---|---|
| `EM_HOST` / `EM_PORT` | `0.0.0.0` / `8095` | Bind address |
| `EM_DB_DSN` | `postgresql://postgres:postgres123@localhost:5432/cognee_db` | Postgres |
| `EM_DB_SCHEMA` | `em` | EM schema |
| `COGNEE_UPSTREAM_URL` | `http://localhost:8091` | Upstream Cognee |
| **`EM_POLICY_ENGINE_ENABLED`** | `false` | Enable CPE integration (set `true`) |
| `POLICY_ENGINE_URL` | `http://localhost:8096` | CPE base URL |
| `EM_POLICY_ENGINE_FAIL_CLOSED` | `true` | Block on CPE outage |
| **`EM_POLICY_SCAN_ENABLED`** | `true` | Draft-first + gated-cognify flow |
| **`EM_DRAFT_STORE_ENABLED`** | `true` | Use MinIO draft/final stores |
| `EM_DRAFT_MINIO_ENDPOINT` | `http://localhost:9020` | MinIO endpoint |
| `EM_DRAFT_MINIO_BUCKET` | `em-drafts` | Draft bucket |
| `EM_FINAL_MINIO_BUCKET` | `em-store-final` | Final bucket |
| `EM_RETRIEVAL_POLICY_ENABLED` | `true` | Retrieval-time filtering |
| `EM_DEFAULT_TENANT_ID` | `em_tenant_1` | Fallback tenant |

### CPE (`Policy-Service/.env`)

| Var | Default | Meaning |
|---|---|---|
| `POLICY_HOST` / `POLICY_PORT` | `0.0.0.0` / `8096` | Bind address |
| `POLICY_DB_DSN` | `postgresql://postgres:postgres123@localhost:5432/cognee_db` | Postgres (shared) |
| `POLICY_DB_SCHEMA` | `policy` | CPE schema |
| `POLICY_SEED_ON_STARTUP` | `true` | Seed default templates on boot |

### Upstream Cognee (`cognee/.env`) — relevant to this repo

| Var | Value (Windows dev) | Meaning |
|---|---|---|
| `VECTOR_DB_PROVIDER` | `milvus` | Vector store (`http://localhost:19530`) |
| `VECTOR_DATASET_DATABASE_HANDLER` | `milvus` | Per-dataset handler |
| `GRAPH_DATABASE_PROVIDER` | `memgraph` | Graph store (`bolt://localhost:7687`) |
| `DATA_ROOT_DIRECTORY` | `C:\cognee-data\data` | **Local disk on Windows** (S3 DATA_ROOT triggers a NamedTemporaryFile lock → `PermissionError`). S3/MinIO is fine on Linux. |
| `STORAGE_BACKEND` | `local` | Windows dev; `s3` on Linux prod |

---

## 8. API reference (summary)

Full request/response examples are in the Postman collections. Summary below.

### EM — `http://localhost:8095/api/v1`

| Method | Path | Purpose |
|---|---|---|
| GET | `/policy-templates?tenant_id=` | List policies attachable to a collection |
| POST | `/collections` | Create collection (attach `policy_ids`) |
| GET | `/collections` | List collections |
| GET | `/collections/{id}` | Get collection |
| DELETE | `/collections/{id}` | Delete (optionally purge upstream) |
| GET | `/datasets` | Collections + stats/trust/health |
| POST | `/collections/{id}/files` | Upload → draft store |
| GET | `/collections/{id}/files` | List uploaded files |
| PATCH | `/collections/{id}/files/store-type` | Set `vector` vs `vector_graph` |
| **POST** | **`/collections/{id}/policy-scan`** | **Run raw + ingestion policy scan** |
| **POST** | **`/collections/{id}/cognify`** | **Gated cognify + draft→final promotion** |
| GET | `/collections/{id}/cognify/status` | Poll cognify |
| GET | `/collections/{id}/graph` | Graph subgraph JSON |
| **POST** | **`/collections/{id}/search`** | **Search + retrieval-policy filtering** |
| GET | `/collections/{id}/metrics`, `/metrics` | Quality/health metrics |
| GET/POST | `/alerts`, `/alerts/{uid}`, `/alerts/{uid}/{transition}` | Alert lifecycle |

### CPE — `http://localhost:8096`

| Method | Path | Purpose |
|---|---|---|
| GET | `/v1/policies?tenant_id=&stage=&admin=` | List templates (tenant + `*`) |
| POST | `/v1/policies` | Create/upsert template |
| GET | `/v1/policies/{policy_id}?tenant_id=` | Get one template |
| PATCH | `/v1/policies/{policy_id}?tenant_id=` | Update action/severity/status/params |
| POST | `/v1/policies/seed` | Re-seed defaults |
| **POST** | **`/v1/evaluate`** | **Evaluate inputs (upload/retrieval/generation)** |
| **POST** | **`/v1/scan`** | **Orchestrated raw + vector collection scan** |
| GET | `/health` | Liveness |

---

## 9. Local run & smoke test

```powershell
# 1. Infra (Postgres, MinIO, Milvus, Memgraph) — via cognee infra compose
cd Cognee-Service; .\start-cognee-infra.ps1

# 2. Upstream Cognee (:8091)
cd C:\Projects\Reinv.AI\cognee; .venv\Scripts\python.exe run_upstream_cognee.py  # or your launcher

# 3. Policy Engine (:8096)
cd Policy-Service; python start_server.py

# 4. Enterprise Memory (:8095)
cd Cognee-Enterprise-Memory; python -m server.main   # or your launcher
```

Smoke test (happy path):

```powershell
$EM = "http://localhost:8095/api/v1"; $T = "em_tenant_1"

# a. see attachable policies
irm "$EM/policy-templates?tenant_id=$T"

# b. create a collection with upload PII + ingestion duplicate policies
$body = @{ name="demo"; tenant_id=$T; policy_ids=@("pol_upload_pii","pol_ingestion_duplicate") } | ConvertTo-Json
$c = irm "$EM/collections" -Method Post -ContentType application/json -Body $body
$id = $c.id

# c. upload files (drafts)
curl.exe -F "files=@doc1.pdf" -F "files=@doc2.pdf" "$EM/collections/$id/files"

# d. run policy scan (raw + ingestion)
irm "$EM/collections/$id/policy-scan" -Method Post -ContentType application/json -Body '{}'

# e. review alerts, then cognify (gated)
irm "http://localhost:8095/api/v1/alerts?collection=demo"
irm "$EM/collections/$id/cognify" -Method Post

# f. search
irm "$EM/collections/$id/search" -Method Post -ContentType application/json -Body '{"query":"scope of work","query_type":"CHUNKS","top_k":10}'
```

---

## 10. Implementation playbook (extending the system)

### Add a new policy rule type
1. Implement `eval_<rule>()` in `Policy-Service/server/engine/rules.py` returning `list[RuleViolation]`
   (`rule`, `label`, `severity`, `detail`, `document`, `evidence`).
2. Register it in `engine/registry.py` `_REGISTRY`.
3. Add a seed template in `seed.py` (choose `stage`, `signal_class`, `action`).
4. If the rule needs computed data (like duplicates), populate `context` in EM
   (`policy_scan/adapters.py`) before calling `/v1/scan`.

### Add a new governed EM endpoint
1. Add the route in the relevant `server/routers/*.py` (prefix `/api/v1`).
2. If it mutates the knowledge graph, call `validate_cognify_policy_gate` first.
3. Persist state via `store.py`; never write directly to upstream without the gate.

### Change what blocks cognify
- Gate logic: `policy_pipeline.validate_cognify_policy_gate`.
- Blocking alerts: an alert is blocking when its `tags` contain `"blocking"`
  (`alerts/store.count_open_blocking_alerts_for_collection`). Control which CPE actions map to blocking
  alerts in `policy_scan/scan_mapper.py` / `alerts/policy_mapper.py`.

### Tune retrieval filtering
- Threshold lives on CPE policy `pol_retrieval_relevance` (`parameters.min_score`, default `0.72`).
  Lower it via `PATCH /v1/policies/pol_retrieval_relevance?tenant_id=em_tenant_1`
  with body `{"parameters": {"min_score": 0.5}}`.

---

## Appendix A — Database design with sample values

All tables live in PostgreSQL database `cognee_db`. EM (incl. the notification/alerts subsystem) uses
schema **`em`**; the Policy Engine uses schema **`policy`**; upstream Cognee owns its own tables.
The sample rows below all describe one coherent scenario: tenant `em_tenant_1`, collection
`testDuplicate` (`EM-DS-054736`) with two near-duplicate PDFs and an attached
`pol_ingestion_duplicate` policy that raised one blocking alert.

### A.1 EM core tables (schema `em`)

#### `em_collections` — one row per governed collection

| Column | Type | Sample |
|---|---|---|
| `name` (PK) | TEXT | `testDuplicate` |
| `external_id` (UQ) | TEXT | `EM-DS-054736` |
| `description` | TEXT | `Duplicate-detection demo` |
| `visibility` | TEXT | `private` |
| `document_types` | JSONB | `["pdf"]` |
| `metadata_fields` | JSONB | `[]` |
| `tenant_id` | TEXT | `em_tenant_1` |
| `policy_bindings` | JSONB | `[{"policy_id":"pol_ingestion_duplicate","stage":"ingestion","rule_type":"duplicate_content","signal_class":"graph","enabled":true}]` |
| `cognify_status` | TEXT | `blocked` |
| `cognify_started_at` | TIMESTAMPTZ | `null` |
| `cognify_finished_at` | TIMESTAMPTZ | `null` |
| `cognify_error` | TEXT | `null` |
| `created_at` / `updated_at` | TIMESTAMPTZ | `2026-07-05T17:05:11Z` |

```sql
INSERT INTO em.em_collections
  (name, external_id, description, visibility, document_types, metadata_fields,
   tenant_id, policy_bindings, cognify_status)
VALUES
  ('testDuplicate', 'EM-DS-054736', 'Duplicate-detection demo', 'private',
   '["pdf"]'::jsonb, '[]'::jsonb, 'em_tenant_1',
   '[{"policy_id":"pol_ingestion_duplicate","stage":"ingestion","rule_type":"duplicate_content","signal_class":"graph","enabled":true}]'::jsonb,
   NULL);
```

#### `em_files` — one row per uploaded file

| Column | Type | Sample row 1 | Sample row 2 |
|---|---|---|---|
| `id` (PK) | BIGSERIAL | `101` | `102` |
| `collection_name` | TEXT | `testDuplicate` | `testDuplicate` |
| `app_id` | TEXT | `null` | `null` |
| `filename` | TEXT | `onboarding_summary_v1.pdf` | `onboarding_summary_v2.pdf` |
| `content_type` | TEXT | `application/pdf` | `application/pdf` |
| `size_bytes` | BIGINT | `2194` | `2159` |
| `docset_id` | TEXT | `ds-9f2a…` | `ds-7b41…` |
| `store_type` | TEXT | `vector_graph` | `vector_graph` |
| `classify_source` | TEXT | `default` | `default` |
| `classify_confidence` | DOUBLE | `1.0` | `1.0` |
| `classify_detail` | JSONB | `{}` | `{}` |
| `draft_uri` | TEXT | `s3://em-drafts/draft/em_tenant_1/testDuplicate/6a1f…/onboarding_summary_v1.pdf` | `s3://em-drafts/draft/em_tenant_1/testDuplicate/8c22…/onboarding_summary_v2.pdf` |
| `final_uri` | TEXT | `null` (set on promotion) | `null` |
| `content_hash` | TEXT | `4d9a1c…` | `4d9a1c…` |
| `pipeline_status` | TEXT | `raw_scanned` | `raw_scanned` |
| `uploaded_at` | TIMESTAMPTZ | `2026-07-05T17:05:40Z` | `2026-07-05T17:05:41Z` |

> `pipeline_status` lifecycle: `draft` → `raw_scanned` → `promoted`. On promotion, `draft_uri` becomes
> `NULL` and `final_uri` is set (e.g. `s3://em-store-final/final/em_tenant_1/testDuplicate/…`).

#### `em_policy_scan_runs` — one row per scan invocation

| Column | Type | Sample |
|---|---|---|
| `run_id` (PK) | TEXT | `SCAN-004821` |
| `collection_name` | TEXT | `testDuplicate` |
| `stages` | JSONB | `["upload","ingestion"]` |
| `status` | TEXT | `succeeded` |
| `summary` | JSONB | `{"message":"ingestion: 1 policy violated","alerts_created":1,"stages":["ingestion"]}` |
| `started_at` | TIMESTAMPTZ | `2026-07-05T17:10:45Z` |
| `finished_at` | TIMESTAMPTZ | `2026-07-05T17:10:53Z` |

#### `em_policy_scan_state` — per-file stage progress (drives the cognify gate)

| Column | Type | Sample row 1 | Sample row 2 |
|---|---|---|---|
| `collection_name` (PK) | TEXT | `testDuplicate` | `testDuplicate` |
| `filename` (PK) | TEXT | `onboarding_summary_v1.pdf` | `onboarding_summary_v2.pdf` |
| `content_hash` | TEXT | `4d9a1c…` | `4d9a1c…` |
| `stages_done` | JSONB | `["upload","ingestion"]` | `["upload","ingestion"]` |
| `last_scan_run_id` | TEXT | `SCAN-004821` | `SCAN-004821` |
| `updated_at` | TIMESTAMPTZ | `2026-07-05T17:10:53Z` | `2026-07-05T17:10:53Z` |

#### `em_collection_profiles` — store-routing + ontology (one per collection)

| Column | Type | Sample |
|---|---|---|
| `collection_name` (PK) | TEXT | `testDuplicate` |
| `ontology_template` | BYTEA | `null` |
| `ontology_filename` | TEXT | `null` |
| `ontology_format` | TEXT | `null` |
| `default_store_type` | TEXT | `vector_graph` |
| `classifier_config` | JSONB | `{}` |

#### `em_repo_jobs` — repo/codify ingestion jobs (unused in this scenario)

| Column | Type | Sample |
|---|---|---|
| `job_id` (PK) | TEXT | `job-3f9c…` |
| `collection_name` | TEXT | `codeRepoDemo` |
| `job_type` | TEXT | `repo` \| `codify` |
| `source` | TEXT | `https://github.com/org/repo` |
| `status` | TEXT | `succeeded` |
| `message` | TEXT | `ingested 128 files` |
| `error` | TEXT | `null` |
| `counts` | JSONB | `{"files_seen":128,"files_parsed":126,"nodes":540,"edges":1180}` |

### A.2 Notification / Alerts tables (schema `em`)

The alerting (notification) subsystem lives in EM. `em_alerts` holds the alert records; `em_alert_events`
is the immutable activity/audit trail. An alert becomes **blocking** for cognify when its `tags` contain
`"blocking"`.

#### `em_alerts` — one row per deduplicated alert

| Column | Type | Sample |
|---|---|---|
| `uid` (PK) | TEXT | `AL-000317` |
| `fingerprint` (UQ) | TEXT | `dup:testDuplicate:onboarding_summary` |
| `correlation_id` | TEXT | `SCAN-004821` |
| `title` | TEXT | `Duplicate content detected in testDuplicate` |
| `type` | TEXT | `duplicate_content` |
| `sub_type` | TEXT | `semantic_duplicate` |
| `detector_rule` | TEXT | `pol_ingestion_duplicate` |
| `severity` | TEXT | `medium` |
| `priority` | TEXT | `p2` |
| `status` | TEXT | `open` |
| `stage` | TEXT | `opened` |
| `source_agent` | TEXT | `policy_scan` |
| `environment` | TEXT | `dev` |
| `region` | TEXT | `local` |
| `tenant` | TEXT | `em_tenant_1` |
| `collection` | TEXT | `testDuplicate` |
| `document` | TEXT | `onboarding_summary_v2.pdf` |
| `chunks` | INTEGER | `2` |
| `ai_summary` | TEXT | `Two near-identical onboarding summaries (sim≥0.90) were ingested…` |
| `customer_facing` | BOOLEAN | `false` |
| `blast_radius_queries` | INTEGER | `0` |
| `agents_affected` | INTEGER | `0` |
| `users_impacted` | INTEGER | `0` |
| `ack_sla_seconds` | INTEGER | `3600` |
| `resolve_sla_seconds` | INTEGER | `86400` |
| `key_signals` | JSONB | `[{"label":"Duplicate clusters","value":"1","trend":"up"},{"label":"Top similarity","value":"93%"}]` |
| `ownership` | JSONB | `{"owner_team":"data-governance","on_call":null}` |
| `rca` | JSONB | `{"summary":"Same content ingested under two filenames — content-hash dedup evaded."}` |
| `remediation` | JSONB | `{"steps":[{"id":"s1","text":"Remove onboarding_summary_v2.pdf","done":false}]}` |
| `related_alerts` | JSONB | `[]` |
| `tags` | JSONB | `["blocking","scan_run:SCAN-004821"]` |
| `occurrences` | INTEGER | `1` |
| `first_seen` / `last_seen` | TIMESTAMPTZ | `2026-07-05T17:10:52Z` |
| `acknowledged_at` / `acknowledged_by` | TIMESTAMPTZ / TEXT | `null` / `null` |
| `resolved_at` / `resolved_by` | TIMESTAMPTZ / TEXT | `null` / `null` |
| `created_at` / `updated_at` | TIMESTAMPTZ | `2026-07-05T17:10:52Z` |

```sql
INSERT INTO em.em_alerts
  (uid, fingerprint, correlation_id, title, type, sub_type, detector_rule,
   severity, status, stage, tenant, collection, document, chunks,
   key_signals, remediation, tags)
VALUES
  ('AL-000317', 'dup:testDuplicate:onboarding_summary', 'SCAN-004821',
   'Duplicate content detected in testDuplicate', 'duplicate_content',
   'semantic_duplicate', 'pol_ingestion_duplicate', 'medium', 'open', 'opened',
   'em_tenant_1', 'testDuplicate', 'onboarding_summary_v2.pdf', 2,
   '[{"label":"Duplicate clusters","value":"1","trend":"up"}]'::jsonb,
   '{"steps":[{"id":"s1","text":"Remove onboarding_summary_v2.pdf","done":false}]}'::jsonb,
   '["blocking","scan_run:SCAN-004821"]'::jsonb);
```

#### `em_alert_events` — activity/audit log (append-only, FK → `em_alerts.uid`)

| Column | Type | Sample row 1 | Sample row 2 |
|---|---|---|---|
| `id` (PK) | BIGSERIAL | `9001` | `9002` |
| `alert_uid` (FK) | TEXT | `AL-000317` | `AL-000317` |
| `ts` | TIMESTAMPTZ | `2026-07-05T17:10:52Z` | `2026-07-05T18:02:14Z` |
| `actor` | TEXT | `policy_scan` | `analyst@corp.com` |
| `actor_kind` | TEXT | `system` | `user` |
| `action` | TEXT | `created` | `acknowledged` |
| `message` | TEXT | `Alert raised by ingestion scan` | `Investigating duplicate` |
| `meta` | JSONB | `{"run_id":"SCAN-004821"}` | `{}` |

> **Cognify gate link:** because `AL-000317.tags` contains `"blocking"` and `status='open'`,
> `count_open_blocking_alerts_for_collection('testDuplicate') = 1`, so `POST …/cognify` returns
> **422** until the alert is resolved/dismissed (which appends an `em_alert_events` row and flips
> `status`).

### A.3 Policy Engine table (schema `policy`)

#### `policy_templates` — PK `(policy_id, tenant_id)`

| Column | Type | Platform default (`*`) | Tenant override |
|---|---|---|---|
| `policy_id` (PK) | TEXT | `pol_ingestion_duplicate` | `pol_ingestion_duplicate` |
| `tenant_id` (PK) | TEXT | `*` | `em_tenant_1` |
| `stage` | TEXT | `ingestion` | `ingestion` |
| `name` | TEXT | `Duplicate detection` | `Duplicate detection` |
| `description` | TEXT | `Flag duplicate documents/chunks` | `Flag duplicate documents/chunks` |
| `version` | TEXT | `1.0.0` | `1.0.0` |
| `severity_default` | TEXT | `medium` | `medium` |
| `enforcement` | JSONB | `{"on_violation":"block"}` | `{"on_violation":"block"}` |
| `rule_type` | TEXT | `duplicate_content` | `duplicate_content` |
| `parameters` | JSONB | `{}` | `{}` |
| `enabled` | BOOLEAN | `true` | `true` |
| `signal_class` | TEXT | `graph` | `graph` |
| `policy_type` | TEXT | `Quality` | `Quality` |
| `action` | TEXT | `block` | `block` |
| `lifecycle` | TEXT | `active` | `active` |
| `created_at` / `updated_at` | TIMESTAMPTZ | `2026-07-05T17:00:00Z` | `2026-07-05T17:00:00Z` |

```sql
INSERT INTO policy.policy_templates
  (policy_id, tenant_id, stage, name, rule_type, parameters, enforcement,
   action, signal_class, policy_type, severity_default, enabled, lifecycle)
VALUES
  ('pol_ingestion_duplicate', 'em_tenant_1', 'ingestion', 'Duplicate detection',
   'duplicate_content', '{}'::jsonb, '{"on_violation":"block"}'::jsonb,
   'block', 'graph', 'Quality', 'medium', true, 'active')
ON CONFLICT (policy_id, tenant_id) DO UPDATE SET updated_at = now();
```

> **Resolution rule:** `GET /v1/policies?tenant_id=em_tenant_1` returns tenant rows **plus** platform
> `*` rows; on a `policy_id` collision the tenant-specific row wins. A `PATCH` always writes/updates the
> tenant override — it never mutates the `*` row.

---

*Generated from source under `Cognee-Enterprise-Memory/server` and `Policy-Service/server`. Keep this
guide in sync when routers, rules, or the scan/cognify pipeline change.*
