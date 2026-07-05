# Common Policy Engine API

Version **1.0** — module-agnostic contract for policy template discovery and execution.

Consumers: Enterprise Memory (Phase 1), Integration Hub, Canvas (future).

Base URL (local): `http://localhost:8096`

---

## Stages

| Stage | Description |
|-------|-------------|
| `upload` | Pre-ingest file upload (EM ingest guard) |
| `ingestion` | Post-cognify / pipeline (EM PolicyDetector) |
| `retrieval` | Search-time governance (future) |
| `generation` | LLM output governance (future) |

---

## List policies

```http
GET /v1/policies?tenant_id=em_tenant_1&stage=upload
```

| Query | Required | Description |
|-------|----------|-------------|
| `tenant_id` | yes | EM tenant registry id |
| `stage` | no | Filter to one stage; omit for all stages |

**Response** (`PolicyListResponse`):

```json
{
  "tenant_id": "em_tenant_1",
  "stage": "upload",
  "policies": [
    {
      "policy_id": "pol_upload_banned_ext",
      "tenant_id": "em_tenant_1",
      "stage": "upload",
      "name": "Banned file extensions",
      "description": "Block executable and archive uploads",
      "version": "1.0.0",
      "severity_default": "critical",
      "enforcement": { "on_violation": "block" },
      "rule_type": "banned_filetype",
      "parameters": { "extensions": ["exe", "zip"] },
      "enabled": true
    }
  ],
  "by_stage": {
    "upload": [ "..."]
  }
}
```

Platform defaults (`tenant_id=*`) are merged; tenant-specific rows override the same `policy_id`.

---

## Get policy

```http
GET /v1/policies/{policy_id}?tenant_id=em_tenant_1
```

---

## Create / upsert policy (admin)

```http
POST /v1/policies
Content-Type: application/json
```

Body: `PolicyCreateRequest` (same fields as summary above).

---

## Execute policies

```http
POST /v1/evaluate
Content-Type: application/json
```

**Request** (`EvaluateRequest`):

```json
{
  "request_id": "optional-uuid",
  "tenant_id": "em_tenant_1",
  "stage": "upload",
  "source_module": "enterprise_memory",
  "policy_ids": ["pol_upload_banned_ext", "pol_upload_restricted_name"],
  "resource": {
    "type": "collection",
    "id": "finance-rfp",
    "tenant_id": "em_tenant_1"
  },
  "inputs": [
    {
      "input_id": "file-1",
      "kind": "file",
      "filename": "confidential_plan.pdf",
      "content_type": "application/pdf",
      "extension": "pdf",
      "size_bytes": 102400,
      "text_preview": null
    }
  ],
  "context": {
    "app_id": "HDFC",
    "collection_name": "finance-rfp"
  }
}
```

- `policy_ids` — explicit list to run; empty = all enabled templates for `tenant_id` + `stage`.
- CPE **never** writes alerts; it returns structured decisions only.
- `inputs[]` supports batch evaluation (one upload request).

**Response** (`EvaluateResponse`):

```json
{
  "request_id": "uuid",
  "results": [
    {
      "policy_id": "pol_upload_restricted_name",
      "status": "violated",
      "action": "block",
      "violations": [
        {
          "rule": "restricted_document",
          "severity": "high",
          "detail": "Filename contains restricted token 'confidential'",
          "document": "confidential_plan.pdf",
          "evidence": { "matched_pattern": "confidential" }
        }
      ]
    }
  ],
  "aggregate_action": "block"
}
```

| Field | Values |
|-------|--------|
| `status` | `passed`, `violated`, `error` |
| `action` | `allow`, `alert`, `block` (from template `enforcement.on_violation`) |
| `aggregate_action` | Worst case across violated policies: `block` > `alert` > `allow` |

---

## Health

```http
GET /health
```

```json
{ "status": "ok", "service": "policy-engine" }
```

---

## Stage-1 collection scan (orchestrated in Policy Engine)

```http
POST /v1/scan
Content-Type: application/json

{
  "tenant_id": "em_tenant_1",
  "collection": "my_collection",
  "policy_bindings": [
    {
      "policy_id": "pol_upload_pii",
      "stage": "upload",
      "rule_type": "pii_scan",
      "signal_class": "raw",
      "enabled": true
    },
    {
      "policy_id": "pol_ingestion_duplicate",
      "stage": "ingestion",
      "rule_type": "duplicate_content",
      "signal_class": "graph",
      "enabled": true
    }
  ],
  "documents": [
    {
      "input_id": "f-0",
      "filename": "notes.txt",
      "extension": "txt",
      "size_bytes": 1200,
      "text_preview": "...",
      "content_hash": "abc123",
      "draft_uri": "s3://em-drafts/draft/em_tenant_1/my_collection/…/notes.txt"
    }
  ],
  "context": {
    "cognify_status": "succeeded",
    "duplicate_groups": [],
    "age_days": 3
  },
  "options": {
    "run_raw": true,
    "run_vector": true,
    "incremental": true
  }
}
```

**Phases:**

| Phase | Signal | CPE stage | When |
|-------|--------|-----------|------|
| `raw` | `raw` / upload policies | `upload` | Draft store — before/at upload, no vectors |
| `vector` | `vector` / `graph` / `metadata` | `ingestion` | After Cognify (embeddings/graph exist) |

Response includes `phases[]`, `blocked`, `needs_vector_pipeline`, `message`.

---

## EM integration (Stage 1)

```
Upload → MinIO draft (raw) → CPE POST /v1/scan (raw phase) → promote upstream
      → Cognify (vector pipeline) → CPE POST /v1/scan (vector phase) → em_alerts
```

1. **Collection create** — user attaches policies → `policy_bindings` snapshot.
2. **Upload** — EM writes to draft store, calls **CPE `/v1/scan`** (raw only), blocks or promotes to upstream.
3. **Cognify** — vector pipeline; EM auto-runs CPE vector phase when `EM_POLICY_SCAN_AFTER_COGNIFY=true`.
4. **Policy scan / re-run** — `POST /api/v1/collections/{id}/policy-scan` → EM assembles docs + context → **CPE `/v1/scan`** → `em_alerts`.

### EM policy templates (create UI)

```http
GET /api/v1/policy-templates?tenant_id=em_tenant_1
```

### EM policy scan (re-run)

```http
POST /api/v1/collections/{collection_id}/policy-scan
Content-Type: application/json

{ "incremental": true, "force": false }
```

Requires `EM_POLICY_ENGINE_ENABLED=true` and `EM_POLICY_SCAN_ENABLED=true`.

Environment:

| Variable | Default | Role |
|----------|---------|------|
| `POLICY_ENGINE_URL` | — | CPE base URL |
| `EM_POLICY_ENGINE_ENABLED` | `false` | Stage-1 pipeline via CPE |
| `EM_POLICY_SCAN_ENABLED` | `true` | Policy scan API |
| `EM_POLICY_SCAN_AFTER_COGNIFY` | `true` | Auto vector scan after Cognify |
| `EM_DRAFT_STORE_ENABLED` | `true` | MinIO draft store for raw docs |
| `EM_DRAFT_MINIO_ENDPOINT` | `http://localhost:9020` | MinIO API |
| `EM_DRAFT_MINIO_BUCKET` | `em-drafts` | Draft bucket |
