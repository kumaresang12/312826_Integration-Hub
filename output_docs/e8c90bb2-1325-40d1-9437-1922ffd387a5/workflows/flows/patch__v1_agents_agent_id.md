# Sequence flow — `PATCH` `/v1/agents/{agent_id}`

_Source: `tests/agent_registry_app.py:241` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::update_agent`_

1 rendered call-graph hop(s) from `update_agent` (flow has 7 raw step(s) at depths up to 1; 6 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: update_agent → Module: tests

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_update_agent as fn: update_agent
    participant Module_tests as Module: tests

    Client->>API: PATCH /v1/agents/{agent_id}
    fn_update_agent->>Module_tests: model() (?)
    API-->>Client: response

    %% confidence per step: [0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::update_agent` | `patch` | `tests` | no | 0.50 | `tests/agent_registry_app.py:241` |
| 2 | 1 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:242` |
| 3 | 1 | `tests/agent_registry_app.py::update_agent` | `model` | `tests` | no | 0.50 | `tests/agent_registry_app.py:249` |
| 4 | 1 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:252` |
| 5 | 1 | `tests/agent_registry_app.py::update_agent` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:257` |
| 6 | 1 | `tests/agent_registry_app.py::update_agent` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:262` |
| 7 | 1 | `tests/agent_registry_app.py::update_agent` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:263` |

---

See also: [API reference](../../api-reference/routes/patch__v1_agents_agent_id.md) — request / response schema, parameters, and OpenAPI fragment.
