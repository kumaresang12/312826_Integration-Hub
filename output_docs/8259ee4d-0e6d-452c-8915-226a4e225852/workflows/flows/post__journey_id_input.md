# Sequence flow — `POST` `/{journey_id}/input`

_Source: `src/execution_service/routers/input.py:24` · Framework: `fastapi` · Handler: `src/execution_service/routers/input.py::send_journey_input`_

6 rendered call-graph hop(s) from `send_journey_input` (flow has 24 raw step(s) at depths up to 1; 14 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: send_journey_input → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → fn: _get_execution_client → fn: get_journey_state

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_send_journey_input as fn: send_journey_input
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn__get_execution_client as fn: _get_execution_client
    participant fn_get_journey_state as fn: get_journey_state

    Client->>API: POST /{journey_id}/input
    fn_send_journey_input->>fn_validate_trace_id: validate_trace_id()
    fn_send_journey_input->>fn_validate_transaction_id: validate_transaction_id()
    fn_send_journey_input->>fn_validate_product_caller: validate_product_caller()
    fn_send_journey_input->>fn__get_journey_store: _get_journey_store()
    fn_send_journey_input->>fn__get_execution_client: _get_execution_client()
    fn_send_journey_input->>fn_get_journey_state: get_journey_state()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5, 0.5, 0.5, 0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `post` | `src` | no | 0.50 | `src/execution_service/routers/input.py:24` |
| 2 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/input.py::send_journey_input` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:25` |
| 3 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/input.py:28` |
| 4 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/input.py:29` |
| 5 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/input.py:30` |
| 6 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/input.py:31` |
| 7 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/input.py:32` |
| 8 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:41` |
| 9 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:42` |
| 10 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:43` |
| 11 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `info` | `src` | no | 0.50 | `src/execution_service/routers/input.py:45` |
| 12 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:49` |
| 13 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:50` |
| 14 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/input.py:54` |
| 15 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/input.py:59` |
| 16 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `get` | `src` | no | 0.50 | `src/execution_service/routers/input.py:61` |
| 17 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/input.py:63` |
| 18 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `get` | `src` | no | 0.50 | `src/execution_service/routers/input.py:69` |
| 19 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `send_manual_resume` | `src` | no | 0.50 | `src/execution_service/routers/input.py:74` |
| 20 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `and` | `src` | no | 0.50 | `src/execution_service/routers/input.py:81` |
| 21 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `get` | `src` | no | 0.50 | `src/execution_service/routers/input.py:83` |
| 22 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `in` | `src` | no | 0.50 | `src/execution_service/routers/input.py:83` |
| 23 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `send_hitl_tool_response` | `src` | no | 0.50 | `src/execution_service/routers/input.py:102` |
| 24 | 1 | `src/execution_service/routers/input.py::send_journey_input` | `send_step_approval` | `src` | no | 0.50 | `src/execution_service/routers/input.py:108` |

---

See also: [API reference](../../api-reference/routes/post__journey_id_input.md) — request / response schema, parameters, and OpenAPI fragment.
