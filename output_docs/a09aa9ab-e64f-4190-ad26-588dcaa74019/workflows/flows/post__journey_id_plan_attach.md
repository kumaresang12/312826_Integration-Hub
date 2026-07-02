# Sequence flow — `POST` `/{journey_id}/plan/attach`

_Source: `src/execution_service/routers/planning.py:31` · Framework: `fastapi` · Handler: `src/execution_service/routers/planning.py::attach_plan`_

6 rendered call-graph hop(s) from `attach_plan` (flow has 24 raw step(s) at depths up to 2; 12 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → fn: attach_plan → Module: execution_service → fn: validate_trace_id → fn: validate_transaction_id → fn: validate_product_caller → fn: _get_execution_client → fn: _get_journey_store

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_attach_plan as fn: attach_plan
    participant Module_execution_service as Module: execution_service
    participant fn_validate_trace_id as fn: validate_trace_id
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn__get_execution_client as fn: _get_execution_client
    participant fn__get_journey_store as fn: _get_journey_store

    Client->>API: POST /{journey_id}/plan/attach
    fn_attach_plan->>Module_execution_service: payload() (?)
    fn_attach_plan->>fn_validate_trace_id: validate_trace_id()
    fn_attach_plan->>fn_validate_transaction_id: validate_transaction_id()
    fn_attach_plan->>fn_validate_product_caller: validate_product_caller()
    fn_attach_plan->>fn__get_execution_client: _get_execution_client()
    fn_attach_plan->>fn__get_journey_store: _get_journey_store()
    API-->>Client: response

    %% confidence per step: [0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `post` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:31` |
| 2 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py::attach_plan` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:32` |
| 3 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:35` |
| 4 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:36` |
| 5 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:37` |
| 6 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:38` |
| 7 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:39` |
| 8 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `payload` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:46` |
| 9 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:48` |
| 10 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:49` |
| 11 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:50` |
| 12 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `info` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:52` |
| 13 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:56` |
| 14 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:57` |
| 15 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:61` |
| 16 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:63` |
| 17 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py::attach_plan` | `src` | yes | 1.00 | `src/execution_service/routers/planning.py:66` |
| 18 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `error` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:68` |
| 19 | 1 | `src/execution_service/routers/planning.py::attach_plan` | `HTTPException` | `src` | no | 0.50 | `src/execution_service/routers/planning.py:69` |
| 20 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 21 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 22 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 23 | 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src` | yes | 0.85 | `src/execution_service/routers/execute.py:41` |
| 24 | 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src` | yes | 0.85 | `src/execution_service/routers/journeys.py:34` |

---

See also: [API reference](../../api-reference/routes/post__journey_id_plan_attach.md) — request / response schema, parameters, and OpenAPI fragment.
