# Sequence flow — `GET` `/api/tenant/{tenant_id}/metadata`

_Source: `spikes/SHARED-001/api/main.py:115` · Framework: `fastapi` · Handler: `spikes/SHARED-001/api/main.py::get_tenant_metadata`_

1 rendered call-graph hop(s) from `get_tenant_metadata` (flow has 7 raw step(s) at depths up to 3; 3 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.85.

**Participants:** Client → API → fn: get_tenant_config → fn: GlobalMetadataStore

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_tenant_config as fn: get_tenant_config
    participant fn_GlobalMetadataStore as fn: GlobalMetadataStore

    Client->>API: GET /api/tenant/{tenant_id}/metadata
    fn_get_tenant_config->>fn_GlobalMetadataStore: GlobalMetadataStore()
    API-->>Client: response

    %% confidence per step: [0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `get` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:115` |
| 2 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `spikes` | yes | 1.00 | `spikes/SHARED-001/api/main.py:116` |
| 3 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `metadata` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:118` |
| 4 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `get_tenant_config` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:126` |
| 5 | 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-001/api/main.py:129` |
| 6 | 2 | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore.get_tenant_config` | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes` | yes | 0.85 | `spikes/SHARED-001/metadata/global_metadata.py:41` |
| 7 | 3 | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes` | yes | 0.70 | `spikes/SHARED-001/metadata/global_metadata.py:41` |

---

See also: [API reference](../../api-reference/routes/get__api_tenant_tenant_id_metadata.md) — request / response schema, parameters, and OpenAPI fragment.
