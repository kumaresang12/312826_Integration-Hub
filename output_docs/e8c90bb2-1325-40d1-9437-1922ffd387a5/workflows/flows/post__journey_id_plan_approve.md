# Sequence flow — `POST` `/{journey_id}/plan/approve`

_Source: `src/execution_service/routers/planning.py:74` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::approve_plan`_

7 rendered call-graph hop(s) from `approve_plan` (flow has 24 raw step(s) at depths up to 1; 17 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: approve_plan → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_execution_client → fn: _get_journey_store → fn: get_journey_state

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_approve_plan as fn: approve_plan
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_execution_client as fn: _get_execution_client
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn_get_journey_state as fn: get_journey_state

    Client->>API: POST /{journey_id}/plan/approve
    fn_approve_plan->>fn_validate_trace_id: validate_trace_id()
    fn_approve_plan->>fn_validate_transaction_id: validate_transaction_id()
    fn_approve_plan->>fn_validate_product_caller: validate_product_caller()
    fn_approve_plan->>fn__get_execution_client: _get_execution_client()
    fn_approve_plan->>fn__get_journey_store: _get_journey_store()
    fn_approve_plan->>fn_get_journey_state: get_journey_state()
    fn_approve_plan->>fn_get_journey_state: get_journey_state()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `post` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:74` |
| 2 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py::approve_plan` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:75` |
| 3 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:77` |
| 4 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:78` |
| 5 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:79` |
| 6 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:80` |
| 7 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:81` |
| 8 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:84` |
| 9 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:85` |
| 10 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:86` |
| 11 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `info` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:88` |
| 12 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:92` |
| 13 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:93` |
| 14 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:96` |
| 15 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:100` |
| 16 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `get` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:102` |
| 17 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `in` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:103` |
| 18 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:104` |
| 19 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py::approve_plan` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:113` |
| 20 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `error` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:115` |
| 21 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:116` |
| 22 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:119` |
| 23 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `get` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:122` |
| 24 | 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:123` |

---

See also: [API reference](../../api-reference/routes/post__journey_id_plan_approve.md) — request / response schema, parameters, and OpenAPI fragment.
