# Sequence flow — `GET` `/{journey_id}`

_Source: `src/execution_service/routers/journeys.py:100` · Framework: `fastapi` · Handler: `src/execution_service/routers/journeys.py::get_journey_state`_

6 rendered call-graph hop(s) from `get_journey_state` (flow has 23 raw step(s) at depths up to 3; 11 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.85.

**Participants:** Client → API → fn: get_journey_state → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → Domain → fn: set_journey_store_service

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_journey_state as fn: get_journey_state
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant Domain as Domain
    participant fn_set_journey_store_service as fn: set_journey_store_service

    Client->>API: GET /{journey_id}
    fn_get_journey_state->>fn_validate_trace_id: validate_trace_id()
    fn_get_journey_state->>fn_validate_transaction_id: validate_transaction_id()
    fn_get_journey_state->>fn_validate_product_caller: validate_product_caller()
    fn_get_journey_state->>fn__get_journey_store: _get_journey_store()
    fn_get_journey_state->>Domain: JourneyStateResponse()
    fn__get_journey_store->>fn_set_journey_store_service: set_journey_store_service()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `get` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:100` |
| 2 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:101` |
| 3 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:103` |
| 4 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:104` |
| 5 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:105` |
| 6 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:106` |
| 7 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:107` |
| 8 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:110` |
| 9 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:111` |
| 10 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:112` |
| 11 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `info` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:114` |
| 12 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:118` |
| 13 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:120` |
| 14 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/models/responses.py::JourneyStateResponse` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:123` |
| 15 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `warning` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:125` |
| 16 | 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:126` |
| 17 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 18 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 19 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 20 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:34` |
| 21 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:37` |
| 22 | 2 | `src/execution_service/models/responses.py::JourneyStateResponse` | `src/execution_service/models/responses.py::JourneyStateResponse` | `src` | yes | 0.85 | `src/execution_service/models/responses.py:26` |
| 23 | 3 | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src` | yes | 0.70 | `src/execution_service/routers/journeys.py:51` |

---

See also: [API reference](../../api-reference/routes/get__journey_id.md) — request / response schema, parameters, and OpenAPI fragment.
