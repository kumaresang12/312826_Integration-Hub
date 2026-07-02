# Sequence flow — `POST` `/{journey_id}/execute/stream`

_Source: `src/execution_service/routers/execute.py:177` · Framework: `fastapi` · Handler: `src/execution_service/routers/execute.py::execute_journey_stream`_

9 rendered call-graph hop(s) from `execute_journey_stream` (flow has 24 raw step(s) at depths up to 1; 13 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: execute_journey_stream → Module: execution_service → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → fn: _get_execution_client

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_execute_journey_stream as fn: execute_journey_stream
    participant Module_execution_service as Module: execution_service
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn__get_execution_client as fn: _get_execution_client

    Client->>API: POST /{journey_id}/execute/stream
    fn_execute_journey_stream->>Module_execution_service: execution() (?)
    fn_execute_journey_stream->>Module_execution_service: filtered() (?)
    fn_execute_journey_stream->>Module_execution_service: filtered() (?)
    fn_execute_journey_stream->>fn_validate_trace_id: validate_trace_id()
    fn_execute_journey_stream->>fn_validate_transaction_id: validate_transaction_id()
    fn_execute_journey_stream->>fn_validate_product_caller: validate_product_caller()
    fn_execute_journey_stream->>fn__get_journey_store: _get_journey_store()
    fn_execute_journey_stream->>fn__get_execution_client: _get_execution_client()
    fn_execute_journey_stream->>Module_execution_service: rerun_journey() (?)
    API-->>Client: response

    %% confidence per step: [0.5, 0.5, 0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `post` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:177` |
| 2 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/execute.py::execute_journey_stream` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:178` |
| 3 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Body` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:180` |
| 4 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:181` |
| 5 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:182` |
| 6 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:183` |
| 7 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:184` |
| 8 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:185` |
| 9 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `execution` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:191` |
| 10 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `filtered` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:192` |
| 11 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `filtered` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:193` |
| 12 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:195` |
| 13 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:196` |
| 14 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:197` |
| 15 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `info` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:199` |
| 16 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:203` |
| 17 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:204` |
| 18 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:209` |
| 19 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `get` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:210` |
| 20 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `rerun_journey` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:215` |
| 21 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:222` |
| 22 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `in` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:226` |
| 23 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/execute.py:227` |
| 24 | 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src` | yes | 1.00 | `src/execution_service/routers/execute.py:239` |

---

See also: [API reference](../../api-reference/routes/post__journey_id_execute_stream.md) — request / response schema, parameters, and OpenAPI fragment.
