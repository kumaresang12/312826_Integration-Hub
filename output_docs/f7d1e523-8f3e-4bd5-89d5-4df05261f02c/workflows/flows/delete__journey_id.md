# Sequence flow — `DELETE` `/{journey_id}`

_Source: `src/execution_service/routers/journeys.py:227` · Framework: `fastapi` · Handler: `src/execution_service/routers/journeys.py::cancel_journey`_

6 rendered call-graph hop(s) from `cancel_journey` (flow has 23 raw step(s) at depths up to 3; 11 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.85.

**Participants:** Client → API → fn: cancel_journey → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → Domain → fn: set_journey_store_service

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_cancel_journey as fn: cancel_journey
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant Domain as Domain
    participant fn_set_journey_store_service as fn: set_journey_store_service

    Client->>API: DELETE /{journey_id}
    fn_cancel_journey->>fn_validate_trace_id: validate_trace_id()
    fn_cancel_journey->>fn_validate_transaction_id: validate_transaction_id()
    fn_cancel_journey->>fn_validate_product_caller: validate_product_caller()
    fn_cancel_journey->>fn__get_journey_store: _get_journey_store()
    fn_cancel_journey->>Domain: CancelJourneyResponse()
    fn__get_journey_store->>fn_set_journey_store_service: set_journey_store_service()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `delete` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:227` |
| 2 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py::cancel_journey` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:228` |
| 3 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:230` |
| 4 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:231` |
| 5 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:232` |
| 6 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:233` |
| 7 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:234` |
| 8 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:237` |
| 9 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:238` |
| 10 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:239` |
| 11 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `info` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:241` |
| 12 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:245` |
| 13 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py::cancel_journey` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:247` |
| 14 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/models/responses.py::CancelJourneyResponse` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:248` |
| 15 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `warning` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:250` |
| 16 | 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:251` |
| 17 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 18 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 19 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 20 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:34` |
| 21 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:37` |
| 22 | 2 | `src/execution_service/models/responses.py::CancelJourneyResponse` | `src/execution_service/models/responses.py::CancelJourneyResponse` | `src` | yes | 0.85 | `src/execution_service/models/responses.py:64` |
| 23 | 3 | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src` | yes | 0.70 | `src/execution_service/routers/journeys.py:51` |

---

See also: [API reference](../../api-reference/routes/delete__journey_id.md) — request / response schema, parameters, and OpenAPI fragment.
