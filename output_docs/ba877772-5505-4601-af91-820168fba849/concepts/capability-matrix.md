# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Capability matrix

One row per capability, with its bounded context, the modules that implement it, and the routes it exposes (when an HTTP surface is involved). Routes deep-link into the per-route reference page so readers can pivot from the domain view to the technical contract.

## `agent-to-agent (a2a) protocol integration and agent discovery/matching within an ai agent orchestration hub`

| Capability | Modules | Routes |
|---|---|---|
| **a2a** | `src/reinvention_ai_integration_hub/agent_matching/a2a` | `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills` |


## `agentic workflow/journey execution orchestration (plan-driven multi-agent execution with mcp tool integration and human-in-the-loop support)`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/execution_service/executor` | — |


## `ai agent orchestration / multi-tenant integration hub persistence`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/reinvention_ai_integration_hub/repositories` | — |


## `ai agent orchestration / workflow-to-agent matching`

| Capability | Modules | Routes |
|---|---|---|
| **agent_matching** | `src/reinvention_ai_integration_hub/agent_matching` | — |


## `ai agent orchestration and integration platform (llm tool-calling, mcp/a2a protocol integration)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/reinvention_ai_integration_hub/core` | — |


## `ai assistant tooling / mcp server for journey workflow compilation and execution`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-server** | `spikes/HUB-002/mcp-server` | — |


## `ai model gateway / multi-provider llm proxy infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **server** | `src/reinvention_ai_integration_hub/services/litellm_service/server` | — |


## `ai workflow orchestration / mcp tool routing for market research`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/reinvention_ai_integration_hub/executor` | — |


## `ai-powered enterprise workflow/journey orchestration and agent integration platform`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/reinvention_ai_integration_hub/services` | — |


## `ai/llm integration and orchestration hub (multi-tenant ai service gateway)`

| Capability | Modules | Routes |
|---|---|---|
| **reinvention_ai_integration_hub** | `src/reinvention_ai_integration_hub` | — |


## `ai/llm integration hub — streaming response orchestration, claude agent skills, and journey/step lifecycle management`

| Capability | Modules | Routes |
|---|---|---|
| **helpers** | `src/reinvention_ai_integration_hub/helpers` | — |


## `ai/llm integration platform http api layer (chat completions, agent registry, model catalog, evaluation)`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/reinvention_ai_integration_hub/routers` | `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`, `GET /{chat_id}`, `PATCH /{agent_id}`, `POST /cache/invalidate`, `POST /completions`, `POST /completions/stream` |


## `ai/llm integration platform — multi-tenant orchestration of chat completions, agent registries, agent-to-agent protocols, and workflow planning`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/reinvention_ai_integration_hub/models` | — |


## `ai/llm integration testing — test result artifacts for litellm service validating connector performance, multi-tenant access controls, and rate limiting`

| Capability | Modules | Routes |
|---|---|---|
| **output** | `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — |


## `api connector configuration / data governance (auth, pii, rate limiting)`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `spikes/HUB-006/config` | — |


## `api gateway / service orchestration for a journey-processing system (likely agent memory or workflow domain)`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/SHARED-002/services/hub` | `GET /health`, `POST /journey` |


## `api testing / qa tooling for an agent orchestration and workflow ('journey builder') service`

| Capability | Modules | Routes |
|---|---|---|
| **jounery builder service** | `bruno-collection/jounery builder service` | — |


## `authentication & authorization (keycloak/oauth2/jwt)`

| Capability | Modules | Routes |
|---|---|---|
| **auth** | `src/reinvention_ai_integration_hub/auth` | — |


## `authorization / policy configuration`

| Capability | Modules | Routes |
|---|---|---|
| **opa** | `spikes/SHARED-002/configs/opa` | — |


## `backend application configuration / infrastructure setup`

| Capability | Modules | Routes |
|---|---|---|
| **Provides the core configuration package for the backend application** | `spikes/HUB-001/backend/app/core` | — |


## `backend application package initialization for the hub-001 spike`

| Capability | Modules | Routes |
|---|---|---|
| **app** | `spikes/HUB-001/backend/app` | — |


## `ci/cd automation and devops for a python-based integration hub deployed to kubernetes/eks`

| Capability | Modules | Routes |
|---|---|---|
| **Defines the GitHub Actions CI/CD workflow for the Integration Hub application** | `.github/workflows` | — |


## `cross-cutting infrastructure utilities for ai integration hub — event telemetry/observability and request tracing`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/reinvention_ai_integration_hub/utils` | `GET /example` |


## `customer journey / messaging configuration test fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **configs** | `spikes/SHARED-002/configs` | — |


## `data governance / policy-enforced connector mediation for compliance (likely part of a data hub or integration platform spike)`

| Capability | Modules | Routes |
|---|---|---|
| **gateway** | `spikes/HUB-006/gateway` | — |


## `database migration seed data for multi-tenant ai agent platform (demo environment)`

| Capability | Modules | Routes |
|---|---|---|
| **demo02** | `migrations/seed_data/demo02` | — |


## `database migration tooling / devops utilities`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `scripts` | — |


## `database schema and seed-data lifecycle management for a multi-tenant integration hub / agent registry platform`

| Capability | Modules | Routes |
|---|---|---|
| **versions** | `migrations/versions` | — |


## `database schema versioning and migration management`

| Capability | Modules | Routes |
|---|---|---|
| **Provides the Alembic database migration infrastructure for the project** | `migrations` | — |


## `database seeding / demo environment provisioning for a multi-tenant ai agent platform`

| Capability | Modules | Routes |
|---|---|---|
| **demo01** | `migrations/seed_data/demo01` | — |


## `developer tooling / local environment bootstrap`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/SHARED-002/scripts` | — |


## `developer tooling / local infrastructure setup for a distributed services spike`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-002** | `spikes/SHARED-002` | — |


## `developer/architecture documentation for an integration hub platform`

| Capability | Modules | Routes |
|---|---|---|
| **Houses architectural and process documentation for the Integration Hub system** | `docs` | — |


## `devops multi-agent platform seed/configuration data`

| Capability | Modules | Routes |
|---|---|---|
| **devops11** | `migrations/seed_data/devops11` | — |


## `distributed workflow orchestration infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_service** | `src/reinvention_ai_integration_hub/services/temporal_service` | — |


## `durable workflow orchestration for agent-driven journey/plan execution with human-in-the-loop approvals`

| Capability | Modules | Routes |
|---|---|---|
| **temporal** | `src/execution_service/executor/temporal` | — |


## `enterprise ai assistant orchestration — prompt/skill specifications for a journey builder platform driving multi-phase transformation, modernization, and itsm remediation workflows`

| Capability | Modules | Routes |
|---|---|---|
| **skills** | `skills` | — |


## `enterprise saas integration / api gateway with security policy enforcement (integration hub for connectors like salesforce, servicenow, zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-006** | `spikes/HUB-006` | — |


## `enterprise saas integration / third-party crm & itsm connectors`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `spikes/HUB-006/connectors` | — |


## `event streaming / kafka messaging infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event-library** | `event-library` | — |


## `event streaming / manifest lifecycle event backbone (logistics or shipment orchestration)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-004** | `spikes/HUB-004` | — |


## `event streaming / messaging infrastructure for manifest event publishing`

| Capability | Modules | Routes |
|---|---|---|
| **producer** | `spikes/HUB-004/producer` | — |


## `event streaming infrastructure setup (kafka topic and avro schema provisioning for manifest events)`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/HUB-004/scripts` | — |


## `event-driven logistics/manifest tracking (kafka integration testing for a control-tower spike)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-004/tests` | — |


## `event-driven messaging / control tower manifest event consumption (kafka + avro)`

| Capability | Modules | Routes |
|---|---|---|
| **consumer** | `spikes/HUB-004/consumer` | — |


## `event-driven messaging / kafka event publishing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event_library** | `event-library/src/event_library` | — |


## `event-driven messaging / kafka event publishing test harness`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `event-library/tests` | — |


## `event-driven workflow/journey orchestration schema contracts`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-004/schemas` | — |


## `integration hub — database provisioning and tenant/agent registry infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **Provisions and initializes the Integration Hub PostgreSQL database** | `db_configration` | — |


## `integration security testing for a saas connector hub (identity/token exchange, policy, audit, and pii filtering across salesforce/servicenow/zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-006/tests` | — |


## `integration/workflow orchestration hub`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/HUB-006/hub` | — |


## `journey workflow orchestration / api latency benchmarking spike`

| Capability | Modules | Routes |
|---|---|---|
| **rest-api** | `spikes/HUB-002/rest-api` | `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run` |


## `kubernetes deployment / infrastructure for the integration-hub service`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `k8s` | — |


## `llm inference / ai model integration`

| Capability | Modules | Routes |
|---|---|---|
| **client** | `src/reinvention_ai_integration_hub/services/litellm_service/client` | — |


## `llm integration / model inference gateway`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | — |


## `llm integration testing / multi-tenant ai gateway validation`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `src/reinvention_ai_integration_hub/services/litellm_service/test` | — |


## `llm prompt engineering / ai integration`

| Capability | Modules | Routes |
|---|---|---|
| **prompts** | `src/reinvention_ai_integration_hub/prompts` | — |


## `llm proxy infrastructure / multi-tenant ai gateway`

| Capability | Modules | Routes |
|---|---|---|
| **litellm_service** | `src/reinvention_ai_integration_hub/services/litellm_service` | — |


## `marketplace api testing / oauth secret management`

| Capability | Modules | Routes |
|---|---|---|
| **Marketplace API** | `bruno-collection/Marketplace API` | — |


## `mcp (model context protocol) server infrastructure spike / proof-of-concept`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-002** | `spikes/HUB-002` | — |


## `mcp (model context protocol) tooling / journey orchestration client`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-client** | `spikes/HUB-002/mcp-client` | — |


## `mcp server integration/performance testing for journey orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-002/tests` | — |


## `multi-region / multi-tenant data residency and routing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/SHARED-001/tests` | — |


## `multi-region data residency / tenant data compliance and geo-routing`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-001** | `spikes/SHARED-001` | — |


## `multi-region data residency and tenant access enforcement`

| Capability | Modules | Routes |
|---|---|---|
| **enforcement** | `spikes/SHARED-001/enforcement` | — |


## `multi-region tenant data residency / regional data governance`

| Capability | Modules | Routes |
|---|---|---|
| **api** | `spikes/SHARED-001/api` | `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access` |


## `multi-tenant / multi-region metadata management`

| Capability | Modules | Routes |
|---|---|---|
| **metadata** | `spikes/SHARED-001/metadata` | — |


## `multi-tenant / multi-region request routing`

| Capability | Modules | Routes |
|---|---|---|
| **Provides tenant-to-region routing logic for a multi-region system** | `spikes/SHARED-001/router` | — |


## `multi-tenant ai agent execution / configuration management`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/execution_service/repositories` | — |


## `multi-tenant ai agent platform configuration / uat environment provisioning`

| Capability | Modules | Routes |
|---|---|---|
| **uat01** | `migrations/seed_data/uat01` | — |


## `multi-tenant ai agent platform provisioning / development environment seeding`

| Capability | Modules | Routes |
|---|---|---|
| **dev01** | `migrations/seed_data/dev01` | — |


## `multi-tenant ai integration hub configuration (llm routing, agent registry, tenant provisioning)`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `config` | — |


## `multi-tenant conversational ai / chat completion backend with workflow orchestration (journey builder / itsm integration hub)`

| Capability | Modules | Routes |
|---|---|---|
| **.** | `.` | — |


## `multi-tenant memory/state persistence service`

| Capability | Modules | Routes |
|---|---|---|
| **memory** | `spikes/SHARED-002/services/memory` | `GET /get/{tenant_id}`, `GET /health`, `POST /store` |


## `multi-tenant multi-region data residency / data storage`

| Capability | Modules | Routes |
|---|---|---|
| **regions** | `spikes/SHARED-001/regions` | — |


## `multi-tenant saas configuration management for an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **tenantconfig** | `src/reinvention_ai_integration_hub/tenantconfig` | — |


## `multi-tenant temporal workflow orchestration infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `spikes/HUB-001/k8s` | — |


## `policy enforcement / authorization and governance for multi-tenant connector invocations (data residency, classification, compliance)`

| Capability | Modules | Routes |
|---|---|---|
| **policy** | `spikes/HUB-006/policy` | — |


## `quality assurance / automated testing for an ai integration hub (agent registry, chat completions, workflow orchestration, and itsm/servicenow integrations)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `tests` | `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`, `GET /v1/agents/type/hyperscalar`, `GET /v1/agents/{agent_id}`, `PATCH /v1/agents/{agent_id}`, `POST /v1/agents`, `POST /v1/agents/cache/invalidate`, `POST /v1/agents/{agent_id}/activate`, `POST /v1/agents/{agent_id}/deactivate`, `POST /v1/workflows/match` |


## `repository governance / contributor guidelines`

| Capability | Modules | Routes |
|---|---|---|
| **instructions** | `.github/instructions` | — |


## `request tracing / header validation for an execution service api`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/execution_service/utils` | `GET /example` |


## `security & compliance auditing`

| Capability | Modules | Routes |
|---|---|---|
| **audit** | `spikes/HUB-006/audit` | — |


## `security / authentication middleware for connector/hub integration`

| Capability | Modules | Routes |
|---|---|---|
| **shim** | `spikes/HUB-006/shim` | — |


## `service infrastructure / dependency management for a shared services spike`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/SHARED-002/services` | — |


## `spike/experiment artifacts for hub-003 (human-in-the-loop compilation outputs)`

| Capability | Modules | Routes |
|---|---|---|
| **compiled_outputs** | `spikes/HUB-003/compiled_outputs` | — |


## `test fixtures for llm-based transcript/summarization services`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — |


## `test fixtures for workflow and journey orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `tests/data` | — |


## `testing / qa for a journey manifest compiler (workflow orchestration dsl)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-003/tests` | — |


## `uncategorised`

| Capability | Modules | Routes |
|---|---|---|
| **subskills** | `skills/subskills` | — |


## `user journey orchestration / workflow modeling`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-003/schemas` | — |


## `workflow / plan template scaffolding for data processing pipelines`

| Capability | Modules | Routes |
|---|---|---|
| **templates** | `spikes/HUB-001/backend/app/templates` | — |


## `workflow execution service — api testing/tooling configuration`

| Capability | Modules | Routes |
|---|---|---|
| **environments** | `bruno-collection/Execution Service/environments` | — |


## `workflow orchestration / durable execution for agentic 'journey' automations with human-in-the-loop steps`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_executor** | `spikes/HUB-003/temporal_executor` | — |


## `workflow orchestration / durable execution of user journeys`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/execution_service/core` | — |


## `workflow orchestration / journey execution backend`

| Capability | Modules | Routes |
|---|---|---|
| **backend** | `spikes/HUB-001/backend` | — |


## `workflow orchestration / journey execution context retrieval`

| Capability | Modules | Routes |
|---|---|---|
| **workflow_context_source** | `src/reinvention_ai_integration_hub/services/workflow_context_source` | — |


## `workflow orchestration / journey manifest compilation for temporal`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-003** | `spikes/HUB-003` | — |


## `workflow orchestration / temporal-based execution hub (spike validation)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-001/tests` | — |


## `workflow orchestration and journey/plan execution for an automation hub integrating legacy enterprise services`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/HUB-001/backend/app/services` | — |


## `workflow orchestration infrastructure (temporal deployment configuration)`

| Capability | Modules | Routes |
|---|---|---|
| **helm** | `spikes/HUB-001/helm` | — |


## `workflow orchestration infrastructure / multi-tenant temporal deployment spike`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-001** | `spikes/HUB-001` | — |


## `workflow/journey execution orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/execution_service/services` | — |


## `workflow/journey execution orchestration (temporal-backed) within an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **Bootstraps and exposes the execution service as a FastAPI application module** | `src/execution_service` | — |


## `workflow/journey execution orchestration api (agentic execution service with human-in-the-loop planning)`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/execution_service/routers` | `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`, `GET /{journey_id}/stream`, `PATCH /{journey_id}`, `POST /{journey_id}/execute/stream`, `POST /{journey_id}/input`, `POST /{journey_id}/plan/approve`, `POST /{journey_id}/plan/attach`, `POST /{journey_id}/plan/complete`, `POST /{journey_id}/plan/indicative-context`, `POST /{journey_id}/plan/reject`, `POST /{journey_id}/plan/replan`, `POST /{journey_id}/plan/thinking-state`, `PUT /{journey_id}/steps/{step_id}/output` |


## `workflow/journey execution orchestration api testing`

| Capability | Modules | Routes |
|---|---|---|
| **Execution Service** | `bruno-collection/Execution Service` | — |


## `workflow/journey execution service api schemas`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/execution_service/models` | — |


## `workflow/journey orchestration - manifest compilation and validation`

| Capability | Modules | Routes |
|---|---|---|
| **compiler** | `spikes/HUB-003/compiler` | — |


## `workflow/journey orchestration test fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **inputs** | `spikes/HUB-002/inputs` | — |


## `workflow/journey orchestration with event-driven plan execution (likely kafka-based messaging)`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-001/backend/app/schemas` | — |


## `workflow/pipeline orchestration manifests (ci/cd journey definitions)`

| Capability | Modules | Routes |
|---|---|---|
| **manifests** | `spikes/HUB-003/manifests` | — |

