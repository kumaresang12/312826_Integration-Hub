# code-analyser-repo-5_vr8tho — Data Flows

This page dissects the five most trafficked request paths through the system, from HTTP entry point to persistence and back. With no middleware stack registered, these flows expose raw routing logic: each entry function handles its own authentication, validation, and error boundaries before fanning out to downstream services. The substrate captures 66 distinct flows; the subset here — ranging from agent-card discovery (`GET /.well-known/agent-card.json` → `get_agent_card_litellm`) to journey reconnection (`GET /journeys/{journey_id}/reconnect/stream`) — represents both the A2A agent-matching surface and the multi-region tenant query spike under `SHARED-001`.

Two patterns emerge from the step counts and first-callee lists. Discovery endpoints like `get_well_known_agent_card` exhibit tight call graphs with minimal fan-out, suggesting self-contained JSON assembly. In contrast, `get_tenants_in_region` immediately delegates to `region_factory.get_region_store`, establishing a layered persistence abstraction. The confidence score of 0.6 across all flows signals incomplete instrumentation or dynamic dispatch that static analysis cannot fully resolve; treat these as representative samples rather than exhaustive traces.

The absence of middleware means cross-cutting concerns — rate limiting, telemetry, tenant isolation — live either in each route handler or in shared utilities invoked explicitly. For the concrete handler signatures, dependency injection patterns, and database client instantiation points, consult the **Codebase Guide** and the route-by-route breakdown in **Reference**.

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
