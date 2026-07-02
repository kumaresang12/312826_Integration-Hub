# Sequence flow — `GET` `/journeys/{journey_id}/reconnect/stream`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:415` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream`_

6 rendered call-graph hop(s) from `reconnect_journey_stream` (flow has 24 raw step(s) at depths up to 3; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50. Diagram truncated from 16 renderable steps.

**Participants:** Client → API → fn: reconnect_journey_stream → fn: validate_product_caller → fn: validate_transaction_id → fn: validate_trace_id → Module: reinvention_ai_integration_hub → Service: JourneyBuilder → External

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant fn_reconnect_journey_stream as fn: reconnect_journey_stream
    participant fn_validate_product_caller as fn: validate_product_caller
    participant fn_validate_transaction_id as fn: validate_transaction_id
    participant fn_validate_trace_id as fn: validate_trace_id
    participant Module_reinvention_ai_integration_hub as Module: reinvention_ai_integration_hub
    participant Service_JourneyBuilder as Service: JourneyBuilder
    participant External as External

    Client->>API: GET /journeys/{journey_id}/reconnect/stream
    fn_reconnect_journey_stream->>fn_validate_product_caller: validate_product_caller()
    fn_reconnect_journey_stream->>fn_validate_transaction_id: validate_transaction_id()
    fn_reconnect_journey_stream->>fn_validate_trace_id: validate_trace_id()
    fn_reconnect_journey_stream->>Module_reinvention_ai_integration_hub: reconnect_workflow_stream() (?)
    fn_reconnect_journey_stream->>Module_reinvention_ai_integration_hub: StreamingResponse() (?)
    Service_JourneyBuilder->>External: get_execution_service_client()
    API-->>Client: response

    %% confidence per step: [1.0, 1.0, 1.0, 0.5, 0.5, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85]
    %% truncated to 16 rendered steps (flow has 24 raw)
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:415` |
| 2 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:416` |
| 3 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Depends` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:418` |
| 4 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:419` |
| 5 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:420` |
| 6 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:421` |
| 7 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:422` |
| 8 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:425` |
| 9 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:426` |
| 10 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/routers/chat.py:427` |
| 11 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `reconnect_workflow_stream` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:429` |
| 12 | 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `StreamingResponse` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:437` |
| 13 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 14 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 15 | 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 16 | 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6825` |
| 17 | 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6829` |
| 18 | 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::_state_dict_to_workflow` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6834` |
| 19 | 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py::AgentActivityEmitter` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6859` |
| 20 | 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/execution_service/routers/stream.py::stream_journey_events` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6863` |
| 21 | 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py::emit_control_team_event` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6921` |
| 22 | 3 | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/services/execution_service_client.py:511` |
| 23 | 3 | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src/reinvention_ai_integration_hub/services/execution_service_client.py::ExecutionServiceClient` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/services/execution_service_client.py:515` |
| 24 | 3 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src` | yes | 0.70 | `src/execution_service/routers/journeys.py:101` |

---

See also: [API reference](../../api-reference/routes/get__journeys_journey_id_reconnect_stream.md) — request / response schema, parameters, and OpenAPI fragment.
