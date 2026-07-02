# Sequence flow — `POST` `/journey`

_Source: `spikes/SHARED-002/services/hub/main.py:25` · Framework: `fastapi` · Handler: `spikes/SHARED-002/services/hub/main.py::run_journey`_

1 rendered call-graph hop(s) from `run_journey` (flow has 6 raw step(s) at depths up to 1; 4 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → Service → Service: AsyncClient

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant Service as Service
    participant Service_AsyncClient as Service: AsyncClient

    Client->>API: POST /journey
    Service->>Service_AsyncClient: AsyncClient() (?)
    API-->>Client: response

    %% confidence per step: [0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `post` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/hub/main.py:25` |
| 2 | 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes` | yes | 1.00 | `spikes/SHARED-002/services/hub/main.py:26` |
| 3 | 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `AsyncClient` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/hub/main.py:32` |
| 4 | 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `post` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/hub/main.py:33` |
| 5 | 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `raise_for_status` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/hub/main.py:41` |
| 6 | 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `HTTPException` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/hub/main.py:43` |

---

See also: [API reference](../../api-reference/routes/post__journey.md) — request / response schema, parameters, and OpenAPI fragment.
