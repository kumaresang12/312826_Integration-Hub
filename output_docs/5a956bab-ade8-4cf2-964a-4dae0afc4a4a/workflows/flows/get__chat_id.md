# Sequence flow — `GET` `/{chat_id}`

_Source: `src/reinvention_ai_integration_hub/routers/evaluation.py:15` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation`_

1 rendered call-graph hop(s) from `get_evaluation` (flow has 5 raw step(s) at depths up to 2; 3 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: get_evaluation → Service

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_evaluation as fn: get_evaluation
    participant Service as Service

    Client->>API: GET /{chat_id}
    fn_get_evaluation->>Service: get_evaluation_result()
    API-->>Client: response

    %% confidence per step: [1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/evaluation.py:16` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src/reinvention_ai_integration_hub/services/evaluation_service.py::get_evaluation_result` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/evaluation.py:26` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/evaluation.py:28` |
| 5 | 2 | `src/reinvention_ai_integration_hub/services/evaluation_service.py::get_evaluation_result` | `src/reinvention_ai_integration_hub/services/evaluation_service.py::get_evaluation_result` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/evaluation_service.py:41` |

---

See also: [API reference](../../api-reference/routes/get__chat_id.md) — request / response schema, parameters, and OpenAPI fragment.
