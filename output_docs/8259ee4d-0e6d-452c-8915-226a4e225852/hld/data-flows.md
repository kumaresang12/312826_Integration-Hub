# code-analyser-repo-o8tcn_xw — Data Flows

The system exposes 66 traced request flows, with no middleware layer registered—routing logic and cross-cutting concerns are embedded directly in endpoint handlers. The five highest-confidence flows span agent-to-agent discovery (`/.well-known/agent-card.json`, `/.well-known/agent.json`), multi-region tenant queries (`/api/region/{region}/tenants`, `/api/tenant/{tenant_id}/data`), and streaming journey reconnects (`/journeys/{journey_id}/reconnect/stream`). Each sampled flow executes approximately 24 call-graph hops from entry to terminal leaf, indicating moderate fan-out but no central orchestration layer between the HTTP boundary and domain logic—`get_agent_card_litellm` and `get_well_known_agent_card` both recurse into themselves as their first callee, a pattern that suggests either recursion or tracing artifact rather than explicit layering.

Without middleware registration, authentication, rate-limiting, and telemetry decoration are either absent or inlined within route functions, increasing the side-effect surface at each entry point. The `spikes/SHARED-001/api/main.py` routes touch `region_factory.py::get_region_store`, revealing that region-aware tenant isolation lives one hop below the handler; the lack of a shared gateway or filter chain means each route independently manages region resolution. The streaming reconnect flow similarly invokes its own handler as first callee, reinforcing the pattern of self-contained endpoint logic. For architectural extension—adding circuit breakers, distributed tracing, or tenant context propagation—the absence of a middleware stack presents a composition challenge best addressed at the framework integration layer.

Concrete call sequences, persistence touchpoints, and per-route stack depths appear in the tabular and diagram artifacts below. Environment variable bindings and deployment topology are documented under **Operations / Configuration**; module-level coupling metrics and layering constraints are in **Reference / Codebase Guide**.

_Showing the 5 longest flows of 66 detected._

### `GET /.well-known/agent-card.json`

Entry point: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` · 24 step(s) · confidence 0.60

| Depth | Caller | Callee |
|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `get` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `Card` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `Query` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `get_agent_card` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `HTTPException` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` |
| … | _and 12 more steps_ | |


### `GET /.well-known/agent.json`

Entry point: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` · 24 step(s) · confidence 0.60

| Depth | Caller | Callee |
|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `get` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `Card` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `Query` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `get_agent_card` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `HTTPException` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` |
| … | _and 12 more steps_ | |


### `GET /api/region/{region}/tenants`

Entry point: `spikes/SHARED-001/api/main.py::get_tenants_in_region` · 24 step(s) · confidence 0.60

| Depth | Caller | Callee |
|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `get` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/api/main.py::get_tenants_in_region` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `HTTPException` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `get_all_tenants` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py::get_tenant_data` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` |
| … | _and 12 more steps_ | |


### `GET /api/tenant/{tenant_id}/data`

Entry point: `spikes/SHARED-001/api/main.py::get_tenant_data` · 24 step(s) · confidence 0.60

| Depth | Caller | Callee |
|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `get` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `override` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `region` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` |
| … | _and 12 more steps_ | |


### `GET /journeys/{journey_id}/reconnect/stream`

Entry point: `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` · 24 step(s) · confidence 0.60

| Depth | Caller | Callee |
|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `get` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Depends` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `reconnect_workflow_stream` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `StreamingResponse` |
| … | _and 12 more steps_ | |



---

**Related surfaces.** [Workflows (full sequence diagrams)](../workflows/index.md) · [Reference (per-route detail)](../reference/index.md)
