# Sequence flow — `GET` `/v1/agents/type/framework`

_Source: `tests/agent_registry_app.py:202` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_framework_agents`_

2 rendered call-graph hop(s) from `get_framework_agents` (flow has 7 raw step(s) at depths up to 1; 5 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: get_framework_agents → Module: tests

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_framework_agents as fn: get_framework_agents
    participant Module_tests as Module: tests

    Client->>API: GET /v1/agents/type/framework
    fn_get_framework_agents->>Module_tests: agents() (?)
    fn_get_framework_agents->>Module_tests: agents() (?)
    API-->>Client: response

    %% confidence per step: [0.5, 0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `get` | `tests` | no | 0.50 | `tests/agent_registry_app.py:202` |
| 2 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py::get_framework_agents` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:203` |
| 3 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `agents` | `tests` | no | 0.50 | `tests/agent_registry_app.py:205` |
| 4 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `agents` | `tests` | no | 0.50 | `tests/agent_registry_app.py:208` |
| 5 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py::get_framework_agents` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:211` |
| 6 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:215` |
| 7 | 1 | `tests/agent_registry_app.py::get_framework_agents` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:216` |

---

See also: [API reference](../../api-reference/routes/get__v1_agents_type_framework.md) — request / response schema, parameters, and OpenAPI fragment.
