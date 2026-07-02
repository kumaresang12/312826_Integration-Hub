# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Auth summary

Distribution of authentication mechanisms across the API surface. Detected from each handler's decorator / dependency / middleware (see `RouteAuth.evidence` in the static-analysis artifact for the concrete file:line that triggered the classification).

## Protection ratio

- **0** of 66 routes require auth.
- **66** are explicitly open (no auth detected).

## Unauthenticated routes

Routes that the scanner could not match against any auth decorator / dependency / middleware. Verify each one is intentionally public — health checks, OAuth callback URLs, and documentation endpoints belong here; user-data routes do not.

| Method | Path | Source |
|---|---|---|
| `GET` | [`/`](../api/get.md) | `spikes/HUB-002/rest-api/server.py:237` |
| `GET` | [`/`](../api/get.md) | `spikes/SHARED-001/api/main.py:37` |
| `GET` | [`/`](../api/get.md) | `src/reinvention_ai_integration_hub/routers/health.py:12` |
| `GET` | [`/`](../api/get.md) | `tests/agent_registry_app.py:92` |
| `GET` | [`/.well-known/agent-card.json`](../api/get__well_known_agent_card_json.md) | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| `GET` | [`/.well-known/agent.json`](../api/get__well_known_agent_json.md) | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |
| `POST` | [`/api/journey/compile`](../api/post__api_journey_compile.md) | `spikes/HUB-002/rest-api/server.py:45` |
| `POST` | [`/api/journey/run`](../api/post__api_journey_run.md) | `spikes/HUB-002/rest-api/server.py:173` |
| `GET` | [`/api/journey/status/{runId}`](../api/get__api_journey_status_runid.md) | `spikes/HUB-002/rest-api/server.py:217` |
| `GET` | [`/api/region/{region}/tenants`](../api/get__api_region_region_tenants.md) | `spikes/SHARED-001/api/main.py:141` |
| `GET` | [`/api/tenant/{tenant_id}/data`](../api/get__api_tenant_tenant_id_data.md) | `spikes/SHARED-001/api/main.py:47` |
| `GET` | [`/api/tenant/{tenant_id}/metadata`](../api/get__api_tenant_tenant_id_metadata.md) | `spikes/SHARED-001/api/main.py:115` |
| `POST` | [`/api/test/cross-region-access`](../api/post__api_test_cross_region_access.md) | `spikes/SHARED-001/api/main.py:170` |
| `POST` | [`/cache/invalidate`](../api/post__cache_invalidate.md) | `src/reinvention_ai_integration_hub/routers/chat.py:448` |
| `POST` | [`/completions`](../api/post__completions.md) | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| `POST` | [`/completions/stream`](../api/post__completions_stream.md) | `src/reinvention_ai_integration_hub/routers/chat.py:282` |
| `GET` | [`/example`](../api/get__example.md) | `src/execution_service/utils/validation.py:100` |
| `GET` | [`/example`](../api/get__example.md) | `src/reinvention_ai_integration_hub/utils/validation.py:103` |
| `GET` | [`/execution/health`](../api/get__execution_health.md) | `src/execution_service/routers/health.py:10` |
| `GET` | [`/get/{tenant_id}`](../api/get__get_tenant_id.md) | `spikes/SHARED-002/services/memory/main.py:34` |
| `GET` | [`/health`](../api/get__health.md) | `spikes/HUB-002/rest-api/server.py:231` |
| `GET` | [`/health`](../api/get__health.md) | `spikes/SHARED-002/services/hub/main.py:20` |
| `GET` | [`/health`](../api/get__health.md) | `spikes/SHARED-002/services/memory/main.py:20` |
| `GET` | [`/health`](../api/get__health.md) | `src/reinvention_ai_integration_hub/routers/health.py:28` |
| `GET` | [`/health`](../api/get__health.md) | `tests/agent_registry_app.py:118` |
| `POST` | [`/journey`](../api/post__journey.md) | `spikes/SHARED-002/services/hub/main.py:25` |
| `GET` | [`/journeys/{journey_id}/reconnect/stream`](../api/get__journeys_journey_id_reconnect_stream.md) | `src/reinvention_ai_integration_hub/routers/chat.py:415` |
| `GET` | [`/models`](../api/get__models.md) | `src/reinvention_ai_integration_hub/routers/models.py:22` |
| `POST` | [`/store`](../api/post__store.md) | `spikes/SHARED-002/services/memory/main.py:25` |
| `GET` | [`/v1/a2a/agents`](../api/get__v1_a2a_agents.md) | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| `GET` | [`/v1/a2a/agents/{agent_id}`](../api/get__v1_a2a_agents_agent_id.md) | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| `GET` | [`/v1/a2a/agents/{agent_id}/skills`](../api/get__v1_a2a_agents_agent_id_skills.md) | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |
| `POST` | [`/v1/a2a/match/skills`](../api/post__v1_a2a_match_skills.md) | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| `GET` | [`/v1/agents`](../api/get__v1_agents.md) | `tests/agent_registry_app.py:133` |
| `POST` | [`/v1/agents`](../api/post__v1_agents.md) | `tests/agent_registry_app.py:219` |
| `POST` | [`/v1/agents/cache/invalidate`](../api/post__v1_agents_cache_invalidate.md) | `tests/agent_registry_app.py:349` |
| `GET` | [`/v1/agents/cache/stats`](../api/get__v1_agents_cache_stats.md) | `tests/agent_registry_app.py:335` |
| `GET` | [`/v1/agents/type/framework`](../api/get__v1_agents_type_framework.md) | `tests/agent_registry_app.py:202` |
| `GET` | [`/v1/agents/type/hyperscalar`](../api/get__v1_agents_type_hyperscalar.md) | `tests/agent_registry_app.py:185` |
| `DELETE` | [`/v1/agents/{agent_id}`](../api/delete__v1_agents_agent_id.md) | `tests/agent_registry_app.py:266` |
| `GET` | [`/v1/agents/{agent_id}`](../api/get__v1_agents_agent_id.md) | `tests/agent_registry_app.py:162` |
| `PATCH` | [`/v1/agents/{agent_id}`](../api/patch__v1_agents_agent_id.md) | `tests/agent_registry_app.py:241` |
| `POST` | [`/v1/agents/{agent_id}/activate`](../api/post__v1_agents_agent_id_activate.md) | `tests/agent_registry_app.py:312` |
| `POST` | [`/v1/agents/{agent_id}/deactivate`](../api/post__v1_agents_agent_id_deactivate.md) | `tests/agent_registry_app.py:289` |
| `POST` | [`/v1/workflows/match`](../api/post__v1_workflows_match.md) | `tests/agent_registry_app.py:364` |
| `DELETE` | [`/{agent_id}`](../api/delete__agent_id.md) | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| `GET` | [`/{agent_id}`](../api/get__agent_id.md) | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| `PATCH` | [`/{agent_id}`](../api/patch__agent_id.md) | `src/reinvention_ai_integration_hub/routers/agents.py:183` |
| `GET` | [`/{chat_id}`](../api/get__chat_id.md) | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| `DELETE` | [`/{journey_id}`](../api/delete__journey_id.md) | `src/execution_service/routers/journeys.py:227` |
| `GET` | [`/{journey_id}`](../api/get__journey_id.md) | `src/execution_service/routers/journeys.py:100` |
| `PATCH` | [`/{journey_id}`](../api/patch__journey_id.md) | `src/execution_service/routers/journeys.py:164` |
| `GET` | [`/{journey_id}/context`](../api/get__journey_id_context.md) | `src/execution_service/routers/context.py:94` |
| `POST` | [`/{journey_id}/execute/stream`](../api/post__journey_id_execute_stream.md) | `src/execution_service/routers/execute.py:177` |
| `POST` | [`/{journey_id}/input`](../api/post__journey_id_input.md) | `src/execution_service/routers/input.py:24` |
| `GET` | [`/{journey_id}/payload`](../api/get__journey_id_payload.md) | `src/execution_service/routers/journeys.py:132` |
| `POST` | [`/{journey_id}/plan/approve`](../api/post__journey_id_plan_approve.md) | `src/execution_service/routers/planning.py:74` |
| `POST` | [`/{journey_id}/plan/attach`](../api/post__journey_id_plan_attach.md) | `src/execution_service/routers/planning.py:31` |
| `POST` | [`/{journey_id}/plan/complete`](../api/post__journey_id_plan_complete.md) | `src/execution_service/routers/planning.py:305` |
| `POST` | [`/{journey_id}/plan/indicative-context`](../api/post__journey_id_plan_indicative_context.md) | `src/execution_service/routers/planning.py:262` |
| `POST` | [`/{journey_id}/plan/reject`](../api/post__journey_id_plan_reject.md) | `src/execution_service/routers/planning.py:134` |
| `POST` | [`/{journey_id}/plan/replan`](../api/post__journey_id_plan_replan.md) | `src/execution_service/routers/planning.py:169` |
| `POST` | [`/{journey_id}/plan/thinking-state`](../api/post__journey_id_plan_thinking_state.md) | `src/execution_service/routers/planning.py:215` |
| `GET` | [`/{journey_id}/steps/{step_id}`](../api/get__journey_id_steps_step_id.md) | `src/execution_service/routers/steps.py:20` |
| `PUT` | [`/{journey_id}/steps/{step_id}/output`](../api/put__journey_id_steps_step_id_output.md) | `src/execution_service/routers/steps.py:65` |
| `GET` | [`/{journey_id}/stream`](../api/get__journey_id_stream.md) | `src/execution_service/routers/stream.py:26` |
