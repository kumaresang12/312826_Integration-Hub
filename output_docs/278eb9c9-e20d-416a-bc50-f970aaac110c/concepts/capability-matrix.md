# Enterprise multi-tenant AI/agent orchestration platform — LLM chat completion, agent registry (A2A/MCP), and durable multi-phase 'journey' workflow execution with Human-in-the-Loop Documentation — Capability matrix

One row per capability, with its bounded context, the modules that implement it, and the routes it exposes (when an HTTP surface is involved). Routes deep-link into the per-route reference page so readers can pivot from the domain view to the technical contract.

## `access control / policy enforcement for multi-tenant data connectors with data governance (residency, classification) concerns`

| Capability | Modules | Routes |
|---|---|---|
| **policy** | `spikes/HUB-006/policy` | — |


## `agent-to-agent (a2a) protocol integration and inter-agent task delegation/discovery`

| Capability | Modules | Routes |
|---|---|---|
| **a2a** | `src/reinvention_ai_integration_hub/agent_matching/a2a` | `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills` |


## `agentic ai orchestration and tool integration (llm agents, mcp tool protocol, agent-to-agent messaging, workflow planning)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/reinvention_ai_integration_hub/core` | — |


## `ai agent journey execution, streaming orchestration, and integration hub infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **helpers** | `src/reinvention_ai_integration_hub/helpers` | — |


## `ai agent orchestration / workflow-to-agent assignment for an integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **agent_matching** | `src/reinvention_ai_integration_hub/agent_matching` | — |


## `ai agent orchestration and multi-tenant integration platform persistence layer`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/reinvention_ai_integration_hub/repositories` | — |


## `ai assistant tooling / mcp server for orchestrating multi-step 'journey' workflows (notes and todos management)`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-server** | `spikes/HUB-002/mcp-server` | — |


## `ai integration hub observability and request validation — control team lifecycle event telemetry and api header hygiene`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/reinvention_ai_integration_hub/utils` | `GET /example` |


## `ai workflow execution / mcp tool orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/reinvention_ai_integration_hub/executor` | — |


## `ai workflow/journey execution orchestration (temporal-backed agent execution service)`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/execution_service/routers` | `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`, `GET /{journey_id}/stream`, `PATCH /{journey_id}`, `POST /{journey_id}/execute/stream`, `POST /{journey_id}/input`, `POST /{journey_id}/plan/approve`, `POST /{journey_id}/plan/attach`, `POST /{journey_id}/plan/complete`, `POST /{journey_id}/plan/indicative-context`, `POST /{journey_id}/plan/reject`, `POST /{journey_id}/plan/replan`, `POST /{journey_id}/plan/thinking-state`, `PUT /{journey_id}/steps/{step_id}/output` |


## `ai/llm integration and model inference orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | — |


## `ai/llm integration hub — a service aggregating chat, agent, model, and evaluation apis for an enterprise 'reinvention' platform`

| Capability | Modules | Routes |
|---|---|---|
| **reinvention_ai_integration_hub** | `src/reinvention_ai_integration_hub` | — |


## `ai/llm integration hub — http api layer for multi-tenant chat completion, agent registry, and model management`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/reinvention_ai_integration_hub/routers` | `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`, `GET /{chat_id}`, `PATCH /{agent_id}`, `POST /cache/invalidate`, `POST /completions`, `POST /completions/stream` |


## `ai/llm model integration and inference orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **client** | `src/reinvention_ai_integration_hub/services/litellm_service/client` | — |


## `ai/llm prompt engineering for an agent integration platform`

| Capability | Modules | Routes |
|---|---|---|
| **prompts** | `src/reinvention_ai_integration_hub/prompts` | — |


## `api testing / secrets management for a marketplace platform`

| Capability | Modules | Routes |
|---|---|---|
| **Marketplace API** | `bruno-collection/Marketplace API` | — |


## `api testing / workflow automation and agent orchestration (journey builder)`

| Capability | Modules | Routes |
|---|---|---|
| **jounery builder service** | `bruno-collection/jounery builder service` | — |


## `application configuration management for a connector/integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `spikes/HUB-006/config` | — |


## `authorization / policy enforcement (dev configuration)`

| Capability | Modules | Routes |
|---|---|---|
| **opa** | `spikes/SHARED-002/configs/opa` | — |


## `automated testing / qa for an ai integration and agent orchestration platform (chat completions, agent registry, workflow matching, itsm/servicenow integrations)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `tests` | `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`, `GET /v1/agents/type/hyperscalar`, `GET /v1/agents/{agent_id}`, `PATCH /v1/agents/{agent_id}`, `POST /v1/agents`, `POST /v1/agents/cache/invalidate`, `POST /v1/agents/{agent_id}/activate`, `POST /v1/agents/{agent_id}/deactivate`, `POST /v1/workflows/match` |


## `backend application configuration / infrastructure for an mcp + kafka integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **Provides centralized application configuration for the HUB-001 backend spike** | `spikes/HUB-001/backend/app/core` | — |


## `backend application package (hub-001 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **app** | `spikes/HUB-001/backend/app` | — |


## `compliance and audit logging`

| Capability | Modules | Routes |
|---|---|---|
| **audit** | `spikes/HUB-006/audit` | — |


## `connector governance / api gateway for policy-enforced external integrations`

| Capability | Modules | Routes |
|---|---|---|
| **gateway** | `spikes/HUB-006/gateway` | — |


## `control tower event streaming / kafka-based manifest event consumption`

| Capability | Modules | Routes |
|---|---|---|
| **consumer** | `spikes/HUB-004/consumer` | — |


## `data processing journey/pipeline orchestration (spike test fixtures)`

| Capability | Modules | Routes |
|---|---|---|
| **inputs** | `spikes/HUB-002/inputs` | — |


## `database migration / deployment tooling`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `scripts` | — |


## `database migration / seed data for multi-tenant ai agent platform (devops environment)`

| Capability | Modules | Routes |
|---|---|---|
| **devops11** | `migrations/seed_data/devops11` | — |


## `database provisioning / infrastructure setup for a multi-tenant integration hub with an agent registry`

| Capability | Modules | Routes |
|---|---|---|
| **db_configration** | `db_configration` | — |


## `database schema and seed-data migrations for a multi-tenant integration hub / agent registry platform`

| Capability | Modules | Routes |
|---|---|---|
| **versions** | `migrations/versions` | — |


## `database schema migration / devops tooling`

| Capability | Modules | Routes |
|---|---|---|
| **Provides the Alembic database migration infrastructure for the project** | `migrations` | — |


## `database seed/fixture data for a multi-tenant ai agent orchestration platform (demo02 environment)`

| Capability | Modules | Routes |
|---|---|---|
| **demo02** | `migrations/seed_data/demo02` | — |


## `demo tenant seeding / initial configuration for a multi-tenant agentic ai platform`

| Capability | Modules | Routes |
|---|---|---|
| **demo01** | `migrations/seed_data/demo01` | — |


## `developer tooling / ai assistant configuration`

| Capability | Modules | Routes |
|---|---|---|
| **instructions** | `.github/instructions` | — |


## `developer tooling / local environment bootstrap`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/SHARED-002/scripts` | — |


## `developer tooling / local infrastructure orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-002** | `spikes/SHARED-002` | — |


## `development environment seeding for a multi-tenant ai agent platform`

| Capability | Modules | Routes |
|---|---|---|
| **dev01** | `migrations/seed_data/dev01` | — |


## `devops / ci-cd automation for integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **Defines the GitHub Actions CI/CD pipeline for the Integration Hub project** | `.github/workflows` | — |


## `durable workflow orchestration for agent-based journey/plan execution with human-in-the-loop controls`

| Capability | Modules | Routes |
|---|---|---|
| **temporal** | `src/execution_service/executor/temporal` | — |


## `enterprise ai assistant configuration for integration hub / journey builder — covering itsm incident resolution, enterprise transformation journey planning, and knowledge-base q&a`

| Capability | Modules | Routes |
|---|---|---|
| **skills** | `skills` | — |


## `enterprise ai integration platform — tenant-aware chat completion, agent registry/a2a interoperability, and workflow planning`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/reinvention_ai_integration_hub/models` | — |


## `enterprise integration / secure connector hub (salesforce, servicenow, zendesk) with threat and pii policy enforcement`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-006** | `spikes/HUB-006` | — |


## `enterprise integration security / saas connector authentication and governance`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-006/tests` | — |


## `enterprise saas integration / crm / itsm / customer support connectors (poc for a data hub or pii-aware integration platform)`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `spikes/HUB-006/connectors` | — |


## `event publishing / messaging infrastructure testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `event-library/tests` | — |


## `event streaming / kafka infrastructure provisioning for the skyhigh manifest events pipeline`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/HUB-004/scripts` | — |


## `event streaming / message publishing infrastructure for a manifest event pipeline (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **producer** | `spikes/HUB-004/producer` | — |


## `event-driven messaging / kafka event publishing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event_library** | `event-library/src/event_library` | — |


## `event-driven messaging / kafka integration for the reinvention ai platform`

| Capability | Modules | Routes |
|---|---|---|
| **event-library** | `event-library` | — |


## `event-driven messaging / manifest tracking (kafka integration spike)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-004/tests` | — |


## `event-driven messaging infrastructure / manifest lifecycle event streaming`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-004** | `spikes/HUB-004` | — |


## `http request validation and observability/tracing support within an execution service`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/execution_service/utils` | `GET /example` |


## `identity and access management (keycloak-based authentication/authorization for an ai integration hub)`

| Capability | Modules | Routes |
|---|---|---|
| **auth** | `src/reinvention_ai_integration_hub/auth` | — |


## `infrastructure / deployment configuration for temporal workflow orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **helm** | `spikes/HUB-001/helm` | — |


## `infrastructure / kubernetes deployment configuration for an integration-hub api service`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `k8s` | — |


## `journey execution / mcp tooling spike (hub-002)`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-client** | `spikes/HUB-002/mcp-client` | — |


## `journey execution orchestration / durable workflow state management`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/execution_service/core` | — |


## `journey manifest compilation/validation testing (workflow or process orchestration dsl)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-003/tests` | — |


## `journey manifest schema validation and compilation (spike/prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-003** | `spikes/HUB-003` | — |


## `journey orchestration / workflow execution api (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **rest-api** | `spikes/HUB-002/rest-api` | `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run` |


## `journey/request orchestration hub in a microservice architecture`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/SHARED-002/services/hub` | `GET /health`, `POST /journey` |


## `llm gateway testing / observability artifacts for the litellm service integration`

| Capability | Modules | Routes |
|---|---|---|
| **Stores JSON test output artifacts generated by the litellm_service test suite** | `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — |


## `llm proxy / ai model gateway infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **litellm_service** | `src/reinvention_ai_integration_hub/services/litellm_service` | — |


## `llm proxy/gateway infrastructure for ai integration`

| Capability | Modules | Routes |
|---|---|---|
| **server** | `src/reinvention_ai_integration_hub/services/litellm_service/server` | — |


## `llm service integration testing and validation (performance, multi-tenancy, throttling, summarization)`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `src/reinvention_ai_integration_hub/services/litellm_service/test` | — |


## `mcp (model context protocol) journey orchestration — testing/validation for a spike comparing mcp vs rest protocols`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-002/tests` | — |


## `model context protocol (mcp) server proof-of-concept / developer infrastructure spike`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-002** | `spikes/HUB-002` | — |


## `multi-region data residency and compliance (tenant data locality)`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-001** | `spikes/SHARED-001` | — |


## `multi-region data residency and tenant routing (compliance/data sovereignty)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/SHARED-001/tests` | — |


## `multi-region tenant data isolation and access control (data residency / saas multi-tenancy)`

| Capability | Modules | Routes |
|---|---|---|
| **api** | `spikes/SHARED-001/api` | `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access` |


## `multi-region tenant data storage / data residency`

| Capability | Modules | Routes |
|---|---|---|
| **regions** | `spikes/SHARED-001/regions` | — |


## `multi-tenant agent execution / configuration management`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/execution_service/repositories` | — |


## `multi-tenant ai agent platform seed data / environment provisioning`

| Capability | Modules | Routes |
|---|---|---|
| **uat01** | `migrations/seed_data/uat01` | — |


## `multi-tenant ai chat/integration platform (journey builder api) with mcp tool integration and temporal workflow orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **.** | `.` | — |


## `multi-tenant ai/llm integration hub configuration (agent marketplace, model routing, enterprise memory)`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `config` | — |


## `multi-tenant configuration management / persistence for an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **tenantconfig** | `src/reinvention_ai_integration_hub/tenantconfig` | — |


## `multi-tenant data residency and regional access compliance`

| Capability | Modules | Routes |
|---|---|---|
| **enforcement** | `spikes/SHARED-001/enforcement` | — |


## `multi-tenant request routing / regional data residency`

| Capability | Modules | Routes |
|---|---|---|
| **router** | `spikes/SHARED-001/router` | — |


## `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `spikes/HUB-001/k8s` | — |


## `multi-tenant, multi-region metadata management (tenant configuration/routing infrastructure)`

| Capability | Modules | Routes |
|---|---|---|
| **metadata** | `spikes/SHARED-001/metadata` | — |


## `security / authentication and threat validation boundary for a connector hub`

| Capability | Modules | Routes |
|---|---|---|
| **shim** | `spikes/HUB-006/shim` | — |


## `service infrastructure / dependency management for an api services spike`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/SHARED-002/services` | — |


## `spike/experimental compiled output artifacts for human-in-the-loop workflow prototyping`

| Capability | Modules | Routes |
|---|---|---|
| **compiled_outputs** | `spikes/HUB-003/compiled_outputs` | — |


## `system architecture and developer documentation for an integration hub / agent orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **docs** | `docs` | — |


## `temporal workflow orchestration infrastructure and multi-tenant deployment spike`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-001** | `spikes/HUB-001` | — |


## `tenant-scoped memory/state storage for a multi-tenant agent or action-tracking system`

| Capability | Modules | Routes |
|---|---|---|
| **memory** | `spikes/SHARED-002/services/memory` | `GET /get/{tenant_id}`, `GET /health`, `POST /store` |


## `test fixtures for llm/transcript-processing services`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — |


## `test fixtures for workflow/journey orchestration and agent matching`

| Capability | Modules | Routes |
|---|---|---|
| **Holds static JSON fixture data used by the test suite** | `tests/data` | — |


## `travel/journey planning configuration fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **configs** | `spikes/SHARED-002/configs` | — |


## `uncategorised`

| Capability | Modules | Routes |
|---|---|---|
| **(no responsibility returned)** | `src/execution_service/executor` | — |
| **(no responsibility returned)** | `src/reinvention_ai_integration_hub/services` | — |
| **subskills** | `skills/subskills` | — |


## `workflow execution context retrieval for ai-assisted workflow inspection (workflow ask mode)`

| Capability | Modules | Routes |
|---|---|---|
| **workflow_context_source** | `src/reinvention_ai_integration_hub/services/workflow_context_source` | — |


## `workflow execution orchestration (temporal-based journey/workflow execution service)`

| Capability | Modules | Routes |
|---|---|---|
| **execution_service** | `src/execution_service` | — |


## `workflow execution service api testing / local development configuration`

| Capability | Modules | Routes |
|---|---|---|
| **environments** | `bruno-collection/Execution Service/environments` | — |


## `workflow orchestration / integration platform`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/HUB-006/hub` | — |


## `workflow orchestration / journey execution engine (hitl-capable)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_executor** | `spikes/HUB-003/temporal_executor` | — |


## `workflow orchestration / journey execution runtime (temporal-based backend spike)`

| Capability | Modules | Routes |
|---|---|---|
| **backend** | `spikes/HUB-001/backend` | — |


## `workflow orchestration / journey manifest specification`

| Capability | Modules | Routes |
|---|---|---|
| **manifests** | `spikes/HUB-003/manifests` | — |


## `workflow orchestration / temporal-based data processing pipeline (hub spike)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-001/tests` | — |


## `workflow orchestration and customer journey automation (temporal-driven plan/journey execution with mcp integration for ai-assisted code and workflow generation)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/HUB-001/backend/app/services` | — |


## `workflow orchestration infrastructure (temporal integration)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_service** | `src/reinvention_ai_integration_hub/services/temporal_service` | — |


## `workflow/journey event streaming and observability (avro-based event schema contracts)`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-004/schemas` | — |


## `workflow/journey execution api contracts`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/execution_service/models` | — |


## `workflow/journey execution orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/execution_service/services` | — |


## `workflow/journey orchestration and execution api testing (agent-based multi-phase workflows with hitl controls)`

| Capability | Modules | Routes |
|---|---|---|
| **Execution Service** | `bruno-collection/Execution Service` | — |


## `workflow/journey orchestration compilation (agentic workflow definition tooling)`

| Capability | Modules | Routes |
|---|---|---|
| **compiler** | `spikes/HUB-003/compiler` | — |


## `workflow/journey orchestration manifest validation`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-003/schemas` | — |


## `workflow/journey orchestration with plan execution and event-driven observability`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-001/backend/app/schemas` | — |


## `workflow/plan templating for a plan-execution or orchestration hub`

| Capability | Modules | Routes |
|---|---|---|
| **templates** | `spikes/HUB-001/backend/app/templates` | — |

