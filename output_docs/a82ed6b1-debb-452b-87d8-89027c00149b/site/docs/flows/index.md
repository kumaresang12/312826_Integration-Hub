# Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution Documentation — Workflows

<!-- alpha8-narrative:overview -->
## Overview

This page documents 66 request-path workflows captured from the repository's route handlers. Each workflow traces the function calls, database queries, and external service interactions that occur when a specific HTTP endpoint is invoked, helping engineers understand end-to-end request behavior without manually walking through code.

The most complex flows cluster around agent discovery and journey streaming. Routes like `GET /.well-known/agent-card.json` and `GET /journeys/{journey_id}/reconnect/stream` each involve 24 traced steps, reflecting the orchestration needed for agent metadata publishing and long-lived stream reconnection logic. Multi-tenant data endpoints in the `spikes/SHARED-001` namespace—`GET /api/region/{region}/tenants` and `GET /api/tenant/{tenant_id}/data`—also show 24-step sequences, indicating shared infrastructure concerns around tenant resolution and data retrieval.

Use the tables below to drill into individual workflows, compare step counts, and identify which routes touch critical subsystems. Confidence scores of 0.6 indicate moderate static-analysis certainty; some runtime paths may differ based on conditional branching or environment configuration.
<!-- /alpha8-narrative:overview -->
57 sequence diagram(s) rendered out of 66 route(s).
9 route(s) had no actionable flow — see their per-route pages for the raw call-edge audit and an honest gap explanation.

Each row links to a per-route page with a Mermaid `sequenceDiagram` block, participant attribution, and a step-by-step table with file:line citations.

## .well-known

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/.well-known/agent-card.json](get__well_known_agent_card_json.md) | rendered | 13 | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| `GET` | [/.well-known/agent.json](get__well_known_agent_json.md) | rendered | 13 | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |

## api

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/api/journey/compile](post__api_journey_compile.md) | rendered | 8 | 0.50 | `spikes/HUB-002/rest-api/server.py:45` |
| `POST` | [/api/journey/run](post__api_journey_run.md) | rendered | 5 | 0.50 | `spikes/HUB-002/rest-api/server.py:173` |
| `GET` | [/api/journey/status/{runId}](get__api_journey_status_runid.md) | rendered | 2 | 0.50 | `spikes/HUB-002/rest-api/server.py:217` |
| `GET` | [/api/region/{region}/tenants](get__api_region_region_tenants.md) | rendered | 5 | 0.70 | `spikes/SHARED-001/api/main.py:141` |
| `GET` | [/api/tenant/{tenant_id}/data](get__api_tenant_tenant_id_data.md) | rendered | 4 | 0.85 | `spikes/SHARED-001/api/main.py:47` |
| `GET` | [/api/tenant/{tenant_id}/metadata](get__api_tenant_tenant_id_metadata.md) | rendered | 1 | 0.85 | `spikes/SHARED-001/api/main.py:115` |
| `POST` | [/api/test/cross-region-access](post__api_test_cross_region_access.md) | rendered | 7 | 0.85 | `spikes/SHARED-001/api/main.py:170` |

## cache

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/cache/invalidate](post__cache_invalidate.md) | rendered | 2 | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:448` |

## completions

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/completions](post__completions.md) | rendered | 11 | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| `POST` | [/completions/stream](post__completions_stream.md) | rendered | 11 | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:282` |

## context

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/{journey_id}/context](get__journey_id_context.md) | rendered | 6 | 1.00 | `src/execution_service/routers/context.py:94` |

## example

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/example](get__example.md) | rendered | 4 | 0.50 | `src/execution_service/utils/validation.py:100` |
| `GET` | [/example](get__example.md) | rendered | 4 | 0.50 | `src/reinvention_ai_integration_hub/utils/validation.py:103` |

## execute

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/{journey_id}/execute/stream](post__journey_id_execute_stream.md) | rendered | 9 | 0.50 | `src/execution_service/routers/execute.py:177` |

## execution

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/execution/health](get__execution_health.md) | no actionable flow | 0 | — | `src/execution_service/routers/health.py:10` |

## get

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/get/{tenant_id}](get__get_tenant_id.md) | no actionable flow | 0 | — | `spikes/SHARED-002/services/memory/main.py:34` |

## health

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/health](get__health.md) | rendered | 1 | 0.50 | `spikes/HUB-002/rest-api/server.py:231` |
| `GET` | [/health](get__health.md) | rendered | 1 | 0.50 | `spikes/SHARED-002/services/hub/main.py:20` |
| `GET` | [/health](get__health.md) | rendered | 1 | 0.50 | `spikes/SHARED-002/services/memory/main.py:20` |
| `GET` | [/health](get__health.md) | rendered | 1 | 0.50 | `src/reinvention_ai_integration_hub/routers/health.py:28` |
| `GET` | [/health](get__health.md) | rendered | 1 | 0.50 | `tests/agent_registry_app.py:118` |

## input

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/{journey_id}/input](post__journey_id_input.md) | rendered | 6 | 0.50 | `src/execution_service/routers/input.py:24` |

## journey

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/journey](post__journey.md) | rendered | 1 | 0.50 | `spikes/SHARED-002/services/hub/main.py:25` |

## journeys

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/journeys/{journey_id}/reconnect/stream](get__journeys_journey_id_reconnect_stream.md) | rendered | 6 | 0.50 | `src/reinvention_ai_integration_hub/routers/chat.py:415` |

## models

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/models](get__models.md) | rendered | 5 | 0.50 | `src/reinvention_ai_integration_hub/routers/models.py:22` |

## payload

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/{journey_id}/payload](get__journey_id_payload.md) | rendered | 6 | 0.85 | `src/execution_service/routers/journeys.py:132` |

## plan

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/{journey_id}/plan/approve](post__journey_id_plan_approve.md) | rendered | 7 | 1.00 | `src/execution_service/routers/planning.py:74` |
| `POST` | [/{journey_id}/plan/attach](post__journey_id_plan_attach.md) | rendered | 6 | 0.50 | `src/execution_service/routers/planning.py:31` |
| `POST` | [/{journey_id}/plan/complete](post__journey_id_plan_complete.md) | rendered | 6 | 0.85 | `src/execution_service/routers/planning.py:305` |
| `POST` | [/{journey_id}/plan/indicative-context](post__journey_id_plan_indicative_context.md) | rendered | 6 | 1.00 | `src/execution_service/routers/planning.py:262` |
| `POST` | [/{journey_id}/plan/reject](post__journey_id_plan_reject.md) | rendered | 6 | 0.85 | `src/execution_service/routers/planning.py:134` |
| `POST` | [/{journey_id}/plan/replan](post__journey_id_plan_replan.md) | rendered | 6 | 1.00 | `src/execution_service/routers/planning.py:169` |
| `POST` | [/{journey_id}/plan/thinking-state](post__journey_id_plan_thinking_state.md) | rendered | 6 | 1.00 | `src/execution_service/routers/planning.py:215` |

## steps

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/{journey_id}/steps/{step_id}](get__journey_id_steps_step_id.md) | rendered | 6 | 0.85 | `src/execution_service/routers/steps.py:20` |
| `PUT` | [/{journey_id}/steps/{step_id}/output](put__journey_id_steps_step_id_output.md) | rendered | 7 | 1.00 | `src/execution_service/routers/steps.py:65` |

## store

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `POST` | [/store](post__store.md) | no actionable flow | 0 | — | `spikes/SHARED-002/services/memory/main.py:25` |

## stream

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/{journey_id}/stream](get__journey_id_stream.md) | rendered | 8 | 0.50 | `src/execution_service/routers/stream.py:26` |

## untagged

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/](get.md) | rendered | 1 | 1.00 | `spikes/HUB-002/rest-api/server.py:237` |
| `GET` | [/](get.md) | rendered | 1 | 1.00 | `spikes/SHARED-001/api/main.py:37` |
| `GET` | [/](get.md) | rendered | 1 | 1.00 | `src/reinvention_ai_integration_hub/routers/health.py:12` |
| `GET` | [/](get.md) | rendered | 1 | 1.00 | `tests/agent_registry_app.py:92` |
| `DELETE` | [/{agent_id}](delete__agent_id.md) | rendered | 1 | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| `GET` | [/{agent_id}](get__agent_id.md) | rendered | 2 | 0.50 | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| `PATCH` | [/{agent_id}](patch__agent_id.md) | rendered | 3 | 1.00 | `src/reinvention_ai_integration_hub/routers/agents.py:183` |
| `GET` | [/{chat_id}](get__chat_id.md) | rendered | 1 | 1.00 | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| `DELETE` | [/{journey_id}](delete__journey_id.md) | rendered | 6 | 0.85 | `src/execution_service/routers/journeys.py:227` |
| `GET` | [/{journey_id}](get__journey_id.md) | rendered | 6 | 0.85 | `src/execution_service/routers/journeys.py:100` |
| `PATCH` | [/{journey_id}](patch__journey_id.md) | rendered | 6 | 1.00 | `src/execution_service/routers/journeys.py:164` |

## v1

| Method | Path | Status | Hops | Weakest conf. | Source |
|---|---|---|---|---|---|
| `GET` | [/v1/a2a/agents](get__v1_a2a_agents.md) | rendered | 9 | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| `GET` | [/v1/a2a/agents/{agent_id}](get__v1_a2a_agents_agent_id.md) | rendered | 13 | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| `GET` | [/v1/a2a/agents/{agent_id}/skills](get__v1_a2a_agents_agent_id_skills.md) | rendered | 13 | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |
| `POST` | [/v1/a2a/match/skills](post__v1_a2a_match_skills.md) | rendered | 9 | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| `GET` | [/v1/agents](get__v1_agents.md) | rendered | 8 | 0.50 | `tests/agent_registry_app.py:133` |
| `POST` | [/v1/agents](post__v1_agents.md) | no actionable flow | 0 | — | `tests/agent_registry_app.py:219` |
| `POST` | [/v1/agents/cache/invalidate](post__v1_agents_cache_invalidate.md) | no actionable flow | 0 | — | `tests/agent_registry_app.py:349` |
| `GET` | [/v1/agents/cache/stats](get__v1_agents_cache_stats.md) | no actionable flow | 0 | — | `tests/agent_registry_app.py:335` |
| `GET` | [/v1/agents/type/framework](get__v1_agents_type_framework.md) | rendered | 2 | 0.50 | `tests/agent_registry_app.py:202` |
| `GET` | [/v1/agents/type/hyperscalar](get__v1_agents_type_hyperscalar.md) | rendered | 2 | 0.50 | `tests/agent_registry_app.py:185` |
| `DELETE` | [/v1/agents/{agent_id}](delete__v1_agents_agent_id.md) | no actionable flow | 0 | — | `tests/agent_registry_app.py:266` |
| `GET` | [/v1/agents/{agent_id}](get__v1_agents_agent_id.md) | no actionable flow | 0 | — | `tests/agent_registry_app.py:162` |
| `PATCH` | [/v1/agents/{agent_id}](patch__v1_agents_agent_id.md) | rendered | 1 | 0.50 | `tests/agent_registry_app.py:241` |
| `POST` | [/v1/agents/{agent_id}/activate](post__v1_agents_agent_id_activate.md) | no actionable flow | 0 | — | `tests/agent_registry_app.py:312` |
| `POST` | [/v1/agents/{agent_id}/deactivate](post__v1_agents_agent_id_deactivate.md) | rendered | 1 | 0.50 | `tests/agent_registry_app.py:289` |
| `POST` | [/v1/workflows/match](post__v1_workflows_match.md) | rendered | 9 | 0.50 | `tests/agent_registry_app.py:364` |
