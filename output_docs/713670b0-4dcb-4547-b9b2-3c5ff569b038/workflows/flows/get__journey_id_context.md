# Sequence flow — `GET` `/{journey_id}/context`

_Source: `src/execution_service/routers/context.py:94` · Framework: `fastapi` · Handler: `src/execution_service/routers/context.py::get_workflow_context`_

6 rendered call-graph hop(s) from `get_workflow_context` (flow has 24 raw step(s) at depths up to 1; 15 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 1.00.

**Participants:** Client → API → fn: get_workflow_context → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_journey_store → fn: get_journey_state → fn: get_journey_payload

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_get_workflow_context as fn: get_workflow_context
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_journey_store as fn: _get_journey_store
    participant fn_get_journey_state as fn: get_journey_state
    participant fn_get_journey_payload as fn: get_journey_payload

    Client->>API: GET /{journey_id}/context
    fn_get_workflow_context->>fn_validate_trace_id: validate_trace_id()
    fn_get_workflow_context->>fn_validate_transaction_id: validate_transaction_id()
    fn_get_workflow_context->>fn_validate_product_caller: validate_product_caller()
    fn_get_workflow_context->>fn__get_journey_store: _get_journey_store()
    fn_get_workflow_context->>fn_get_journey_state: get_journey_state()
    fn_get_workflow_context->>fn_get_journey_payload: get_journey_payload()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `get` | `src` | no | 0.50 | `src/execution_service/routers/context.py:94` |
| 2 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::get_workflow_context` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:95` |
| 3 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/context.py:97` |
| 4 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/context.py:98` |
| 5 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/context.py:99` |
| 6 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/context.py:100` |
| 7 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/context.py:101` |
| 8 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:109` |
| 9 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:110` |
| 10 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:111` |
| 11 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `info` | `src` | no | 0.50 | `src/execution_service/routers/context.py:113` |
| 12 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:117` |
| 13 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:120` |
| 14 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `warning` | `src` | no | 0.50 | `src/execution_service/routers/context.py:122` |
| 15 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/context.py:123` |
| 16 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:126` |
| 17 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `warning` | `src` | no | 0.50 | `src/execution_service/routers/context.py:128` |
| 18 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `get` | `src` | no | 0.50 | `src/execution_service/routers/context.py:131` |
| 19 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `isinstance` | `src` | no | 0.50 | `src/execution_service/routers/context.py:131` |
| 20 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `get` | `src` | no | 0.50 | `src/execution_service/routers/context.py:132` |
| 21 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `isinstance` | `src` | no | 0.50 | `src/execution_service/routers/context.py:132` |
| 22 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::_derive_plan_from_context_payload` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:133` |
| 23 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::_count_plan_steps` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:134` |
| 24 | 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::_count_plan_steps` | `src` | yes | 1.00 | `src/execution_service/routers/context.py:135` |

---

See also: [API reference](../../api-reference/routes/get__journey_id_context.md) — request / response schema, parameters, and OpenAPI fragment.
