# Sequence flow — `GET` `/api/tenant/{tenant_id}/data`

_Source: `spikes/SHARED-001/api/main.py:47` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::get_tenant_data`_

4 rendered call-graph hop(s) from `get_tenant_data` (flow has 24 raw step(s) at depths up to 2; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.85.

**Participants:** Client → API → fn: validate_tenant_region → fn: get_region_store

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_validate_tenant_region as fn: validate_tenant_region
    participant fn_get_region_store as fn: get_region_store

    Client->>API: GET /api/tenant/{tenant_id}/data
    API->>fn_validate_tenant_region: validate_tenant_region()
    API->>fn_get_region_store: get_region_store()
    API->>fn_validate_tenant_region: validate_tenant_region()
    fn_validate_tenant_region->>API: get_region_for_tenant()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `get` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:47` |
| 2 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:48` |
| 3 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `override` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:54` |
| 4 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:60` |
| 5 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:63` |
| 6 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:73` |
| 7 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:75` |
| 8 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:82` |
| 9 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:84` |
| 10 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `region` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:89` |
| 11 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:90` |
| 12 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:92` |
| 13 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:98` |
| 14 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:101` |
| 15 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:106` |
| 16 | 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 0.85 | `spikes/SHARED-001/router/region_router.py:25` |
| 17 | 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 0.85 | `spikes/SHARED-001/router/region_router.py:41` |
| 18 | 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.85 | `spikes/SHARED-001/router/region_router.py:44` |
| 19 | 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::is_valid_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/router/region_router.py:53` |
| 20 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |
| 21 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:27` |
| 22 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:30` |
| 23 | 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.85 | `spikes/SHARED-001/enforcement/region_enforcement.py:33` |
| 24 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:10` |

---

See also: [API reference](../../api-reference/routes/get__api_tenant_tenant_id_data.md) — request / response schema, parameters, and OpenAPI fragment.
