# Sequence flow — `POST` `/completions/stream`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:282` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream`_

11 rendered call-graph hop(s) from `chat_completions_stream` (flow has 24 raw step(s) at depths up to 1; 10 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: chat_completions_stream → Module: reinvention_ai_integration_hub → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _semantic_cache_gate → fn: _extract_workflow_id

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_chat_completions_stream as fn: chat_completions_stream
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__semantic_cache_gate as fn: _semantic_cache_gate
    participant fn__extract_workflow_id as fn: _extract_workflow_id

    Client->>API: POST /completions/stream
    fn_chat_completions_stream->>Module_reinvention_ai_integration_hub: backend() (?)
    fn_chat_completions_stream->>Module_reinvention_ai_integration_hub: perf_counter() (?)
    fn_chat_completions_stream->>fn_validate_trace_id: validate_trace_id()
    fn_chat_completions_stream->>fn_validate_transaction_id: validate_transaction_id()
    fn_chat_completions_stream->>fn_validate_product_caller: validate_product_caller()
    fn_chat_completions_stream->>Module_reinvention_ai_integration_hub: model_copy() (?)
    fn_chat_completions_stream->>fn__semantic_cache_gate: _semantic_cache_gate()
    fn_chat_completions_stream->>Module_reinvention_ai_integration_hub: get_semantic_stream() (?)
    fn_chat_completions_stream->>Module_reinvention_ai_integration_hub: create_cached_hit_workflow_id() (?)
    fn_chat_completions_stream->>fn__extract_workflow_id: _extract_workflow_id()
    fn_chat_completions_stream->>Module_reinvention_ai_integration_hub: StreamingResponse() (?)
    API-->>Client: response

    %% confidence per step: [0.5, 0.5, 1.0, 1.0, 1.0, 0.5, 1.0, 0.5, 0.5, 1.0, 1.0, 1.0, 0.5, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `post` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:282` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:283` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:285` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:286` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:287` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:290` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:293` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `backend` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:297` |
| 9 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `perf_counter` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:298` |
| 10 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:299` |
| 11 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:300` |
| 12 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:301` |
| 13 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `info` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:304` |
| 14 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `model_copy` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:309` |
| 15 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_semantic_cache_gate` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:310` |
| 16 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `hasattr` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:316` |
| 17 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `get_semantic_stream` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:318` |
| 18 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `create_cached_hit_workflow_id` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:325` |
| 19 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_extract_workflow_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:328` |
| 20 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_refresh_cached_payload_workflow_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:335` |
| 21 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `info` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:340` |
| 22 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_ms_since` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:353` |
| 23 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `StreamingResponse` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:357` |
| 24 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_yield_cached_sse` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:358` |

---

See also: [API reference](../../api-reference/routes/post__completions_stream.md) — request / response schema, parameters, and OpenAPI fragment.
