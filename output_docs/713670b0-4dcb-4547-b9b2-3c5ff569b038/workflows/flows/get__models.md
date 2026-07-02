# Sequence flow — `GET` `/models`

_Source: `src/reinvention_ai_integration_hub/routers/models.py:22` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/models.py::list_models`_

5 rendered call-graph hop(s) from `list_models` (flow has 24 raw step(s) at depths up to 2; 19 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: list_models → Module: reinvention_ai_integration_hub → External → fn: get_tenant_config → fn: GlobalMetadataStore

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_list_models as fn: list_models
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub
    participant External as External
    participant fn_get_tenant_config as fn: get_tenant_config
    participant fn_GlobalMetadataStore as fn: GlobalMetadataStore

    Client->>API: GET /models
    fn_list_models->>Module_reinvention_ai_integration_hub: get_tenant_config() (?)
    fn_list_models->>External: AsyncClient() (?)
    fn_list_models->>Module_reinvention_ai_integration_hub: raise_for_status() (?)
    fn_list_models->>Module_reinvention_ai_integration_hub: json() (?)
    fn_get_tenant_config->>fn_GlobalMetadataStore: GlobalMetadataStore()
    API-->>Client: response

    %% confidence per step: [0.5, 0.5, 0.5, 0.5, 0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:22` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/models.py:23` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:24` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:25` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get_tenant_config` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:31` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:33` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `info` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:37` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `s` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:38` |
| 9 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `lower` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:49` |
| 10 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `info` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:55` |
| 11 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `rstrip` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:56` |
| 12 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `AsyncClient` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:62` |
| 13 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:63` |
| 14 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `raise_for_status` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:64` |
| 15 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `json` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:65` |
| 16 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:66` |
| 17 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `any` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:68` |
| 18 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:68` |
| 19 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `lower` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:68` |
| 20 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `error` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:72` |
| 21 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:78` |
| 22 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `error` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:83` |
| 23 | 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:84` |
| 24 | 2 | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore.get_tenant_config` | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes` | yes | 0.85 | `spikes/SHARED-001/metadata/global_metadata.py:41` |

---

See also: [API reference](../../api-reference/routes/get__models.md) — request / response schema, parameters, and OpenAPI fragment.
