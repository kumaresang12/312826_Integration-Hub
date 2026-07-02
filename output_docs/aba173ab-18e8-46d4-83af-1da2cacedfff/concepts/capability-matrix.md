# Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution Documentation — Capability matrix

One row per capability, with its bounded context, the modules that implement it, and the routes it exposes (when an HTTP surface is involved). Routes deep-link into the per-route reference page so readers can pivot from the domain view to the technical contract.

## `agent registry / ai agent orchestration platform seed data`

| Capability | Modules | Routes |
|---|---|---|
| **demo02** | `migrations/seed_data/demo02` | — |


## `agent registry / configuration management for an ai agent execution platform`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/execution_service/repositories` | — |


## `agent-to-agent (a2a) protocol integration and multi-agent task delegation/discovery`

| Capability | Modules | Routes |
|---|---|---|
| **a2a** | `src/reinvention_ai_integration_hub/agent_matching/a2a` | `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills` |


## `agentic ai orchestration / llm tool-use integration hub (mcp + a2a protocols)`

| Capability | Modules | Routes |
|---|---|---|
| **Implements the core agentic orchestration engine of the AI integration hub** | `src/reinvention_ai_integration_hub/core` | — |


## `ai agent orchestration / streaming llm integration and journey execution infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **helpers** | `src/reinvention_ai_integration_hub/helpers` | — |


## `ai agent orchestration / workflow (journey) building and execution`

| Capability | Modules | Routes |
|---|---|---|
| **jounery builder service** | `bruno-collection/jounery builder service` | — |


## `ai agent orchestration and workflow-to-agent assignment`

| Capability | Modules | Routes |
|---|---|---|
| **agent_matching** | `src/reinvention_ai_integration_hub/agent_matching` | — |


## `ai agent workflow orchestration / journey execution`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/execution_service/executor` | — |


## `ai integration hub / workflow orchestration platform providing chat completion apis and journey/integration automation`

| Capability | Modules | Routes |
|---|---|---|
| **.** | `.` | — |


## `ai workflow orchestration / mcp tool execution`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/reinvention_ai_integration_hub/executor` | — |


## `ai/llm integration and orchestration platform (multi-tenant ai service hub)`

| Capability | Modules | Routes |
|---|---|---|
| **reinvention_ai_integration_hub** | `src/reinvention_ai_integration_hub` | — |


## `ai/llm integration platform — multi-tenant api gateway for chat completions, agent registry, and model orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/reinvention_ai_integration_hub/routers` | `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`, `GET /{chat_id}`, `PATCH /{agent_id}`, `POST /cache/invalidate`, `POST /completions`, `POST /completions/stream` |


## `ai/llm proxy infrastructure and multi-provider model gateway configuration`

| Capability | Modules | Routes |
|---|---|---|
| **Provides the LiteLLM proxy server bootstrap for the integration hub** | `src/reinvention_ai_integration_hub/services/litellm_service/server` | — |


## `api gateway / governance layer for external connector integrations (residency, policy, audit compliance)`

| Capability | Modules | Routes |
|---|---|---|
| **gateway** | `spikes/HUB-006/gateway` | — |


## `authorization / access control policy configuration`

| Capability | Modules | Routes |
|---|---|---|
| **opa** | `spikes/SHARED-002/configs/opa` | — |


## `authorization / policy enforcement for multi-tenant systems`

| Capability | Modules | Routes |
|---|---|---|
| **policy** | `spikes/HUB-006/policy` | — |


## `backend application configuration for an integration hub (mcp/kafka-based service)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `spikes/HUB-001/backend/app/core` | — |


## `backend application package (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **Marks the `app` directory as a Python package for the HUB-001 backend spike** | `spikes/HUB-001/backend/app` | — |


## `connector configuration management (integration hub / api connectors)`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `spikes/HUB-006/config` | — |


## `control tower / event-driven manifest processing (logistics or supply-chain hub messaging)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-004/tests` | — |


## `customer journey / event-driven messaging configuration fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **configs** | `spikes/SHARED-002/configs` | — |


## `database migration / environment seed data for a multi-tenant ai agent platform`

| Capability | Modules | Routes |
|---|---|---|
| **uat01** | `migrations/seed_data/uat01` | — |


## `database migration tooling / devops`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `scripts` | — |


## `database provisioning / infrastructure setup for a multi-tenant integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **db_configration** | `db_configration` | — |


## `database schema migration / devops tooling`

| Capability | Modules | Routes |
|---|---|---|
| **migrations** | `migrations` | — |


## `database schema migrations and seed data management for a multi-tenant integration hub (tenant configuration and agent registry)`

| Capability | Modules | Routes |
|---|---|---|
| **versions** | `migrations/versions` | — |


## `database seeding / demo environment provisioning for a multi-agent system`

| Capability | Modules | Routes |
|---|---|---|
| **demo01** | `migrations/seed_data/demo01` | — |


## `developer tooling / ai assistant configuration`

| Capability | Modules | Routes |
|---|---|---|
| **instructions** | `.github/instructions` | — |


## `developer tooling / local development infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-002** | `spikes/SHARED-002` | — |


## `developer tooling / local environment bootstrap`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/SHARED-002/scripts` | — |


## `developer/qa documentation for the integration hub platform`

| Capability | Modules | Routes |
|---|---|---|
| **docs** | `docs` | — |


## `devops / ci-cd pipeline automation`

| Capability | Modules | Routes |
|---|---|---|
| **workflows** | `.github/workflows` | — |


## `devops / kubernetes deployment infrastructure for an ai integration hub service`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `k8s` | — |


## `devops agent registry / seed data for a multi-tenant agent orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **devops11** | `migrations/seed_data/devops11` | — |


## `durable workflow orchestration for journey execution (temporal-based)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/execution_service/core` | — |


## `enterprise ai assistant prompt engineering for transformation journey planning, itsm automation, and knowledge-base q&a`

| Capability | Modules | Routes |
|---|---|---|
| **skills** | `skills` | — |


## `enterprise ai workflow automation and orchestration (agentic journey building with rag, planning, and execution)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/reinvention_ai_integration_hub/services` | — |


## `enterprise saas integration / connector hub (crm, itsm, customer support)`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `spikes/HUB-006/connectors` | — |


## `enterprise security / integration hub testing (identity federation, policy-driven data governance, and saas connectors like salesforce, servicenow, zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-006/tests` | — |


## `event streaming / kafka messaging infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event-library** | `event-library` | — |


## `event streaming / manifest event publishing (journey and step lifecycle events)`

| Capability | Modules | Routes |
|---|---|---|
| **producer** | `spikes/HUB-004/producer` | — |


## `event streaming / messaging infrastructure spike for manifest event backbone`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-004** | `spikes/HUB-004` | — |


## `event-driven messaging / kafka consumer for a control tower manifest event pipeline (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **consumer** | `spikes/HUB-004/consumer` | — |


## `event-driven messaging / kafka event publishing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event_library** | `event-library/src/event_library` | — |


## `event-driven messaging / observability testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `event-library/tests` | — |


## `execution service — cross-cutting request validation and observability (tracing/caller headers)`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/execution_service/utils` | `GET /example` |


## `identity and access management (authentication/authorization) for an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **auth** | `src/reinvention_ai_integration_hub/auth` | — |


## `infrastructure / workflow orchestration deployment (temporal on kubernetes)`

| Capability | Modules | Routes |
|---|---|---|
| **helm** | `spikes/HUB-001/helm` | — |


## `integration hub / connector platform for third-party saas systems (salesforce, servicenow, zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-006** | `spikes/HUB-006` | — |


## `journey manifest schema definition and compilation (workflow/journey orchestration tooling)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-003** | `spikes/HUB-003` | — |


## `journey orchestration / api performance benchmarking spike`

| Capability | Modules | Routes |
|---|---|---|
| **rest-api** | `spikes/HUB-002/rest-api` | `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run` |


## `journey orchestration / workflow execution via mcp (model context protocol) tooling`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-server** | `spikes/HUB-002/mcp-server` | — |


## `journey orchestration hub in a microservices architecture (shared-002 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/SHARED-002/services/hub` | `GET /health`, `POST /journey` |


## `kafka/event-streaming infrastructure provisioning for a manifest-events pipeline`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/HUB-004/scripts` | — |


## `llm gateway / ai model proxy infrastructure (litellm multi-tenant proxy with mcp server configuration management)`

| Capability | Modules | Routes |
|---|---|---|
| **litellm_service** | `src/reinvention_ai_integration_hub/services/litellm_service` | — |


## `llm inference / ai model integration`

| Capability | Modules | Routes |
|---|---|---|
| **client** | `src/reinvention_ai_integration_hub/services/litellm_service/client` | — |


## `llm integration / ai service connectivity`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | — |


## `llm integration test artifacts / qa evidence`

| Capability | Modules | Routes |
|---|---|---|
| **output** | `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — |


## `llm integration testing / observability for a multi-tenant ai gateway`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `src/reinvention_ai_integration_hub/services/litellm_service/test` | — |


## `llm prompt templates for an ai agent integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **prompts** | `src/reinvention_ai_integration_hub/prompts` | — |


## `marketplace api testing / secrets retrieval tooling`

| Capability | Modules | Routes |
|---|---|---|
| **Marketplace API** | `bruno-collection/Marketplace API` | — |


## `mcp (model context protocol) server spike / developer tooling proof-of-concept`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-002** | `spikes/HUB-002` | — |


## `mcp (model context protocol) tooling / journey orchestration client (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-client** | `spikes/HUB-002/mcp-client` | — |


## `mcp server integration/performance testing for a journey orchestration hub (spike hub-002)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-002/tests` | — |


## `multi-region data residency and compliance for multi-tenant systems`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-001** | `spikes/SHARED-001` | — |


## `multi-region tenant data residency and access control (data sovereignty / regional data isolation)`

| Capability | Modules | Routes |
|---|---|---|
| **api** | `spikes/SHARED-001/api` | `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access` |


## `multi-region tenant data residency and request routing (compliance / geo-isolation)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/SHARED-001/tests` | — |


## `multi-region tenant data storage / data residency`

| Capability | Modules | Routes |
|---|---|---|
| **regions** | `spikes/SHARED-001/regions` | — |


## `multi-tenant / multi-region metadata management (shared infrastructure)`

| Capability | Modules | Routes |
|---|---|---|
| **metadata** | `spikes/SHARED-001/metadata` | — |


## `multi-tenant ai agent integration and workflow orchestration persistence`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/reinvention_ai_integration_hub/repositories` | — |


## `multi-tenant ai agent platform bootstrap / database seeding for development environments`

| Capability | Modules | Routes |
|---|---|---|
| **dev01** | `migrations/seed_data/dev01` | — |


## `multi-tenant ai/llm integration hub configuration`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `config` | — |


## `multi-tenant configuration management / tenant onboarding for an ai integration platform`

| Capability | Modules | Routes |
|---|---|---|
| **tenantconfig** | `src/reinvention_ai_integration_hub/tenantconfig` | — |


## `multi-tenant data residency and regional compliance enforcement`

| Capability | Modules | Routes |
|---|---|---|
| **enforcement** | `spikes/SHARED-001/enforcement` | — |


## `multi-tenant memory/state storage microservice`

| Capability | Modules | Routes |
|---|---|---|
| **memory** | `spikes/SHARED-002/services/memory` | `GET /get/{tenant_id}`, `GET /health`, `POST /store` |


## `multi-tenant request routing / regional infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **router** | `spikes/SHARED-001/router` | — |


## `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `spikes/HUB-001/k8s` | — |


## `observability and tracing utilities for an ai integration/orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/reinvention_ai_integration_hub/utils` | `GET /example` |


## `security / authentication middleware for a connector hub`

| Capability | Modules | Routes |
|---|---|---|
| **shim** | `spikes/HUB-006/shim` | — |


## `security auditing / compliance logging for integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **audit** | `spikes/HUB-006/audit` | — |


## `service dependency / build configuration`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/SHARED-002/services` | — |


## `spike experimentation artifacts / compiled workflow outputs (hitl and branching flows)`

| Capability | Modules | Routes |
|---|---|---|
| **compiled_outputs** | `spikes/HUB-003/compiled_outputs` | — |


## `temporal workflow orchestration / journey execution backend`

| Capability | Modules | Routes |
|---|---|---|
| **backend** | `spikes/HUB-001/backend` | — |


## `temporal workflow orchestration cluster deployment and tenant namespace isolation (infrastructure spike)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-001** | `spikes/HUB-001` | — |


## `test fixtures for a data-processing journey/workflow engine spike`

| Capability | Modules | Routes |
|---|---|---|
| **inputs** | `spikes/HUB-002/inputs` | — |


## `test fixtures for llm-based transcript analysis (meeting notes, customer service call handling)`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — |


## `testing and qa for an ai agent integration/orchestration hub (chat completions, agent registry, workflow matching, itsm/servicenow integration)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `tests` | `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`, `GET /v1/agents/type/hyperscalar`, `GET /v1/agents/{agent_id}`, `PATCH /v1/agents/{agent_id}`, `POST /v1/agents`, `POST /v1/agents/cache/invalidate`, `POST /v1/agents/{agent_id}/activate`, `POST /v1/agents/{agent_id}/deactivate`, `POST /v1/workflows/match` |


## `testing/quality assurance for a journey manifest compilation and validation toolchain (workflow/journey orchestration domain)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-003/tests` | — |


## `uncategorised`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/reinvention_ai_integration_hub/models` | — |
| **subskills** | `skills/subskills` | — |


## `workflow / journey orchestration manifest validation`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-003/schemas` | — |


## `workflow execution / journey orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/execution_service/services` | — |


## `workflow orchestration / ai workflow context retrieval (ask mode support)`

| Capability | Modules | Routes |
|---|---|---|
| **workflow_context_source** | `src/reinvention_ai_integration_hub/services/workflow_context_source` | — |


## `workflow orchestration / distributed data processing (temporal-based plan execution with multi-tenancy)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-001/tests` | — |


## `workflow orchestration / integration platform (hub spike)`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/HUB-006/hub` | — |


## `workflow orchestration / journey execution api testing`

| Capability | Modules | Routes |
|---|---|---|
| **Execution Service** | `bruno-collection/Execution Service` | — |


## `workflow orchestration / journey execution engine (spike hub-003)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_executor** | `spikes/HUB-003/temporal_executor` | — |


## `workflow orchestration / plan execution and event tracing`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-001/backend/app/schemas` | — |


## `workflow orchestration / temporal infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_service** | `src/reinvention_ai_integration_hub/services/temporal_service` | — |


## `workflow orchestration and customer journey automation platform (temporal-based execution engine with kafka event streaming)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/HUB-001/backend/app/services` | — |


## `workflow orchestration for ai agent journey/plan execution with human-in-the-loop approvals`

| Capability | Modules | Routes |
|---|---|---|
| **temporal** | `src/execution_service/executor/temporal` | — |


## `workflow/journey event tracking and observability (event-driven pipeline instrumentation)`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-004/schemas` | — |


## `workflow/journey execution orchestration api (agentic ai or human-in-the-loop task automation)`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/execution_service/routers` | `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`, `GET /{journey_id}/stream`, `PATCH /{journey_id}`, `POST /{journey_id}/execute/stream`, `POST /{journey_id}/input`, `POST /{journey_id}/plan/approve`, `POST /{journey_id}/plan/attach`, `POST /{journey_id}/plan/complete`, `POST /{journey_id}/plan/indicative-context`, `POST /{journey_id}/plan/reject`, `POST /{journey_id}/plan/replan`, `POST /{journey_id}/plan/thinking-state`, `PUT /{journey_id}/steps/{step_id}/output` |


## `workflow/journey execution orchestration service (temporal-based)`

| Capability | Modules | Routes |
|---|---|---|
| **execution_service** | `src/execution_service` | — |


## `workflow/journey execution service api contracts`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/execution_service/models` | — |


## `workflow/journey execution service — api testing environment configuration`

| Capability | Modules | Routes |
|---|---|---|
| **environments** | `bruno-collection/Execution Service/environments` | — |


## `workflow/journey orchestration manifest compilation (hub-003 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **This module implements a self-contained journey manifest compiler toolchain** | `spikes/HUB-003/compiler` | — |


## `workflow/journey orchestration manifests (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **manifests** | `spikes/HUB-003/manifests` | — |


## `workflow/journey orchestration test fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `tests/data` | — |


## `workflow/plan orchestration templating`

| Capability | Modules | Routes |
|---|---|---|
| **templates** | `spikes/HUB-001/backend/app/templates` | — |

