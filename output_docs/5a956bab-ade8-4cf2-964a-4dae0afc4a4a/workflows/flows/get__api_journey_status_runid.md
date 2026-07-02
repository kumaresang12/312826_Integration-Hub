# Sequence flow — `GET` `/api/journey/status/{runId}`

_Source: `spikes/HUB-002/rest-api/server.py:217` · Framework: `fastapi` · Handler: `spikes/HUB-002/rest-api/server.py::get_journey_status`_

2 rendered call-graph hop(s) from `get_journey_status` (flow has 6 raw step(s) at depths up to 3; 3 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: get_journey_status → Module: spikes → fn: get_status_response → fn: StatusResponse

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_journey_status as fn: get_journey_status
    participant Module_spikes as Module: spikes
    participant fn_get_status_response as fn: get_status_response
    participant fn_StatusResponse as fn: StatusResponse

    Client->>API: GET /api/journey/status/{runId}
    fn_get_journey_status->>Module_spikes: get_status_response() (?)
    fn_get_status_response->>fn_StatusResponse: StatusResponse()
    API-->>Client: response

    %% confidence per step: [0.5, 0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `get` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:217` |
| 2 | 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `spikes` | yes | 1.00 | `spikes/HUB-002/rest-api/server.py:218` |
| 3 | 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `get_status_response` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:225` |
| 4 | 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `HTTPException` | `spikes` | no | 0.50 | `spikes/HUB-002/rest-api/server.py:227` |
| 5 | 2 | `spikes/HUB-002/mcp-server/session_manager.py::SessionManager.get_status_response` | `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` | `spikes` | yes | 0.85 | `spikes/HUB-002/mcp-server/session_manager.py:120` |
| 6 | 3 | `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` | `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` | `spikes` | yes | 0.70 | `spikes/HUB-002/mcp-server/schemas.py:79` |

---

See also: [API reference](../../api-reference/routes/get__api_journey_status_runid.md) — request / response schema, parameters, and OpenAPI fragment.
