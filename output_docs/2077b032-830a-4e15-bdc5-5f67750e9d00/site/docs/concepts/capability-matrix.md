# Multi-tenant enterprise AI agent orchestration and workflow execution (LLM chat completions, Temporal-backed journey execution, MCP/A2A tool integration) Documentation — Capability matrix

One row per capability, with its bounded context, the modules that implement it, and the routes it exposes (when an HTTP surface is involved). Routes deep-link into the per-route reference page so readers can pivot from the domain view to the technical contract.

## `access control / policy enforcement for multi-tenant connector governance`

| Capability | Modules | Routes |
|---|---|---|
| **policy** | `spikes/HUB-006/policy` | — |


## `agent registry / configuration management for an execution service`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/execution_service/repositories` | — |


## `agent workflow / journey execution orchestration (multi-agent plan execution with hitl and tool invocation)`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/execution_service/executor` | — |


## `ai agent configuration / database seeding for uat environment`

| Capability | Modules | Routes |
|---|---|---|
| **uat01** | `migrations/seed_data/uat01` | — |


## `ai agent configuration seed data for a multi-agent orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **demo02** | `migrations/seed_data/demo02` | — |


## `ai agent orchestration / workflow (journey builder) api testing`

| Capability | Modules | Routes |
|---|---|---|
| **jounery builder service** | `bruno-collection/jounery builder service` | — |


## `ai agent orchestration and tool integration (mcp/a2a protocols) for a multi-tenant ai hub`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/reinvention_ai_integration_hub/core` | — |


## `ai agent orchestration and workflow-to-agent assignment`

| Capability | Modules | Routes |
|---|---|---|
| **agent_matching** | `src/reinvention_ai_integration_hub/agent_matching` | — |


## `ai workflow orchestration / mcp (model context protocol) tool integration`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/reinvention_ai_integration_hub/executor` | — |


## `ai/llm integration hub — http api layer for multi-tenant chat completions, agent management, and model orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/reinvention_ai_integration_hub/routers` | `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`, `GET /{chat_id}`, `PATCH /{agent_id}`, `POST /cache/invalidate`, `POST /completions`, `POST /completions/stream` |


## `ai/llm integration infrastructure — shared utilities for streaming responses, agent skill loading, event lifecycle tracking, and journey-building orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **helpers** | `src/reinvention_ai_integration_hub/helpers` | — |


## `ai/llm integration platform — orchestration hub for ai model access, agent execution, and chat/evaluation workflows`

| Capability | Modules | Routes |
|---|---|---|
| **reinvention_ai_integration_hub** | `src/reinvention_ai_integration_hub` | — |


## `ai/llm prompt engineering for an integration hub covering agent selection, user journey synthesis, skill inference, and content summarization`

| Capability | Modules | Routes |
|---|---|---|
| **prompts** | `src/reinvention_ai_integration_hub/prompts` | — |


## `api gateway / connector governance and policy enforcement`

| Capability | Modules | Routes |
|---|---|---|
| **gateway** | `spikes/HUB-006/gateway` | — |


## `api testing / marketplace integration and secrets management`

| Capability | Modules | Routes |
|---|---|---|
| **Marketplace API** | `bruno-collection/Marketplace API` | — |


## `api testing / workflow execution service configuration`

| Capability | Modules | Routes |
|---|---|---|
| **environments** | `bruno-collection/Execution Service/environments` | — |


## `authorization / policy enforcement (development configuration)`

| Capability | Modules | Routes |
|---|---|---|
| **opa** | `spikes/SHARED-002/configs/opa` | — |


## `automated testing / qa for an ai integration hub (agent registry, chat completions, workflow orchestration, itsm integrations)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `tests` | `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`, `GET /v1/agents/type/hyperscalar`, `GET /v1/agents/{agent_id}`, `PATCH /v1/agents/{agent_id}`, `POST /v1/agents`, `POST /v1/agents/cache/invalidate`, `POST /v1/agents/{agent_id}/activate`, `POST /v1/agents/{agent_id}/deactivate`, `POST /v1/workflows/match` |


## `backend application package scaffolding`

| Capability | Modules | Routes |
|---|---|---|
| **Marks the backend `app` directory as a Python package for the HUB-001 spike** | `spikes/HUB-001/backend/app` | — |


## `backend service configuration for an mcp/kafka-based integration hub (hub-001 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `spikes/HUB-001/backend/app/core` | — |


## `ci/cd infrastructure for integration hub deployment`

| Capability | Modules | Routes |
|---|---|---|
| **workflows** | `.github/workflows` | — |


## `compliance/audit logging for a distributed integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **audit** | `spikes/HUB-006/audit` | — |


## `connector configuration / authentication and access-control management (hub-006 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `spikes/HUB-006/config` | — |


## `data persistence / repository layer for an ai agent integration hub (multi-tenant agent registry, tenant configuration, and workflow orchestration state)`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/reinvention_ai_integration_hub/repositories` | — |


## `database migration tooling / devops`

| Capability | Modules | Routes |
|---|---|---|
| **Provides standalone operational/maintenance scripts for the project** | `scripts` | — |


## `database migrations / seed data for multi-tenant ai agent platform`

| Capability | Modules | Routes |
|---|---|---|
| **sbeng30** | `migrations/seed_data/sbeng30` | — |


## `database migrations / tenant seed data for a multi-agent orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **demo01** | `migrations/seed_data/demo01` | — |


## `database schema management / devops tooling`

| Capability | Modules | Routes |
|---|---|---|
| **migrations** | `migrations` | — |


## `database schema management and seed data provisioning for a multi-tenant llm integration hub (tenant configs, agent registry, semantic cache tuning)`

| Capability | Modules | Routes |
|---|---|---|
| **versions** | `migrations/versions` | — |


## `database seed data / migrations for a multi-tenant ai agent platform (dev environment)`

| Capability | Modules | Routes |
|---|---|---|
| **dev01** | `migrations/seed_data/dev01` | — |


## `deployment / infrastructure configuration for the integration-hub service`

| Capability | Modules | Routes |
|---|---|---|
| **deploy** | `deploy` | — |


## `developer tooling / contributor guidelines`

| Capability | Modules | Routes |
|---|---|---|
| **Holds project-level coding instruction files (e** | `.github/instructions` | — |


## `developer tooling / local environment orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **Provides cross-platform convenience scripts (`run_local** | `spikes/SHARED-002/scripts` | — |
| **SHARED-002** | `spikes/SHARED-002` | — |


## `devops / ai agent orchestration seed configuration`

| Capability | Modules | Routes |
|---|---|---|
| **devops11** | `migrations/seed_data/devops11` | — |


## `distributed agent-to-agent (a2a) protocol communication and agent discovery/matching`

| Capability | Modules | Routes |
|---|---|---|
| **a2a** | `src/reinvention_ai_integration_hub/agent_matching/a2a` | `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills` |


## `durable workflow orchestration for ai journey/plan execution (agent step execution with human-in-the-loop approvals)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal** | `src/execution_service/executor/temporal` | — |


## `enterprise ai assistant / llm prompt engineering for transformation journeys, itsm incident resolution, and mcp-based tool orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **skills** | `skills` | — |


## `enterprise ai integration and workflow orchestration platform (multi-tenant chat completions with temporal-backed execution)`

| Capability | Modules | Routes |
|---|---|---|
| **.** | `.` | — |


## `enterprise integration / api gateway (integration hub connecting salesforce, servicenow, zendesk with policy, auth, and pii controls)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-006** | `spikes/HUB-006` | — |


## `enterprise integration security / api gateway testing for saas connectors (salesforce, servicenow, zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-006/tests` | — |


## `enterprise saas integration hub / third-party connector framework (crm, itsm, customer support)`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `spikes/HUB-006/connectors` | — |


## `event streaming / kafka infrastructure provisioning for a manifest-events pipeline`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/HUB-004/scripts` | — |


## `event streaming / message publishing for a manifest-tracking domain (journey and step lifecycle events)`

| Capability | Modules | Routes |
|---|---|---|
| **producer** | `spikes/HUB-004/producer` | — |


## `event streaming / messaging infrastructure (kafka producer library)`

| Capability | Modules | Routes |
|---|---|---|
| **event-library** | `event-library` | — |


## `event-driven messaging / control tower manifest event pipeline`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-004/tests` | — |


## `event-driven messaging / kafka event publishing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event_library** | `event-library/src/event_library` | — |


## `event-driven messaging / kafka infrastructure spike for manifest event streaming`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-004** | `spikes/HUB-004` | — |


## `event-driven messaging / observability testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `event-library/tests` | — |


## `event-driven orchestration / control tower manifest event consumption (kafka + avro messaging)`

| Capability | Modules | Routes |
|---|---|---|
| **consumer** | `spikes/HUB-004/consumer` | — |


## `event-driven workflow / journey orchestration and tracking`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-004/schemas` | — |


## `identity, authentication, and authorization (keycloak-based access control for an ai integration hub)`

| Capability | Modules | Routes |
|---|---|---|
| **auth** | `src/reinvention_ai_integration_hub/auth` | — |


## `infrastructure / deployment configuration for workflow orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **helm** | `spikes/HUB-001/helm` | — |


## `infrastructure / kubernetes deployment configuration for integration-hub production environment`

| Capability | Modules | Routes |
|---|---|---|
| **production** | `k8s/overlays/production` | — |


## `infrastructure/dependency management for a web services spike`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/SHARED-002/services` | — |


## `integration hub platform documentation (architecture, auth, agent marketplace, reverse engineering qa)`

| Capability | Modules | Routes |
|---|---|---|
| **docs** | `docs` | — |


## `journey compilation and execution orchestration (rest api benchmark spike vs. mcp)`

| Capability | Modules | Routes |
|---|---|---|
| **rest-api** | `spikes/HUB-002/rest-api` | `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run` |


## `journey manifest compilation and validation testing (workflow/dsl compiler tooling)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-003/tests` | — |


## `journey/workflow orchestration exposed via mcp tooling`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-server** | `spikes/HUB-002/mcp-server` | — |


## `journey/workflow request configuration fixtures for a multi-tenant system`

| Capability | Modules | Routes |
|---|---|---|
| **configs** | `spikes/SHARED-002/configs` | — |


## `kubernetes deployment / devops configuration for the integration-hub service`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `k8s` | — |


## `kubernetes deployment / infrastructure-as-code for the integration-hub api service`

| Capability | Modules | Routes |
|---|---|---|
| **base** | `k8s/base` | — |


## `kubernetes deployment / infrastructure-as-code for the test environment`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `k8s/overlays/test` | — |


## `kubernetes deployment configuration / performance tuning overlay`

| Capability | Modules | Routes |
|---|---|---|
| **performance** | `k8s/overlays/performance` | — |


## `kubernetes deployment configuration / sandbox environment infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **sandbox** | `k8s/overlays/sandbox` | — |


## `litellm service test result artifacts (performance, tenant access control, and throttling validation)`

| Capability | Modules | Routes |
|---|---|---|
| **output** | `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — |


## `llm inference / ai model integration`

| Capability | Modules | Routes |
|---|---|---|
| **client** | `src/reinvention_ai_integration_hub/services/litellm_service/client` | — |


## `llm proxy / multi-provider ai model gateway infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **server** | `src/reinvention_ai_integration_hub/services/litellm_service/server` | — |


## `llm service integration testing and benchmarking (multi-tenant ai gateway qa)`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `src/reinvention_ai_integration_hub/services/litellm_service/test` | — |


## `llm/ai integration infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | — |


## `mcp (model context protocol) server integration testing for journey orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-002/tests` | — |


## `mcp-based journey orchestration / workflow execution client`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-client** | `spikes/HUB-002/mcp-client` | — |


## `microservice orchestration / journey request routing`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/SHARED-002/services/hub` | `GET /health`, `POST /journey` |


## `model context protocol (mcp) server prototyping / infrastructure spike`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-002** | `spikes/HUB-002` | — |


## `multi-region data residency and geographic compliance for user data storage`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-001** | `spikes/SHARED-001` | — |


## `multi-region multi-tenant request routing / infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **router** | `spikes/SHARED-001/router` | — |


## `multi-region tenant data management with data residency / sovereignty enforcement`

| Capability | Modules | Routes |
|---|---|---|
| **api** | `spikes/SHARED-001/api` | `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access` |


## `multi-region tenant data residency and routing (compliance/infrastructure)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/SHARED-001/tests` | — |


## `multi-tenant / multi-region metadata management`

| Capability | Modules | Routes |
|---|---|---|
| **metadata** | `spikes/SHARED-001/metadata` | — |


## `multi-tenant agent registry / database infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **db_configration** | `db_configration` | — |


## `multi-tenant data residency / regional data partitioning`

| Capability | Modules | Routes |
|---|---|---|
| **regions** | `spikes/SHARED-001/regions` | — |


## `multi-tenant data residency and regional access compliance`

| Capability | Modules | Routes |
|---|---|---|
| **enforcement** | `spikes/SHARED-001/enforcement` | — |


## `multi-tenant llm proxy / ai integration gateway infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **litellm_service** | `src/reinvention_ai_integration_hub/services/litellm_service` | — |


## `multi-tenant memory/state storage for agent or action-based systems (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **memory** | `spikes/SHARED-002/services/memory` | `GET /get/{tenant_id}`, `GET /health`, `POST /store` |


## `multi-tenant saas configuration management / tenant onboarding for an ai integration platform`

| Capability | Modules | Routes |
|---|---|---|
| **tenantconfig** | `src/reinvention_ai_integration_hub/tenantconfig` | — |


## `multi-tenant workflow orchestration infrastructure (temporal workers on kubernetes)`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `spikes/HUB-001/k8s` | — |


## `observability and event-driven integration infrastructure for ai orchestration workflows`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/reinvention_ai_integration_hub/utils` | `GET /example` |


## `plan/workflow templating for a data processing pipeline hub`

| Capability | Modules | Routes |
|---|---|---|
| **templates** | `spikes/HUB-001/backend/app/templates` | — |


## `platform configuration and seed data for a multi-tenant ai agent orchestration/integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `config` | — |


## `request/header validation and observability (tracing) support for an execution service api`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/execution_service/utils` | `GET /example` |


## `schema validation and compilation proof-of-concept (hub configuration/data schema spike)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-003** | `spikes/HUB-003` | — |


## `security / authentication and threat mitigation gateway for connector integrations`

| Capability | Modules | Routes |
|---|---|---|
| **shim** | `spikes/HUB-006/shim` | — |


## `spike/experimental compilation artifacts (hub-003 investigation)`

| Capability | Modules | Routes |
|---|---|---|
| **compiled_outputs** | `spikes/HUB-003/compiled_outputs` | — |


## `temporal workflow orchestration spike / multi-tenant durability validation`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-001** | `spikes/HUB-001` | — |


## `test fixtures for llm-based transcript/conversation processing`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — |


## `test fixtures for workflow/journey automation and agent-matching systems`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `tests/data` | — |


## `uncategorised`

| Capability | Modules | Routes |
|---|---|---|
| **(no responsibility returned)** | `src/reinvention_ai_integration_hub/services` | — |
| **models** | `src/reinvention_ai_integration_hub/models` | — |
| **subskills** | `skills/subskills` | — |


## `workflow execution context retrieval for ai integration / workflow ask mode`

| Capability | Modules | Routes |
|---|---|---|
| **workflow_context_source** | `src/reinvention_ai_integration_hub/services/workflow_context_source` | — |


## `workflow execution orchestration for user/agent journeys (temporal-based durable execution)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/execution_service/core` | — |


## `workflow integration and orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/HUB-006/hub` | — |


## `workflow orchestration / journey execution runtime (agentic workflow engine spike)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_executor** | `spikes/HUB-003/temporal_executor` | — |


## `workflow orchestration / journey execution runtime (hub-001 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **backend** | `spikes/HUB-001/backend` | — |


## `workflow orchestration / journey manifest configuration`

| Capability | Modules | Routes |
|---|---|---|
| **manifests** | `spikes/HUB-003/manifests` | — |


## `workflow orchestration and journey/plan execution platform (temporal-based automation hub)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/HUB-001/backend/app/services` | — |


## `workflow orchestration infrastructure (temporal-based durable execution)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_service** | `src/reinvention_ai_integration_hub/services/temporal_service` | — |


## `workflow orchestration testing (temporal-based multi-tenant plan execution spike)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-001/tests` | — |


## `workflow/journey execution api contracts`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/execution_service/models` | — |


## `workflow/journey execution orchestration (temporal-backed execution service)`

| Capability | Modules | Routes |
|---|---|---|
| **Bootstraps and exposes the execution service as a runnable application module** | `src/execution_service` | — |


## `workflow/journey execution orchestration (temporal-based)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/execution_service/services` | — |


## `workflow/journey execution orchestration api layer`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/execution_service/routers` | `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`, `GET /{journey_id}/stream`, `PATCH /{journey_id}`, `POST /{journey_id}/execute/stream`, `POST /{journey_id}/input`, `POST /{journey_id}/plan/approve`, `POST /{journey_id}/plan/attach`, `POST /{journey_id}/plan/complete`, `POST /{journey_id}/plan/indicative-context`, `POST /{journey_id}/plan/reject`, `POST /{journey_id}/plan/replan`, `POST /{journey_id}/plan/thinking-state`, `PUT /{journey_id}/steps/{step_id}/output` |


## `workflow/journey orchestration and execution testing`

| Capability | Modules | Routes |
|---|---|---|
| **Execution Service** | `bruno-collection/Execution Service` | — |


## `workflow/journey orchestration schema validation`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-003/schemas` | — |


## `workflow/journey orchestration — manifest compilation and validation pipeline`

| Capability | Modules | Routes |
|---|---|---|
| **This module implements a journey manifest compiler for the HUB-003 spike** | `spikes/HUB-003/compiler` | — |


## `workflow/journey processing test fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **inputs** | `spikes/HUB-002/inputs` | — |


## `workflow/plan orchestration with event-driven tracing`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-001/backend/app/schemas` | — |

