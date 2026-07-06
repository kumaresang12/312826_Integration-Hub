# Common Policy Engine (CPE) — Architecture & Implementation Guide

Standalone governance rule service. It stores **policy templates** per tenant, **evaluates** inputs
against rules (PII, file-type, duplicate, relevance, staleness, trust), and **orchestrates** multi-phase
collection scans. It has no knowledge of Cognee internals — callers (like Cognee Enterprise Memory) send
inputs/context and receive structured violations + an aggregate action.

- **Base URL:** `http://localhost:8096` (`POLICY_HOST` / `POLICY_PORT`)
- **Stack:** FastAPI + asyncpg (PostgreSQL), Pydantic models, pure-Python rule engine
- **Postman collection:** [`CommonPolicyEngine.postman_collection.json`](./CommonPolicyEngine.postman_collection.json) + [`CommonPolicyEngine.postman_environment.json`](./CommonPolicyEngine.postman_environment.json)
- **Integration guide (with Enterprise Memory):** [`../../docs/EM_PolicyEngine_Architecture_Guide.md`](../../docs/EM_PolicyEngine_Architecture_Guide.md)

---

## Table of contents

1. [What it does](#1-what-it-does)
2. [Component architecture](#2-component-architecture)
3. [Data model & concepts](#3-data-model--concepts)
4. [Rule engine](#4-rule-engine)
5. [Seeded policy templates](#5-seeded-policy-templates)
6. [Action & aggregation model](#6-action--aggregation-model)
7. [`/v1/evaluate` vs `/v1/scan`](#7-v1evaluate-vs-v1scan)
8. [API reference](#8-api-reference)
9. [Persistence & tenant model](#9-persistence--tenant-model)
10. [Configuration](#10-configuration)
11. [Run locally](#11-run-locally)
12. [Extending the engine](#12-extending-the-engine)

---

## 1. What it does

```mermaid
flowchart LR
  Caller["Caller (EM / any module)"] -->|"POST /v1/evaluate"| EV[evaluate_request]
  Caller -->|"POST /v1/scan"| SC[run_scan]
  Caller -->|"GET/POST/PATCH /v1/policies"| PC[policy CRUD]

  SC --> EV
  EV --> REG["engine.registry\n(rule_type -> evaluator)"]
  REG --> RULES["engine.rules\n(+ pii_rules)"]
  EV --> AM[action_map]
  PC --> ST[(Postgres\nschema: policy\ntable: policy_templates)]
  EV --> ST
```

- **Policy CRUD** — manage reusable templates (`/v1/policies`).
- **Evaluate** — run a set of policies against inputs at one stage (`/v1/evaluate`).
- **Scan** — orchestrate a collection scan across raw + vector phases (`/v1/scan`).

The engine is **stateless per request** except for the template store; all decision inputs (file text,
scores, duplicate groups, trust, age) arrive in the request `inputs`/`context`.

---

## 2. Component architecture

| Module | Responsibility |
|---|---|
| `server/main.py` | App factory. Lifespan: `init_store()`, optional `seed_defaults()` (`POLICY_SEED_ON_STARTUP`). Registers CORS, `/health`, UI, and routers `policies` / `evaluate` / `scan`. Shutdown closes the DB pool. |
| `server/config.py` | Frozen `Settings` from env (dotenv): host/port/log, Postgres DSN/schema/pool, `seed_on_startup`. Exported as `settings`. |
| `server/models.py` | The API contract — stage/signal/action `Literal`s + every request/response Pydantic model. |
| `server/store.py` | asyncpg store. Schema `policy`, table `policy_templates` PK `(policy_id, tenant_id)`. Tenant + platform-`*` resolution. |
| `server/seed.py` | 8 default templates, upserted for tenant `*` and `em_tenant_1`. |
| `server/evaluate.py` | `evaluate_request()` — resolve templates, run evaluators, map violations, derive per-policy + aggregate actions. |
| `server/scan.py` | `run_scan()` — split bindings into raw vs vector phases, evaluate each, build `ScanResponse`. |
| `server/action_map.py` | `PolicyAction` → `EnforcementAction` mapping, `sync_enforcement`, aggregate resolution. |
| `server/engine/registry.py` | `rule_type` string → evaluator callable (`get_evaluator`). |
| `server/engine/rules.py` | The 8 built-in rule evaluators (`RuleViolation` → `PolicyViolationOut`). |
| `server/engine/pii_rules.py` | Regex PII recognizers: email, us_ssn, credit_card, phone, ip_address, aws_access_key. |
| `server/routers/policies.py` | `/v1/policies*` CRUD + seed. |
| `server/routers/evaluate.py` | `/v1/evaluate`. |
| `server/routers/scan.py` | `/v1/scan`. |

---

## 3. Data model & concepts

**Literals (`models.py`):**

```python
Stage             = Literal["upload", "ingestion", "retrieval", "generation"]
PolicyStatus      = Literal["passed", "violated", "error"]
EnforcementAction = Literal["allow", "alert", "block"]
AggregateAction   = Literal["allow", "alert", "block"]
SignalClass       = Literal["raw", "vector", "graph", "metadata"]
PolicyAction      = Literal["block", "alert", "flag_redact", "flag_notify", "log"]
TemplateLifecycle = Literal["active", "review"]
SeverityLevel     = Literal["critical", "high", "medium", "low"]
```

- **Stage** — lifecycle point a policy runs at.
- **Signal class** — what data the policy inspects. Drives raw-vs-vector phase routing in `/v1/scan`.
- **PolicyAction** — the template's governance intent (spreadsheet-style).
- **EnforcementAction / AggregateAction** — the runtime decision returned to the caller.
- **Lifecycle** — `active` (live) vs `review` (draft, not enforced by default listing).

**Policy template (`PolicyTemplateSummary`):**

```python
policy_id: str
tenant_id: str
stage: Stage
name: str
description: str = ""
version: str = "1.0.0"
severity_default: str = "medium"
enforcement: EnforcementConfig       # { on_violation: allow|alert|block }
rule_type: str
parameters: dict[str, Any] = {}
enabled: bool = True
signal_class: SignalClass = "raw"
policy_type: str = "Security"
action: PolicyAction = "alert"
lifecycle: TemplateLifecycle = "active"
```

---

## 4. Rule engine

Registered rule types (`engine/registry.py`):

| `rule_type` | Typical stage | Checks | Parameters (default) | Evidence | Severity bump (if default `medium`) |
|---|---|---|---|---|---|
| `restricted_document` | upload | filename contains a restricted substring | `patterns: []` | `{matched_pattern}` | → `high` |
| `banned_filetype` | upload | extension in banned list | `extensions: []` | `{extension}` | → `critical` |
| `allowed_filetypes` | upload / retrieval | extension **not** in allowlist | `extensions: []` | `{extension, allowed}` | → `critical` |
| `pii_scan` | upload / generation | regex PII in `text_preview` | `entities: []` (all), `min_hits: 1` | `{entities, count}` | → `critical` |
| `duplicate_content` | ingestion / generation | duplicate groups / semantic clusters in `context` | — | full group/cluster dict | (as-is) |
| `relevance_threshold` | retrieval | chunk `score < min_score` | `min_score: 0.72` | `{score, min_score}` | (as-is) |
| `stale_content` | ingestion | `age_days > stale_days` after cognify | `stale_days: 90` | `{age_days, stale_days}` | → `high` |
| `low_trust` | ingestion | `trust < min_trust` after cognify | `min_trust: 0` | `{trust, min_trust}` | (as-is) |

**Common behavior:**
- No violations → `status=passed`, `action=allow`.
- Unknown `rule_type` or evaluator exception → `status=error`, `action=allow`.
- `duplicate_content`, `stale_content`, `low_trust` need computed `context` (the caller supplies
  `duplicate_groups`/`semantic_clusters`, `age_days`, `trust`, and `cognify_status="succeeded"`).
- `relevance_threshold` reads `input.score` (or `context.chunk_scores[input_id]`).

**PII recognizers (`pii_rules.py`):** `email`, `us_ssn`, `credit_card`, `phone`, `ip_address`,
`aws_access_key`. `pii_scan` with empty `entities` scans all of them.

---

## 5. Seeded policy templates

Upserted on startup for tenants `*` and `em_tenant_1` (also via `POST /v1/policies/seed`):

| policy_id | stage | rule_type | parameters | action | signal_class | policy_type | enabled | severity |
|---|---|---|---|---|---|---|---|---|
| `pol_upload_allowed_types` | upload | `allowed_filetypes` | `extensions:[pdf,docx,txt,xlsx,csv,md]` | `block` | raw | Security | ✅ | critical |
| `pol_upload_pii` | upload | `pii_scan` | `entities:[email,us_ssn,credit_card,phone], min_hits:1` | `flag_redact` | raw | Data Governance | ✅ | critical |
| `pol_ingestion_duplicate` | ingestion | `duplicate_content` | `{}` | `block` | graph | Quality | ✅ | medium |
| `pol_ingestion_stale` | ingestion | `stale_content` | `stale_days:90` | `alert` | metadata | Operational | ✅ | high |
| `pol_retrieval_sensitivity` | retrieval | `allowed_filetypes` | `extensions:[]` | `block` | metadata | Access | ❌ | critical |
| `pol_retrieval_relevance` | retrieval | `relevance_threshold` | `min_score:0.72` | `log` | vector | Quality | ✅ | medium |
| `pol_generation_hallucination` | generation | `duplicate_content` | `{}` | `block` | vector | AI Response | ❌ | critical |
| `pol_generation_output_pii` | generation | `pii_scan` | `entities:[email,us_ssn,credit_card,phone]` | `flag_notify` | raw | Data Governance | ❌ | high (review) |

---

## 6. Action & aggregation model

**Template `PolicyAction` → runtime `EnforcementAction`** (`action_map.py`):

| PolicyAction | EnforcementAction |
|---|---|
| `block` | `block` |
| `alert` | `alert` |
| `flag_redact` | `alert` |
| `flag_notify` | `alert` |
| `log` | `allow` |

**Aggregate** across violated policies (`aggregate_from_enforcement`, ranking `allow<alert<block`):
1. any `block` → `block`
2. else any `alert` → `alert`
3. else `allow`

---

## 7. `/v1/evaluate` vs `/v1/scan`

- **`/v1/evaluate`** — single-stage, caller-supplied `inputs`. Low-level; use for retrieval filtering,
  ad-hoc upload checks, or when you already have the data.
- **`/v1/scan`** — collection-level orchestration. Splits `policy_bindings` into a **raw phase**
  (`signal_class=raw` OR `stage=upload`) and a **vector phase** (`signal_class∈{vector,graph,metadata}`
  OR `stage=ingestion`). If a `block`-action raw policy fires, `blocked=true` and the vector phase is
  skipped. The vector phase requires `context.cognify_status="succeeded"`; otherwise it returns
  `skipped_reason` and `needs_vector_pipeline=true`.

```mermaid
flowchart TD
  A[ScanRequest] --> B{enabled bindings?}
  B -- no --> Z[ScanResponse: skipped]
  B -- yes --> C{run_raw && raw policies?}
  C -- yes --> D[Phase RAW: stage=upload]
  D --> E{raw aggregate == block?}
  E -- yes --> F[blocked=true, stop]
  E -- no --> G
  C -- no --> G{run_vector && vector policies?}
  G -- yes --> H{cognify_status==succeeded?}
  H -- no --> I[phase skipped: needs_vector_pipeline]
  H -- yes --> J[Phase VECTOR: stage=ingestion]
  G -- no --> K[done]
  J --> K
  I --> K
  F --> K
```

---

## 8. API reference

Router prefixes registered in `main.py`: `policies`, `evaluate`, `scan`.

| Method | Path | Body | Response | Notes |
|---|---|---|---|---|
| GET | `/health` | — | `{status:'ok', service:'policy-engine'}` | Liveness |
| GET | `/v1/policies` | — (query `tenant_id`, `stage?`, `admin?`) | `PolicyListResponse` | Tenant rows + platform `*` |
| POST | `/v1/policies/seed` | — | `{seeded:int}` | Re-seed defaults |
| POST | `/v1/policies` | `PolicyCreateRequest` | `PolicyTemplateSummary` (201) | Create/upsert |
| GET | `/v1/policies/{policy_id}` | — (query `tenant_id`) | `PolicyTemplateSummary` | Includes disabled |
| PATCH | `/v1/policies/{policy_id}` | `PolicyPatchRequest` (query `tenant_id`) | `PolicyTemplateSummary` | Writes tenant override |
| POST | `/v1/evaluate` | `EvaluateRequest` | `EvaluateResponse` | Single-stage evaluation |
| POST | `/v1/scan` | `ScanRequest` | `ScanResponse` | Raw + vector orchestration |

### Key schemas

**`EvaluateRequest`** → `{ request_id?, tenant_id, stage, source_module, policy_ids[], resource{type,id,tenant_id?}, inputs[], context{} }`
**`EvaluateInput`** → `{ input_id, kind, filename?, content_type?, extension?, size_bytes?, text_preview?, score? }`
**`EvaluateResponse`** → `{ request_id, results[], aggregate_action }`
**`PolicyResultOut`** → `{ policy_id, status, action, policy_action, violations[] }`
**`PolicyViolationOut`** → `{ rule, severity, detail, document?, evidence{} }`

**`ScanRequest`** → `{ request_id?, tenant_id, collection, source_module, policy_bindings[], documents[], context{}, options{incremental,force,run_raw,run_vector} }`
**`ScanResponse`** → `{ request_id, blocked, needs_vector_pipeline, phases[], results[], aggregate_action, documents_scanned, documents_skipped, message }`
**`ScanPhaseResult`** → `{ phase(raw|vector), stage, policy_ids[], aggregate_action, results[], skipped_reason? }`

Full request/response examples: see the Postman collection in this folder. Live OpenAPI: `http://localhost:8096/docs`.

---

## 9. Persistence & tenant model

- **Postgres** via asyncpg. Schema `policy` (`POLICY_DB_SCHEMA`), table `policy_templates`,
  PK `(policy_id, tenant_id)`, partial index `(tenant_id, stage) WHERE enabled`.
- Columns: `policy_id, tenant_id, stage, name, description, version, severity_default,
  enforcement(JSONB), rule_type, parameters(JSONB), enabled, signal_class, policy_type, action,
  lifecycle, created_at, updated_at`.
- **Tenant resolution:** queries `tenant_id IN ($tenant, '*')`; tenant-specific row wins over platform
  default on `policy_id` collision.
- **`PATCH` always writes a tenant-specific override** — it never mutates the platform `*` row.
- **Evaluation** loads a tenant override if present, else the platform default; only `enabled`
  templates are evaluated.

### `policy_templates` — columns + sample rows

| Column | Type | Platform default (`*`) | Tenant override |
|---|---|---|---|
| `policy_id` (PK) | TEXT | `pol_retrieval_relevance` | `pol_retrieval_relevance` |
| `tenant_id` (PK) | TEXT | `*` | `em_tenant_1` |
| `stage` | TEXT | `retrieval` | `retrieval` |
| `name` | TEXT | `Relevance score threshold` | `Relevance score threshold` |
| `description` | TEXT | `Discard chunks below 0.72 cosine similarity` | (same) |
| `version` | TEXT | `1.0.0` | `1.0.0` |
| `severity_default` | TEXT | `medium` | `medium` |
| `enforcement` | JSONB | `{"on_violation":"allow"}` | `{"on_violation":"allow"}` |
| `rule_type` | TEXT | `relevance_threshold` | `relevance_threshold` |
| `parameters` | JSONB | `{"min_score":0.72}` | `{"min_score":0.50}` |
| `enabled` | BOOLEAN | `true` | `true` |
| `signal_class` | TEXT | `vector` | `vector` |
| `policy_type` | TEXT | `Quality` | `Quality` |
| `action` | TEXT | `log` | `log` |
| `lifecycle` | TEXT | `active` | `active` |
| `created_at` / `updated_at` | TIMESTAMPTZ | `2026-07-05T17:00:00Z` | `2026-07-05T18:20:00Z` |

```sql
-- Platform default (seeded for tenant '*') + a tenant override that lowers min_score.
INSERT INTO policy.policy_templates
  (policy_id, tenant_id, stage, name, description, rule_type, parameters,
   enforcement, action, signal_class, policy_type, severity_default, enabled, lifecycle)
VALUES
  ('pol_retrieval_relevance', '*', 'retrieval', 'Relevance score threshold',
   'Discard chunks below 0.72 cosine similarity', 'relevance_threshold',
   '{"min_score":0.72}'::jsonb, '{"on_violation":"allow"}'::jsonb,
   'log', 'vector', 'Quality', 'medium', true, 'active'),
  ('pol_retrieval_relevance', 'em_tenant_1', 'retrieval', 'Relevance score threshold',
   'Discard chunks below 0.72 cosine similarity', 'relevance_threshold',
   '{"min_score":0.50}'::jsonb, '{"on_violation":"allow"}'::jsonb,
   'log', 'vector', 'Quality', 'medium', true, 'active')
ON CONFLICT (policy_id, tenant_id) DO UPDATE SET
  parameters = EXCLUDED.parameters, updated_at = now();
```

> With both rows present, `em_tenant_1` sees `min_score=0.50` (its override wins); every other tenant
> falls back to the platform `*` default of `0.72`.

---

## 10. Configuration

`server/config.py` + `.env.example`:

| Var | Default | Meaning |
|---|---|---|
| `POLICY_HOST` | `0.0.0.0` | Bind host |
| `POLICY_PORT` | `8096` | Bind port |
| `POLICY_LOG_LEVEL` | `INFO` | Log level |
| `POLICY_DB_DSN` | `postgresql://postgres:postgres123@localhost:5432/cognee_db` | Postgres (shared with EM/upstream) |
| `POLICY_DB_SCHEMA` | `policy` | Dedicated schema |
| `POLICY_DB_POOL_MAX` | `10` | asyncpg pool size |
| `POLICY_DB_COMMAND_TIMEOUT` | `30` | Command timeout (s) |
| `POLICY_SEED_ON_STARTUP` | `true` | Seed defaults on boot |

---

## 11. Run locally

```powershell
cd Policy-Service
# ensure Postgres is up (shared cognee_db); then:
python start_server.py     # serves :8096, seeds defaults if enabled
```

Smoke test:

```powershell
$P = "http://localhost:8096"; $T = "em_tenant_1"
irm "$P/health"
irm "$P/v1/policies?tenant_id=$T"
# retrieval relevance example
$body = @{
  tenant_id=$T; stage="retrieval"; policy_ids=@("pol_retrieval_relevance")
  resource=@{ type="collection"; id="demo" }
  inputs=@(@{ input_id="chunk-0"; kind="chunk"; score=0.42 })
  context=@{ query="scope" }
} | ConvertTo-Json -Depth 6
irm "$P/v1/evaluate" -Method Post -ContentType application/json -Body $body
```

---

## 12. Extending the engine

1. **New rule:** add `eval_<rule>()` in `engine/rules.py` returning `list[RuleViolation]`
   (`rule`, `label`, `severity`, `detail`, `document`, `evidence`).
2. **Register:** add the key → callable in `engine/registry.py` `_REGISTRY`.
3. **Seed (optional):** add a template in `seed.py` (pick `stage`, `signal_class`, `action`, `parameters`).
4. **Context-driven rules:** if the rule needs computed signals (duplicates, trust, age), the caller must
   populate `context` before calling `/v1/evaluate` or `/v1/scan`.
5. **Change enforcement mapping:** edit `action_map.py` (`PolicyAction` → `EnforcementAction`).

---

*Derived from source under `Policy-Service/server/`. Keep in sync when rules, models, or routers change.*
