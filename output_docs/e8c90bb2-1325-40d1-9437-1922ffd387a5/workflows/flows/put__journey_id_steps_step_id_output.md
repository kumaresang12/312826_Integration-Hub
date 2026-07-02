# Sequence flow — `PUT` `/{journey_id}/steps/{step_id}/output`

_Source: `src/execution_service/routers/steps.py:65` · Framework: `fastapi` · Handler: `src/execution_service/routers/steps.py::update_step_output`_

7 rendered call-graph hop(s) from `update_step_output` (flow has 24 raw step(s) at depths up to 2; 14 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: update_step_output → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → fn: get_step_result → Domain

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_update_step_output as fn: update_step_output
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn_get_step_result as fn: get_step_result
    participant Domain as Domain

    Client->>API: PUT /{journey_id}/steps/{step_id}/output
    fn_update_step_output->>fn_validate_trace_id: validate_trace_id()
    fn_update_step_output->>fn_validate_transaction_id: validate_transaction_id()
    fn_update_step_output->>fn_validate_product_caller: validate_product_caller()
    fn_update_step_output->>fn__get_journey_store: _get_journey_store()
    fn_update_step_output->>fn_get_step_result: get_step_result()
    fn_update_step_output->>fn_get_step_result: get_step_result()
    fn_update_step_output->>Domain: StepResultResponse()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `put` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:65` |
| 2 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::update_step_output` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:69` |
| 3 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:73` |
| 4 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:74` |
| 5 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:75` |
| 6 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:76` |
| 7 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:77` |
| 8 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:84` |
| 9 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:85` |
| 10 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:86` |
| 11 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `info` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:88` |
| 12 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:92` |
| 13 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::get_step_result` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:96` |
| 14 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:102` |
| 15 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `warning` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:109` |
| 16 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:110` |
| 17 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::update_step_output` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:117` |
| 18 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `error` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:124` |
| 19 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/steps.py:125` |
| 20 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::get_step_result` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:131` |
| 21 | 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/models/responses.py::StepResultResponse` | `src` | yes | 1.00 | `src/execution_service/routers/steps.py:136` |
| 22 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 23 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 24 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

---

See also: [API reference](../../api-reference/routes/put__journey_id_steps_step_id_output.md) — request / response schema, parameters, and OpenAPI fragment.
