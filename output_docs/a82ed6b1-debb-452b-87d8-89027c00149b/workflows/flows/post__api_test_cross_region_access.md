# Sequence flow — `POST` `/api/test/cross-region-access`

_Source: `spikes/SHARED-001/api/main.py:170` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::test_cross_region_access`_

7 rendered call-graph hop(s) from `test_cross_region_access` (flow has 24 raw step(s) at depths up to 3; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.85. Diagram truncated from 16 renderable steps.

**Participants:** Client → API → fn: validate_tenant_region → fn: get_region_store

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_validate_tenant_region as fn: validate_tenant_region
    participant fn_get_region_store as fn: get_region_store

    Client->>API: POST /api/test/cross-region-access
    API->>fn_validate_tenant_region: validate_tenant_region()
    API->>fn_get_region_store: get_region_store()
    fn_validate_tenant_region->>API: get_region_for_tenant()
    fn_get_region_store->>API: get_tenant_data()
    API->>fn_validate_tenant_region: validate_tenant_region()
    API->>fn_get_region_store: get_region_store()
    API->>fn_validate_tenant_region: validate_tenant_region()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 0.85, 0.85, 0.85, 0.85, 0.85]
    %% truncated to 16 rendered steps (flow has 24 raw)
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `post` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:170` |
| 2 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:171` |
| 3 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `access` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:173` |
| 4 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:185` |
| 5 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:191` |
| 6 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:203` |
| 7 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:205` |
| 8 | 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:210` |
| 9 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |
| 10 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:27` |
| 11 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:30` |
| 12 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:33` |
| 13 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:10` |
| 14 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:21` |
| 15 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:22` |
| 16 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:48` |
| 17 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:60` |
| 18 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:73` |
| 19 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:82` |
| 20 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:90` |
| 21 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:98` |
| 22 | 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes` | yes | 0.85 | `spikes/SHARED-001/api/main.py:106` |
| 23 | 3 | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.70 | `spikes/SHARED-001/router/region_router.py:8` |
| 24 | 3 | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.70 | `spikes/SHARED-001/router/region_router.py:19` |

---

See also: [API reference](../../api-reference/routes/post__api_test_cross_region_access.md) — request / response schema, parameters, and OpenAPI fragment.
