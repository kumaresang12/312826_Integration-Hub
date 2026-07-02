# code-analyser-repo-hqyadf9e — Data Flows

The system exposes 66 traced request flows; the five shown here represent the deepest call chains (24 steps each) spanning agent discovery, multi-region tenant queries, and journey streaming. Two discovery endpoints—`GET /.well-known/agent-card.json` and `GET /.well-known/agent.json`—both enter through `discovery_service.py` but diverge immediately into `get_agent_card_litellm` and `get_well_known_agent_card`, suggesting protocol-level branching early in the Agent-to-Agent handshake. The multi-region spike flows (`GET /api/region/{region}/tenants` and `GET /api/tenant/{tenant_id}/data`) fan out through `region_factory.py::get_region_store`, implying a factory-based partitioning strategy where tenant isolation and region affinity are resolved before persistence; these deep chains may reflect N+1 queries or cross-store aggregation rather than middleware overhead, given the zero middleware count.

The absence of recorded middleware is noteworthy—either the tracing heuristic missed FastAPI dependency injection layers, or authentication, logging, and tenant context are wired directly into route handlers, increasing the coupling between entry points and cross-cutting concerns. The journey reconnection flow (`GET /journeys/{journey_id}/reconnect/stream`) originates in `routers/chat.py::reconnect_journey_stream` and implies stateful session resumption; the 24-step depth suggests either recursive event sourcing or a long dependency chain to hydrate streaming context. All flows carry 0.6 confidence, reflecting incomplete stack-trace coverage or dynamic dispatch that static analysis cannot resolve.

Concrete sequence diagrams, persistence touchpoints, and external service callouts for these flows are enumerated in **Reference: API Catalog** and **Codebase Guide: Route Handler Structure**.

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
