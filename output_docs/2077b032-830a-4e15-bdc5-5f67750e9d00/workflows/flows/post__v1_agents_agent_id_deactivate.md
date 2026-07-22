# Sequence flow — `POST` `/v1/agents/{agent_id}/deactivate`

_Source: `tests/agent_registry_app.py:289` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::deactivate_agent`_

1 rendered call-graph hop(s) from `deactivate_agent` (flow has 7 raw step(s) at depths up to 1; 6 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: deactivate_agent → Module: tests

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_deactivate_agent as fn: deactivate_agent
    participant Module_tests as Module: tests

    Client->>API: POST /v1/agents/{agent_id}/deactivate
    fn_deactivate_agent->>Module_tests: agent() (?)
    API-->>Client: response

    %% confidence per step: [0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `post` | `tests` | no | 0.50 | `tests/agent_registry_app.py:289` |
| 2 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py::deactivate_agent` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:290` |
| 3 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `agent` | `tests` | no | 0.50 | `tests/agent_registry_app.py:292` |
| 4 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py::deactivate_agent` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:298` |
| 5 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:303` |
| 6 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:308` |
| 7 | 1 | `tests/agent_registry_app.py::deactivate_agent` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:309` |

---

See also: [API reference](../../api-reference/routes/post__v1_agents_agent_id_deactivate.md) — request / response schema, parameters, and OpenAPI fragment.
