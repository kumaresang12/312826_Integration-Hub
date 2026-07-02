# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — API Reference

<!-- alpha8-narrative:overview -->
## Overview

This page documents the complete HTTP API surface exposed by the FastAPI application, covering all 66 endpoints available to integrators and client applications. The API serves both operational monitoring and core business workflows, ranging from simple health checks to complex journey orchestration.

Two key endpoint families anchor the interface: the journey compilation and execution routes (`/api/journey/compile`, `/api/journey/run`, and `/api/journey/status/{runId}`) handle the full lifecycle of user journeys from definition through status polling, while the tenant and region data routes (`/api/region/{region}/tenants`, `/api/tenant/{tenant_id}/data`) provide access to multi-tenant configuration and operational data. The `/health` endpoint supports standard uptime monitoring and readiness probes.

Each entry in the tables below specifies the HTTP method, full path with parameters, and the source location where the route handler is defined. Use this reference to understand request signatures, path parameters, and which modules own each endpoint.
<!-- /alpha8-narrative:overview -->
66 endpoints across 21 tag(s). OpenAPI 3.1 spec at [`openapi.yaml`](openapi.yaml).

## .well-known

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/.well-known/agent-card.json`](routes/get__well_known_agent_card_json.md) | LiteLLM-compatible A2A discovery endpoint. | — | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| `GET` | [`/.well-known/agent.json`](routes/get__well_known_agent_json.md) | A2A standard discovery endpoint. | — | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |

## api

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/api/journey/compile`](routes/post__api_journey_compile.md) | Compile and validate a journey definition. | — | `spikes/HUB-002/rest-api/server.py:45` |
| `POST` | [`/api/journey/run`](routes/post__api_journey_run.md) | Execute a journey. Starts execution in background and returns immediately. | — | `spikes/HUB-002/rest-api/server.py:173` |
| `GET` | [`/api/journey/status/{runId}`](routes/get__api_journey_status_runid.md) | Get the current status of a journey run. | — | `spikes/HUB-002/rest-api/server.py:217` |
| `GET` | [`/api/region/{region}/tenants`](routes/get__api_region_region_tenants.md) | Get all tenants in a specific region. | — | `spikes/SHARED-001/api/main.py:141` |
| `GET` | [`/api/tenant/{tenant_id}/data`](routes/get__api_tenant_tenant_id_data.md) | Get tenant data - automatically routed to correct region. | — | `spikes/SHARED-001/api/main.py:47` |
| `GET` | [`/api/tenant/{tenant_id}/metadata`](routes/get__api_tenant_tenant_id_metadata.md) | Get tenant metadata (accessible from any region). | — | `spikes/SHARED-001/api/main.py:115` |
| `POST` | [`/api/test/cross-region-access`](routes/post__api_test_cross_region_access.md) | Test endpoint to attempt cross-region access (should fail). | — | `spikes/SHARED-001/api/main.py:170` |

## cache

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/cache/invalidate`](routes/post__cache_invalidate.md) | Invalidate Redis cache entries for chat completions. | — | `src/reinvention_ai_integration_hub/routers/chat.py:448` |

## completions

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/completions`](routes/post__completions.md) | Create chat completion with MCP backend. | — | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| `POST` | [`/completions/stream`](routes/post__completions_stream.md) | Create streaming chat completion with MCP backend (Server-Sent Events). | — | `src/reinvention_ai_integration_hub/routers/chat.py:282` |

## context

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/{journey_id}/context`](routes/get__journey_id_context.md) | Return the full workflow context for Workflow Ask Mode Q&A. | — | `src/execution_service/routers/context.py:94` |

## example

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/example`](routes/get__example.md) | FastAPI dependency that validates optional tracing headers. | — | `src/execution_service/utils/validation.py:100` |
| `GET` | [`/example`](routes/get__example.md) | FastAPI dependency that validates optional tracing headers. | — | `src/reinvention_ai_integration_hub/utils/validation.py:103` |

## execute

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/{journey_id}/execute/stream`](routes/post__journey_id_execute_stream.md) | Execute a journey with real-time SSE event streaming. | — | `src/execution_service/routers/execute.py:177` |

## execution

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/execution/health`](routes/get__execution_health.md) | Health check endpoint for the Execution Service. | — | `src/execution_service/routers/health.py:10` |

## get

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/get/{tenant_id}`](routes/get__get_tenant_id.md) | — | — | `spikes/SHARED-002/services/memory/main.py:34` |

## health

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/health`](routes/get__health.md) | Health check endpoint. | — | `spikes/HUB-002/rest-api/server.py:231` |
| `GET` | [`/health`](routes/get__health.md) | — | — | `spikes/SHARED-002/services/hub/main.py:20` |
| `GET` | [`/health`](routes/get__health.md) | — | — | `spikes/SHARED-002/services/memory/main.py:20` |
| `GET` | [`/health`](routes/get__health.md) | Health check endpoint. | — | `src/reinvention_ai_integration_hub/routers/health.py:28` |
| `GET` | [`/health`](routes/get__health.md) | Health check endpoint | — | `tests/agent_registry_app.py:118` |

## input

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/{journey_id}/input`](routes/post__journey_id_input.md) | Send input/approval to a running journey execution. | — | `src/execution_service/routers/input.py:24` |

## journey

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/journey`](routes/post__journey.md) | Sample end-to-end journey: | — | `spikes/SHARED-002/services/hub/main.py:25` |

## journeys

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/journeys/{journey_id}/reconnect/stream`](routes/get__journeys_journey_id_reconnect_stream.md) | Reconnect to an executing or completed journey and replay execution events + PPT | — | `src/reinvention_ai_integration_hub/routers/chat.py:415` |

## models

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/models`](routes/get__models.md) | Return the list of models available to this tenant. | — | `src/reinvention_ai_integration_hub/routers/models.py:22` |

## payload

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/{journey_id}/payload`](routes/get__journey_id_payload.md) | Retrieve the workflow payload persisted via Create Journey or Update Journey. | — | `src/execution_service/routers/journeys.py:132` |

## plan

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/{journey_id}/plan/approve`](routes/post__journey_id_plan_approve.md) | Approve the plan — advance from THINKING/PLAN_READY to APPROVED. | — | `src/execution_service/routers/planning.py:74` |
| `POST` | [`/{journey_id}/plan/attach`](routes/post__journey_id_plan_attach.md) | Attach plan + execution payload to the journey and advance to PLAN_READY. | — | `src/execution_service/routers/planning.py:31` |
| `POST` | [`/{journey_id}/plan/complete`](routes/post__journey_id_plan_complete.md) | Mark planning as COMPLETE after all execution steps finish. | — | `src/execution_service/routers/planning.py:305` |
| `POST` | [`/{journey_id}/plan/indicative-context`](routes/post__journey_id_plan_indicative_context.md) | Persist indicative journey metadata in workflow state for retrieval decisions. | — | `src/execution_service/routers/planning.py:262` |
| `POST` | [`/{journey_id}/plan/reject`](routes/post__journey_id_plan_reject.md) | Reject the plan — revert from PLAN_READY to THINKING. | — | `src/execution_service/routers/planning.py:134` |
| `POST` | [`/{journey_id}/plan/replan`](routes/post__journey_id_plan_replan.md) | Reject plan with clarification notes — revert to THINKING. | — | `src/execution_service/routers/planning.py:169` |
| `POST` | [`/{journey_id}/plan/thinking-state`](routes/post__journey_id_plan_thinking_state.md) | Update clarification metadata without changing status. | — | `src/execution_service/routers/planning.py:215` |

## steps

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/{journey_id}/steps/{step_id}`](routes/get__journey_id_steps_step_id.md) | Get result and execution details for a specific step. | — | `src/execution_service/routers/steps.py:20` |
| `PUT` | [`/{journey_id}/steps/{step_id}/output`](routes/put__journey_id_steps_step_id_output.md) | Update a completed step's output text. | — | `src/execution_service/routers/steps.py:65` |

## store

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `POST` | [`/store`](routes/post__store.md) | — | — | `spikes/SHARED-002/services/memory/main.py:25` |

## stream

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/{journey_id}/stream`](routes/get__journey_id_stream.md) | Connect to a real-time journey event stream (read-only observer). | — | `src/execution_service/routers/stream.py:26` |

## untagged

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/`](routes/get.md) | Root endpoint with API information. | — | `spikes/HUB-002/rest-api/server.py:237` |
| `GET` | [`/`](routes/get.md) | Root endpoint. | — | `spikes/SHARED-001/api/main.py:37` |
| `GET` | [`/`](routes/get.md) | API information endpoint. | — | `src/reinvention_ai_integration_hub/routers/health.py:12` |
| `GET` | [`/`](routes/get.md) | API information endpoint | — | `tests/agent_registry_app.py:92` |
| `DELETE` | [`/{agent_id}`](routes/delete__agent_id.md) | Permanently delete an agent from the registry by agent_id. | — | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| `GET` | [`/{agent_id}`](routes/get__agent_id.md) | Return full agent details for a given agent_id. | — | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| `PATCH` | [`/{agent_id}`](routes/patch__agent_id.md) | Enable or disable an agent by agent_id. | — | `src/reinvention_ai_integration_hub/routers/agents.py:183` |
| `GET` | [`/{chat_id}`](routes/get__chat_id.md) | Poll for evaluation results for a given chat session. | — | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| `DELETE` | [`/{journey_id}`](routes/delete__journey_id.md) | Gracefully cancel a running journey execution. | — | `src/execution_service/routers/journeys.py:227` |
| `GET` | [`/{journey_id}`](routes/get__journey_id.md) | Get current journey execution state. | — | `src/execution_service/routers/journeys.py:100` |
| `PATCH` | [`/{journey_id}`](routes/patch__journey_id.md) | Update an existing journey workflow with a new payload. | — | `src/execution_service/routers/journeys.py:164` |

## v1

| Method | Path | Summary | Auth | Source |
|---|---|---|---|---|
| `GET` | [`/v1/a2a/agents`](routes/get__v1_a2a_agents.md) | Discover agents based on A2A criteria. | — | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| `GET` | [`/v1/a2a/agents/{agent_id}`](routes/get__v1_a2a_agents_agent_id.md) | Get the A2A Agent Card for a specific agent by ID. | — | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| `GET` | [`/v1/a2a/agents/{agent_id}/skills`](routes/get__v1_a2a_agents_agent_id_skills.md) | Get the skills for a specific agent. | — | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |
| `POST` | [`/v1/a2a/match/skills`](routes/post__v1_a2a_match_skills.md) | Find agents that match the specified skill requirements. | — | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| `GET` | [`/v1/agents`](routes/get__v1_agents.md) | Get all agents from the registry | — | `tests/agent_registry_app.py:133` |
| `POST` | [`/v1/agents`](routes/post__v1_agents.md) | Create a new agent in the registry | — | `tests/agent_registry_app.py:219` |
| `POST` | [`/v1/agents/cache/invalidate`](routes/post__v1_agents_cache_invalidate.md) | Manually invalidate the agent registry cache | — | `tests/agent_registry_app.py:349` |
| `GET` | [`/v1/agents/cache/stats`](routes/get__v1_agents_cache_stats.md) | Get cache statistics for the agent registry | — | `tests/agent_registry_app.py:335` |
| `GET` | [`/v1/agents/type/framework`](routes/get__v1_agents_type_framework.md) | Get all framework agents (LangGraph, CrewAI) | — | `tests/agent_registry_app.py:202` |
| `GET` | [`/v1/agents/type/hyperscalar`](routes/get__v1_agents_type_hyperscalar.md) | Get all hyperscalar agents (AWS Bedrock, Azure AI Foundry, GCP Agent) | — | `tests/agent_registry_app.py:185` |
| `DELETE` | [`/v1/agents/{agent_id}`](routes/delete__v1_agents_agent_id.md) | Delete an agent from the registry | — | `tests/agent_registry_app.py:266` |
| `GET` | [`/v1/agents/{agent_id}`](routes/get__v1_agents_agent_id.md) | Get a specific agent by ID | — | `tests/agent_registry_app.py:162` |
| `PATCH` | [`/v1/agents/{agent_id}`](routes/patch__v1_agents_agent_id.md) | Update an existing agent | — | `tests/agent_registry_app.py:241` |
| `POST` | [`/v1/agents/{agent_id}/activate`](routes/post__v1_agents_agent_id_activate.md) | Activate an agent | — | `tests/agent_registry_app.py:312` |
| `POST` | [`/v1/agents/{agent_id}/deactivate`](routes/post__v1_agents_agent_id_deactivate.md) | Deactivate an agent (soft delete) | — | `tests/agent_registry_app.py:289` |
| `POST` | [`/v1/workflows/match`](routes/post__v1_workflows_match.md) | Match workflow steps to the best available agents using Hybrid LLM + A2A matchin | — | `tests/agent_registry_app.py:364` |
