# Sequence flow — `DELETE` `/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:151` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent`_

1 rendered call-graph hop(s) from `delete_agent` (flow has 13 raw step(s) at depths up to 2; 6 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: delete_agent → fn: get_agent_by_id

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_delete_agent as fn: delete_agent
    participant fn_get_agent_by_id as fn: get_agent_by_id

    Client->>API: DELETE /{agent_id}
    fn_delete_agent->>fn_get_agent_by_id: get_agent_by_id()
    API-->>Client: response

    %% confidence per step: [1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `delete` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:152` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:154` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:155` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:162` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:164` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:167` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:169` |
| 9 | 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:171` |
| 10 | 2 | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:267` |
| 11 | 2 | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:275` |
| 12 | 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:163` |
| 13 | 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:171` |

---

See also: [API reference](../../api-reference/routes/delete__agent_id.md) — request / response schema, parameters, and OpenAPI fragment.
