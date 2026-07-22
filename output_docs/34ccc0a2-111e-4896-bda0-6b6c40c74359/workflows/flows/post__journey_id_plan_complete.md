# Sequence flow — `POST` `/{journey_id}/plan/complete`

_Source: `src/execution_service/routers/planning.py:305` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::complete_planning`_

6 rendered call-graph hop(s) from `complete_planning` (flow has 24 raw step(s) at depths up to 2; 12 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.85.

**Participants:** Client → API → fn: complete_planning → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_execution_client → fn: _get_journey_store → fn: get_journey_state

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_complete_planning as fn: complete_planning
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_execution_client as fn: _get_execution_client
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn_get_journey_state as fn: get_journey_state

    Client->>API: POST /{journey_id}/plan/complete
    fn_complete_planning->>fn_validate_trace_id: validate_trace_id()
    fn_complete_planning->>fn_validate_transaction_id: validate_transaction_id()
    fn_complete_planning->>fn_validate_product_caller: validate_product_caller()
    fn_complete_planning->>fn__get_execution_client: _get_execution_client()
    fn_complete_planning->>fn__get_journey_store: _get_journey_store()
    fn_complete_planning->>fn_get_journey_state: get_journey_state()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.85]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `post` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:305` |
| 2 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py::complete_planning` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:306` |
| 3 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:308` |
| 4 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:309` |
| 5 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:310` |
| 6 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:311` |
| 7 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:312` |
| 8 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:315` |
| 9 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:316` |
| 10 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:317` |
| 11 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `info` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:319` |
| 12 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:323` |
| 13 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:324` |
| 14 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:327` |
| 15 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:329` |
| 16 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py::complete_planning` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:332` |
| 17 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `error` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:334` |
| 18 | 1 | `src/execution_service/routers/planning.py::complete_planning` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:335` |
| 19 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 20 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 21 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 22 | 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 0.85 | `src/execution_service/routers/execute.py:42` |
| 23 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:34` |
| 24 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:37` |

---

See also: [API reference](../../api-reference/routes/post__journey_id_plan_complete.md) — request / response schema, parameters, and OpenAPI fragment.
