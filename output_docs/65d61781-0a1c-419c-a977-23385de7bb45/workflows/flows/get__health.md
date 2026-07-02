# Sequence flow — `GET` `/health`

_Source: `tests/agent_registry_app.py:118` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::health_check`_

1 rendered call-graph hop(s) from `health_check` (flow has 8 raw step(s) at depths up to 2; 5 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: health_check → Module: reinvention_ai_integration_hub

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_health_check as fn: health_check
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub

    Client->>API: GET /health
    fn_health_check->>Module_reinvention_ai_integration_hub: getenv() (?)
    API-->>Client: response

    %% confidence per step: [0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::health_check` | `get` | `tests` | no | 0.50 | `tests/agent_registry_app.py:118` |
| 2 | 1 | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py::health_check` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:119` |
| 3 | 1 | `tests/agent_registry_app.py::health_check` | `utcnow` | `tests` | no | 0.50 | `tests/agent_registry_app.py:123` |
| 4 | 1 | `tests/agent_registry_app.py::health_check` | `isoformat` | `tests` | no | 0.50 | `tests/agent_registry_app.py:123` |

---

See also: [API reference](../../api-reference/routes/get__health.md) — request / response schema, parameters, and OpenAPI fragment.
