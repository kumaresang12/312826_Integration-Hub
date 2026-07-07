# Sequence flow — `POST` `/api/journey/run`

_Source: `spikes/HUB-002/rest-api/server.py:173` · Framework: `fastapi` · Handler: `spikes/HUB-002/rest-api/server.py::run_journey`_

5 rendered call-graph hop(s) from `run_journey` (flow has 11 raw step(s) at depths up to 2; 4 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: run_journey → Service → Module: spikes → fn: RunResponse

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_run_journey as fn: run_journey
    participant Service as Service
    participant Module_spikes as Module: spikes
    participant fn_RunResponse as fn: RunResponse

    Client->>API: POST /api/journey/run
    fn_run_journey->>Service: run_journey()
    fn_run_journey->>Module_spikes: get_journey() (?)
    fn_run_journey->>Module_spikes: create_run() (?)
    fn_run_journey->>Module_spikes: add_task() (?)
    fn_run_journey->>fn_RunResponse: RunResponse()
    API-->>Client: response

    %% confidence per step: [1.0, 0.5, 0.5, 0.5, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `post` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:173` |
| 2 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes` | yes | 1.00 | `spikes/HUB-002/rest-api/server.py:174` |
| 3 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `BackgroundTasks` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:176` |
| 4 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `get_journey` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:190` |
| 5 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `HTTPException` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:192` |
| 6 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `create_run` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:198` |
| 7 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `add_task` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:201` |
| 8 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `spikes/HUB-002/mcp-server/schemas.py::RunResponse` | `spikes` | yes | 1.00 | `spikes/HUB-002/rest-api/server.py:203` |
| 9 | 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `HTTPException` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:214` |
| 10 | 2 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes` | yes | 0.85 | `spikes/SHARED-002/services/hub/main.py:26` |
| 11 | 2 | `spikes/HUB-002/mcp-server/schemas.py::RunResponse` | `spikes/HUB-002/mcp-server/schemas.py::RunResponse` | `spikes` | yes | 0.85 | `spikes/HUB-002/mcp-server/schemas.py:70` |

---

See also: [API reference](../../api-reference/routes/post__api_journey_run.md) — request / response schema, parameters, and OpenAPI fragment.
