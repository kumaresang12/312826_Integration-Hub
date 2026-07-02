# Sequence flow — `POST` `/cache/invalidate`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:448` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache`_

2 rendered call-graph hop(s) from `invalidate_chat_cache` (flow has 7 raw step(s) at depths up to 1; 5 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: invalidate_chat_cache → Module: reinvention_ai_integration_hub

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_invalidate_chat_cache as fn: invalidate_chat_cache
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub

    Client->>API: POST /cache/invalidate
    fn_invalidate_chat_cache->>Module_reinvention_ai_integration_hub: invalidate_key() (?)
    fn_invalidate_chat_cache->>Module_reinvention_ai_integration_hub: invalidate_tenant() (?)
    API-->>Client: response

    %% confidence per step: [0.5, 0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `post` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:448` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:449` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:450` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:451` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:452` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `invalidate_key` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:461` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `invalidate_tenant` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:464` |

---

See also: [API reference](../../api-reference/routes/post__cache_invalidate.md) — request / response schema, parameters, and OpenAPI fragment.
