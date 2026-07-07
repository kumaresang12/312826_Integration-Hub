# Sequence flow — `GET` `/{journey_id}/stream`

_Source: `src/execution_service/routers/stream.py:26` · Framework: `fastapi` · Handler: `src/execution_service/routers/stream.py::stream_journey_events`_

8 rendered call-graph hop(s) from `stream_journey_events` (flow has 24 raw step(s) at depths up to 1; 14 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: stream_journey_events → Module: execution_service → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → fn: _get_execution_client

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_stream_journey_events as fn: stream_journey_events
    participant Module_execution_service as Module: execution_service
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn__get_execution_client as fn: _get_execution_client

    Client->>API: GET /{journey_id}/stream
    fn_stream_journey_events->>Module_execution_service: stream() (?)
    fn_stream_journey_events->>fn_validate_trace_id: validate_trace_id()
    fn_stream_journey_events->>fn_validate_transaction_id: validate_transaction_id()
    fn_stream_journey_events->>fn_validate_product_caller: validate_product_caller()
    fn_stream_journey_events->>fn__get_journey_store: _get_journey_store()
    fn_stream_journey_events->>fn__get_execution_client: _get_execution_client()
    fn_stream_journey_events->>Module_execution_service: sleep() (?)
    fn_stream_journey_events->>Module_execution_service: query_execution_events() (?)
    API-->>Client: response

    %% confidence per step: [0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5, 0.5]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:26` |
| 2 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/stream.py::stream_journey_events` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:27` |
| 3 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:29` |
| 4 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:30` |
| 5 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:31` |
| 6 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:32` |
| 7 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:33` |
| 8 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `stream` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:36` |
| 9 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:41` |
| 10 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:42` |
| 11 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:43` |
| 12 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `info` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:45` |
| 13 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:49` |
| 14 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:50` |
| 15 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:54` |
| 16 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:59` |
| 17 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:61` |
| 18 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:63` |
| 19 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/stream.py::event_stream` | `src` | yes | 1.00 | `src/execution_service/routers/stream.py:68` |
| 20 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `dumps` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:84` |
| 21 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `sleep` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:89` |
| 22 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `query_execution_events` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:91` |
| 23 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:95` |
| 24 | 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src` | no | 0.50 | `src/execution_service/routers/stream.py:96` |

---

See also: [API reference](../../api-reference/routes/get__journey_id_stream.md) — request / response schema, parameters, and OpenAPI fragment.
