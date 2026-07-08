# Unify Alerts into the Common Policy Engine Framework

Status: Approved plan (implementation pending). Integration Hub - Cognee Enterprise Memory (EM) + Common Policy Engine (CPE).

Confirmed decisions:
- Alert INSTANCES stay in EM (redesigned `em_alerts` with category + dataset/document FKs); CPE owns the unified DEFINITIONS (policy + alert categories, approval lifecycle).
- Category applies to BOTH definitions and instances, surfaced at DB and API level on both sides.

Two layers: CPE owns unified DEFINITIONS (policy + alert categories, approval); EM keeps alert INSTANCES, redesigned for category + document/dataset relationships.

## Target architecture

```mermaid
flowchart LR
  subgraph CPE ["Policy Engine (:8096) — DEFINITIONS"]
    tpl["policy_templates + category(policy|alert) + approval_status"]
    appr["approve / reject API"]
  end
  subgraph EM ["Enterprise Memory (:8095) — INSTANCES"]
    scan["policy-scan / ingest guard"]
    alerts["em_alerts + category + dataset_id + document FK"]
    agg["collection aggregation API + UI"]
  end
  tpl -->|"evaluate/scan returns violations tagged with category"| scan
  appr --> tpl
  scan -->|"map -> AlertCreate (category, dataset, document)"| alerts
  alerts --> agg
```

Alert instance relationships (document-level rows, rolled up to dataset):

```mermaid
flowchart TB
  coll["em_collections (name PK, external_id)"]
  files["em_files (id PK, docset_id, collection_name)"]
  al["em_alerts (document-level: category, collection_name FK, document_pk FK, definition_id)"]
  coll -->|"1..*"| files
  files -->|"1..*"| al
  coll -.->|"aggregate: GROUP BY collection"| al
```

## Workstream 1 - CPE: unified definitions + approval

Files: `Policy-Service/server/store.py`, `server/models.py`, `server/routers/policies.py`, `server/evaluate.py`, `server/scan.py`, `server/seed.py`.

- DDL (append to `_SCHEMA_SQL`, online ALTERs like the existing ones):

```sql
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS category TEXT NOT NULL DEFAULT 'policy';        -- 'policy' | 'alert'
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS approval_status TEXT NOT NULL DEFAULT 'approved'; -- 'pending' | 'approved' | 'rejected'
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS approved_by TEXT;
ALTER TABLE {schema}.policy_templates ADD COLUMN IF NOT EXISTS approved_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS policy_templates_category_idx ON {schema}.policy_templates (tenant_id, category) WHERE enabled = true;
```

- Semantics: `category='alert'` = systematic static rule, created `approval_status='pending'` (open), non-blocking by default (`action='alert'`), and NOT used by evaluate/scan until approved. `category='policy'` defaults `approved`. Both still gated by `enabled` + `lifecycle='active'`.
- `models.py`: add `category: Literal["policy","alert"]`, `approval_status`, `approved_by`, `approved_at` to `PolicyTemplateSummary`/`PolicyCreateRequest`; add `category` to `PolicyResultOut` and `PolicyViolationOut` so downstream knows the origin; extend `PolicyPatchRequest`.
- `policies.py`: add `category` filter to `GET /v1/policies`; new `POST /v1/policies/{policy_id}/approve` and `/reject` (writes `approval_status`/`approved_by`/`approved_at`, tenant-override row like PATCH).
- `evaluate.py`/`scan.py`: select only `enabled AND lifecycle='active' AND approval_status='approved'`; stamp each result/violation with the template `category`.
- `seed.py`: tag the 8 existing templates `category='policy'`; add 1-2 seed `category='alert'` definitions (e.g. stale/pii as alert-type, `approval_status='pending'`).

## Workstream 2 - EM: redesign alert instances (category + dataset/document FKs)

Files: `Cognee-Enterprise-Memory/server/alerts/store.py`, alert models + `server/alerts/service.py`.

- DDL (online ALTERs; keep existing TEXT `collection`/`document` for display/back-compat):

```sql
ALTER TABLE em.em_alerts ADD COLUMN IF NOT EXISTS category TEXT NOT NULL DEFAULT 'alert';   -- origin: 'alert' | 'policy'
ALTER TABLE em.em_alerts ADD COLUMN IF NOT EXISTS collection_name TEXT;   -- FK -> em_collections(name)
ALTER TABLE em.em_alerts ADD COLUMN IF NOT EXISTS dataset_id      TEXT;   -- em_collections.external_id (public id)
ALTER TABLE em.em_alerts ADD COLUMN IF NOT EXISTS document_pk     BIGINT; -- FK -> em_files(id)
ALTER TABLE em.em_alerts ADD COLUMN IF NOT EXISTS docset_id       TEXT;   -- stable per-document handle
ALTER TABLE em.em_alerts ADD COLUMN IF NOT EXISTS definition_id   TEXT;   -- CPE policy_id that fired
-- nullable FKs so legacy rows / collection-level rollups are allowed
ALTER TABLE em.em_alerts ADD CONSTRAINT em_alerts_collection_fk FOREIGN KEY (collection_name) REFERENCES em.em_collections(name) ON DELETE CASCADE;
ALTER TABLE em.em_alerts ADD CONSTRAINT em_alerts_document_fk   FOREIGN KEY (document_pk)     REFERENCES em.em_files(id)        ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS em_alerts_dataset_idx      ON em.em_alerts (collection_name);
CREATE INDEX IF NOT EXISTS em_alerts_dataset_doc_idx  ON em.em_alerts (collection_name, document_pk);
CREATE INDEX IF NOT EXISTS em_alerts_category_idx     ON em.em_alerts (category);
```

- Granularity change: store alerts PER DOCUMENT (set `document_pk`/`docset_id`) instead of collapsing policy/pii cognify findings to one collection row. Update fingerprint to be document-scoped (e.g. `policy:{collection}:{rule}:{docset_id}`) so dedup is per document; the collection view is derived by aggregation, not by a collapsed row.
- `service.py`/models: add `category`, `collection_name`, `dataset_id`, `document_pk`, `docset_id`, `definition_id` to `AlertCreate` and persistence; resolve `document_pk`/`docset_id`/`dataset_id` from `em_files`/`em_collections` at create time.

## Workstream 3 - EM<->CPE integration (carry category + resolve FKs)

Files: `server/policy_client.py`, `server/alerts/policy_mapper.py`, `server/policy_scan/scan_mapper.py`, `server/alerts/ingest_guard.py`, `server/policy_pipeline.py`.

- Extend the CPE client result models with `category` (from Workstream 1).
- In the mappers, set `AlertCreate.category` from the violated definition's category, `definition_id` from its `policy_id`, and resolve `document_pk`/`docset_id` by matching the violation's document to `em_files` within the collection; set `collection_name`/`dataset_id`.
- Keep the two enforcement axes distinct: CPE `action`/`aggregate_action` (block gate) stays separate from EM alert `status` (open/ack/resolved) - unchanged.

## Workstream 4 - Aggregation API + UI

Files: `server/alerts/router.py`, `server/routers/collections.py`, `ui/index.html`; CPE UI `Policy-Service/ui/index.html`.

- `GET /api/v1/alerts`: add `?category=alert|policy` and `?dataset_id=` filters; include `category`, `collection_name`, `dataset_id`, `document` in the response.
- New aggregation endpoint `GET /api/v1/collections/{collection_id}/alerts` (or `/alerts/summary?dataset_id=`): returns collection-level rollup (counts by category/type/severity/rule across all documents) PLUS the per-document breakdown for drill-down. Implemented as `GROUP BY collection_name` over the document-level rows.
- EM UI: alerts list shows an aggregated collection-level action/row that expands to per-document alerts; add a category badge (alert vs policy). CPE UI: category selector + approval (approve/reject, show `approval_status`).

## Migration / backfill

- One-time backfill: populate `collection_name` from existing TEXT `collection`; resolve `document_pk`/`docset_id` from `em_files` by `(collection_name, filename)`; leave NULL where unresolved (legacy/collection-level rows). Default `category='alert'` for pre-existing rows unless `type='policy'` and produced by CPE, then `'policy'`.
- Backfill CPE: existing templates -> `category='policy'`, `approval_status='approved'`.

## Semantics summary

- Category (DB + API, both sides): definitions `policy|alert`; instances carry origin `policy|alert`.
- Approval: only on alert-category definitions in CPE (`pending` until approved); gates whether the rule runs. Not per-instance.
- "Open by nature": alert definitions are non-blocking (`action='alert'`); their instances open with `status='open'`.
- Ownership unchanged: instances stay in EM; CPE stays the definition system of record (no CPE statefulness for instances).

## Out of scope (flag for later)

- Collection-level Go/No-Go governance gate (ALERTS.md 8.4 backlog).
- Reopening resolved alerts on re-detection (known EM dedup gap).
- Physically moving em_alerts into CPE (explicitly not chosen).

## Implementation checklist

1. CPE: add category + approval columns/models, category filter + approve/reject endpoints, category on evaluate/scan results.
2. CPE: gate evaluate/scan to enabled+active+approved; tag/extend seeds with alert-category examples.
3. EM: redesign em_alerts schema (category + FKs + indexes); per-document granularity + fingerprints.
4. EM: extend AlertCreate + service to persist category + FK fields (resolve from em_files/em_collections).
5. EM<->CPE: carry category + definition_id through client/mappers/pipeline.
6. EM + CPE: aggregation API + UI rollup with drill-down + category badges; CPE approval UI.
7. Migration/backfill for both schemas.
