# Sequence flow — `GET` `/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:37` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/agents.py::get_agent`_

2 rendered call-graph hop(s) from `get_agent` (flow has 10 raw step(s) at depths up to 2; 6 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: get_agent → Module: reinvention_ai_integration_hub → fn: get_agent_by_id

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_agent as fn: get_agent
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub
    participant fn_get_agent_by_id as fn: get_agent_by_id

    Client->>API: GET /{agent_id}
    fn_get_agent->>Module_reinvention_ai_integration_hub: payload() (?)
    fn_get_agent->>fn_get_agent_by_id: get_agent_by_id()
    API-->>Client: response

    %% confidence per step: [0.5, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:38` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:40` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:41` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `payload` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:47` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:49` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:51` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:55` |
| 9 | 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:163` |
| 10 | 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:171` |

---

See also: [API reference](../../api-reference/routes/get__agent_id.md) — request / response schema, parameters, and OpenAPI fragment.
