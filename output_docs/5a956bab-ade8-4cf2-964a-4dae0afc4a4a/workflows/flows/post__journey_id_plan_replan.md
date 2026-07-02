# Sequence flow — `POST` `/{journey_id}/plan/replan`

_Source: `src/execution_service/routers/planning.py:169` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::reject_for_replan`_

6 rendered call-graph hop(s) from `reject_for_replan` (flow has 24 raw step(s) at depths up to 2; 13 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: reject_for_replan → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_execution_client → fn: _get_journey_store → fn: get_journey_state

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_reject_for_replan as fn: reject_for_replan
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_execution_client as fn: _get_execution_client
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn_get_journey_state as fn: get_journey_state

    Client->>API: POST /{journey_id}/plan/replan
    fn_reject_for_replan->>fn_validate_trace_id: validate_trace_id()
    fn_reject_for_replan->>fn_validate_transaction_id: validate_transaction_id()
    fn_reject_for_replan->>fn_validate_product_caller: validate_product_caller()
    fn_reject_for_replan->>fn__get_execution_client: _get_execution_client()
    fn_reject_for_replan->>fn__get_journey_store: _get_journey_store()
    fn_reject_for_replan->>fn_get_journey_state: get_journey_state()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `post` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:169` |
| 2 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py::reject_for_replan` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:170` |
| 3 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:173` |
| 4 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:174` |
| 5 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:175` |
| 6 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:176` |
| 7 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:177` |
| 8 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Body` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:182` |
| 9 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:188` |
| 10 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:189` |
| 11 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:190` |
| 12 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `info` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:192` |
| 13 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:196` |
| 14 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:197` |
| 15 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:200` |
| 16 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:202` |
| 17 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py::reject_for_replan` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:205` |
| 18 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `error` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:209` |
| 19 | 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:210` |
| 20 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 21 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 22 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 23 | 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 0.85 | `src/execution_service/routers/execute.py:41` |
| 24 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:34` |

---

See also: [API reference](../../api-reference/routes/post__journey_id_plan_replan.md) — request / response schema, parameters, and OpenAPI fragment.
