# Sequence flow — `POST` `/completions`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:148` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions`_

11 rendered call-graph hop(s) from `chat_completions` (flow has 24 raw step(s) at depths up to 1; 11 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: chat_completions → Module: reinvention_ai_integration_hub → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _semantic_cache_gate → fn: _extract_workflow_id

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_chat_completions as fn: chat_completions
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__semantic_cache_gate as fn: _semantic_cache_gate
    participant fn__extract_workflow_id as fn: _extract_workflow_id

    Client->>API: POST /completions
    fn_chat_completions->>Module_reinvention_ai_integration_hub: perf_counter() (?)
    fn_chat_completions->>fn_validate_trace_id: validate_trace_id()
    fn_chat_completions->>fn_validate_transaction_id: validate_transaction_id()
    fn_chat_completions->>fn_validate_product_caller: validate_product_caller()
    fn_chat_completions->>Module_reinvention_ai_integration_hub: model_copy() (?)
    fn_chat_completions->>fn__semantic_cache_gate: _semantic_cache_gate()
    fn_chat_completions->>Module_reinvention_ai_integration_hub: get_semantic_completion() (?)
    fn_chat_completions->>Module_reinvention_ai_integration_hub: model_dump_json() (?)
    fn_chat_completions->>Module_reinvention_ai_integration_hub: create_cached_hit_workflow_id() (?)
    fn_chat_completions->>fn__extract_workflow_id: _extract_workflow_id()
    fn_chat_completions->>Module_reinvention_ai_integration_hub: chat_completion() (?)
    API-->>Client: response

    %% confidence per step: [0.5, 1.0, 1.0, 1.0, 0.5, 1.0, 0.5, 0.5, 0.5, 1.0, 1.0, 1.0, 0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `post` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:149` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:152` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:153` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:154` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:157` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:160` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `perf_counter` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:165` |
| 9 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:166` |
| 10 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:167` |
| 11 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:168` |
| 12 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `info` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:171` |
| 13 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `model_copy` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:176` |
| 14 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_semantic_cache_gate` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:177` |
| 15 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `hasattr` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:183` |
| 16 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `get_semantic_completion` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:186` |
| 17 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `model_dump_json` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:193` |
| 18 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `create_cached_hit_workflow_id` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:195` |
| 19 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_extract_workflow_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:198` |
| 20 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_refresh_cached_completion_workflow_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:205` |
| 21 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `info` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:210` |
| 22 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_ms_since` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:219` |
| 23 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `warning` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:226` |
| 24 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `chat_completion` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:232` |

---

See also: [API reference](../../api-reference/routes/post__completions.md) — request / response schema, parameters, and OpenAPI fragment.
