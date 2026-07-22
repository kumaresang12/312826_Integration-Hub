# Sequence flow — `PATCH` `/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:183` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status`_

3 rendered call-graph hop(s) from `update_agent_status` (flow has 17 raw step(s) at depths up to 2; 9 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: update_agent_status → fn: get_agent_by_id → fn: update_agent → Domain

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_update_agent_status as fn: update_agent_status
    participant fn_get_agent_by_id as fn: get_agent_by_id
    participant fn_update_agent as fn: update_agent
    participant Domain as Domain

    Client->>API: PATCH /{agent_id}
    fn_update_agent_status->>fn_get_agent_by_id: get_agent_by_id()
    fn_update_agent_status->>fn_update_agent: update_agent()
    fn_update_agent_status->>Domain: AgentRegistryUpdate()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `patch` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:183` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:184` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:186` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:187` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `Body` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:188` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:198` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:203` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:205` |
| 9 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:208` |
| 10 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `tests/agent_registry_app.py::update_agent` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:210` |
| 11 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:212` |
| 12 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:215` |
| 13 | 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:163` |
| 14 | 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:171` |
| 15 | 2 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:242` |
| 16 | 2 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:252` |
| 17 | 2 | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/models/agent_registry.py:250` |

---

See also: [API reference](../../api-reference/routes/patch__agent_id.md) — request / response schema, parameters, and OpenAPI fragment.
