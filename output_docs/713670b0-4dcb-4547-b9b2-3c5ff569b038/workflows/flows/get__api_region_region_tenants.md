# Sequence flow — `GET` `/api/region/{region}/tenants`

_Source: `spikes/SHARED-001/api/main.py:141` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::get_tenants_in_region`_

5 rendered call-graph hop(s) from `get_tenants_in_region` (flow has 24 raw step(s) at depths up to 4; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.70. Diagram truncated from 16 renderable steps.

**Participants:** Client → API → fn: get_region_store → fn: validate_tenant_region

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_region_store as fn: get_region_store
    participant fn_validate_tenant_region as fn: validate_tenant_region

    Client->>API: GET /api/region/{region}/tenants
    API->>fn_get_region_store: get_region_store()
    fn_get_region_store->>API: get_tenant_data()
    API->>fn_validate_tenant_region: validate_tenant_region()
    API->>fn_get_region_store: get_region_store()
    API->>fn_validate_tenant_region: validate_tenant_region()
    API-->>Client: response

    %% confidence per step: [1.0, 0.85, 0.7, 0.7, 0.7]
    %% truncated to 16 rendered steps (flow has 24 raw)
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `get` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:141` |
| 2 | 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:142` |
| 3 | 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:152` |
| 4 | 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:155` |
| 5 | 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `get_all_tenants` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:160` |
| 6 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:10` |
| 7 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:21` |
| 8 | 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 0.85 | `spikes/SHARED-001/regions/region_factory.py:22` |
| 9 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:48` |
| 10 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:60` |
| 11 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:73` |
| 12 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:82` |
| 13 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:90` |
| 14 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:98` |
| 15 | 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes` | yes | 0.70 | `spikes/SHARED-001/api/main.py:106` |
| 16 | 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 0.55 | `spikes/SHARED-001/router/region_router.py:25` |
| 17 | 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes` | yes | 0.55 | `spikes/SHARED-001/router/region_router.py:41` |
| 18 | 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.55 | `spikes/SHARED-001/router/region_router.py:44` |
| 19 | 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::is_valid_region` | `spikes` | yes | 0.55 | `spikes/SHARED-001/router/region_router.py:53` |
| 20 | 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.55 | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |
| 21 | 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.55 | `spikes/SHARED-001/enforcement/region_enforcement.py:27` |
| 22 | 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes` | yes | 0.55 | `spikes/SHARED-001/enforcement/region_enforcement.py:30` |
| 23 | 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes` | yes | 0.55 | `spikes/SHARED-001/enforcement/region_enforcement.py:33` |
| 24 | 4 | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes` | yes | 0.55 | `spikes/SHARED-001/api/main.py:28` |

---

See also: [API reference](../../api-reference/routes/get__api_region_region_tenants.md) — request / response schema, parameters, and OpenAPI fragment.
