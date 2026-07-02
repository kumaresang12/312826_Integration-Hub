# Sequence flow — `PATCH` `/{journey_id}`

_Source: `src/execution_service/routers/journeys.py:164` · Framework: `fastapi` · Handler: `src/execution_service/routers/journeys.py::update_journey`_

6 rendered call-graph hop(s) from `update_journey` (flow has 24 raw step(s) at depths up to 2; 15 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: update_journey → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → fn: get_journey_state → Domain

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_update_journey as fn: update_journey
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn_get_journey_state as fn: get_journey_state
    participant Domain as Domain

    Client->>API: PATCH /{journey_id}
    fn_update_journey->>fn_validate_trace_id: validate_trace_id()
    fn_update_journey->>fn_validate_transaction_id: validate_transaction_id()
    fn_update_journey->>fn_validate_product_caller: validate_product_caller()
    fn_update_journey->>fn__get_journey_store: _get_journey_store()
    fn_update_journey->>fn_get_journey_state: get_journey_state()
    fn_update_journey->>Domain: UpdateJourneyResponse()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `patch` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:164` |
| 2 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::update_journey` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:165` |
| 3 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:168` |
| 4 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:169` |
| 5 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:170` |
| 6 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:171` |
| 7 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:172` |
| 8 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:175` |
| 9 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:176` |
| 10 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:177` |
| 11 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `info` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:179` |
| 12 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:183` |
| 13 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:187` |
| 14 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `get` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:188` |
| 15 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:190` |
| 16 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:195` |
| 17 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `update` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:208` |
| 18 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::update_journey` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:213` |
| 19 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/models/responses.py::UpdateJourneyResponse` | `src` | yes | 1.00 | `src/execution_service/routers/journeys.py:218` |
| 20 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `warning` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:220` |
| 21 | 1 | `src/execution_service/routers/journeys.py::update_journey` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/journeys.py:221` |
| 22 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 23 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 24 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

---

See also: [API reference](../../api-reference/routes/patch__journey_id.md) — request / response schema, parameters, and OpenAPI fragment.
