# Sequence flow — `GET` `/`

_Source: `tests/agent_registry_app.py:92` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::root`_

1 rendered call-graph hop(s) from `root` (flow has 3 raw step(s) at depths up to 2; 1 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: root

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_root as fn: root

    Client->>API: GET /
    API->>fn_root: root()
    API-->>Client: response

    %% confidence per step: [1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::root` | `get` | `tests` | no | 0.50 | `tests/agent_registry_app.py:92` |
| 2 | 1 | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py::root` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:93` |

---

See also: [API reference](../../api-reference/routes/get.md) — request / response schema, parameters, and OpenAPI fragment.
