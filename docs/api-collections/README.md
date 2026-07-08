# API Collections — Integration Hub

Postman collections + environment for the two governed-memory services. Pairs with
[`../EM_PolicyEngine_Architecture_Guide.md`](../EM_PolicyEngine_Architecture_Guide.md).

## Files

| File | What it is |
|---|---|
| `CogneeEnterpriseMemory.postman_collection.json` | EM API (`:8095/api/v1`) — collections, files (draft store), policy-scan, gated cognify, search (retrieval filtering), graph, metrics, and alerts (per-document instances, `category`/`dataset_id` filters, collection rollup, lifecycle transitions). |
| `CommonPolicyEngine.postman_collection.json` | CPE API (`:8096`) — policy/alert template CRUD with `category` (policy\|alert) + approval lifecycle (`/approve`, `/reject`), `/v1/evaluate`, `/v1/scan`. |
| `IntegrationHub.postman_environment.json` | Shared variables (`em_base`, `policy_base`, `upstream_base`, `tenant_id`, `collection_id`, `alert_uid`). |

> Aligned with the unified alerts + policies model — see
> [`../alerts_and_policies_unified_architecture.md`](../alerts_and_policies_unified_architecture.md).
> Definitions live in CPE with a `category` (`policy` = auto-enforced, `alert` = watch rule that
> needs approval before it runs); instances live in EM as per-document `em_alerts`.

## Import

1. Postman → **Import** → drop all three JSON files.
2. Select the **IntegrationHub (local)** environment (top-right).
3. Adjust `em_base` / `policy_base` / `tenant_id` if your ports differ.

> Not using Postman? These are Postman Collection v2.1 files — Insomnia, Bruno, and Hoppscotch import
> them too. Every request also mirrors an endpoint visible at the live OpenAPI docs
> (`http://localhost:8095/docs`, `http://localhost:8096/docs`).

## Recommended run order (EM golden path)

1. **Policies & Collections → List policy templates** — confirm CPE is reachable.
2. **Create collection** — attaches `policy_ids`; the test script auto-saves `collection_id`.
3. **Files → Upload files** — pick 1–2 local files in the form-data `files` rows (they land in `em-drafts`).
4. **Policy scan + Cognify → Policy scan** — runs raw + (if vector/graph policies attached) ingestion scan.
5. **Alerts → List alerts** (or **Collection alerts** for the rollup) — review; resolve/acknowledge any blocking alerts.
6. **Policy scan + Cognify → Cognify** — gated; promotes drafts → `em-store-final` and builds the real graph.
7. **Search → Search (CHUNKS)** — inspect `chunks`, `filtered_chunks`, and `policy_evaluation`.

### Approving an alert-category definition (CPE)

Alert-category definitions are created `pending` and are skipped by evaluate/scan until approved:

1. **CPE → Policy templates → Create alert-category definition** — created `approval_status='pending'`.
2. **CPE → Policy templates → List alert-category definitions** (`admin=true`) — confirm it's `pending`.
3. **CPE → Policy templates → Approve alert definition** — now it runs on the next scan.
   (A blocking one then holds EM cognify until its raised alert is resolved/acknowledged.)

## Variable capture

- **Create collection** stores `collection_id` (`EM-DS-NNNNNN`) via a test script.
- **List alerts** stores the first `alert_uid` so the alert-transition requests work immediately.

## Notes

- `tenant_id` defaults to `em_tenant_1` (matches EM `EM_DEFAULT_TENANT_ID` and seeded CPE policies).
- CPE templates resolve per-tenant **plus** platform defaults under tenant `*`; a tenant row wins on
  `policy_id` collision. `PATCH` always writes a tenant override, never mutating `*`.
- To make retrieval return more results, lower the threshold via CPE
  **Patch policy (tune relevance threshold)** (`min_score`, default `0.72`).
