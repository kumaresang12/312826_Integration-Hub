# Multi-tenant AI/LLM agent orchestration and enterprise workflow (‘journey’) execution Documentation — Capability matrix

One row per capability, with its bounded context, the modules that implement it, and the routes it exposes (when an HTTP surface is involved). Routes deep-link into the per-route reference page so readers can pivot from the domain view to the technical contract.

## `agent orchestration / demo environment seeding`

| Capability | Modules | Routes |
|---|---|---|
| **demo02** | `migrations/seed_data/demo02` | — |


## `agent registry / configuration management within an agent execution platform`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/execution_service/repositories` | — |


## `agent-to-agent (a2a) protocol integration and remote agent task delegation within an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **a2a** | `src/reinvention_ai_integration_hub/agent_matching/a2a` | `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills` |


## `ai agent integration hub — persistence layer for multi-tenant agent orchestration and workflow management`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/reinvention_ai_integration_hub/repositories` | — |


## `ai agent orchestration / conversational journey execution infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **helpers** | `src/reinvention_ai_integration_hub/helpers` | — |


## `ai agent orchestration and integration platform (multi-tenant chat, agent registry with a2a protocol, workflow planning, and rag/context-building)`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/reinvention_ai_integration_hub/models` | — |


## `ai agent orchestration and model context protocol (mcp) tool integration`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/reinvention_ai_integration_hub/core` | — |


## `ai agent orchestration and workflow-step-to-agent assignment`

| Capability | Modules | Routes |
|---|---|---|
| **agent_matching** | `src/reinvention_ai_integration_hub/agent_matching` | — |


## `ai agent workflow orchestration and execution (journey/plan runtime with hitl support)`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/execution_service/executor` | — |


## `ai integration hub / journey builder platform orchestrating chat completions and workflow execution over temporal`

| Capability | Modules | Routes |
|---|---|---|
| **Repository root for the Reinvention AI Integration Hub / Journey Builder API** | `.` | — |


## `ai workflow orchestration / mcp tool selection for executing plan steps (market research automation)`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/reinvention_ai_integration_hub/executor` | — |


## `ai/agent orchestration and integration hub testing (agent registry, workflow-to-agent matching, chat completions with caching, and itsm/servicenow integrations)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `tests` | `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`, `GET /v1/agents/type/hyperscalar`, `GET /v1/agents/{agent_id}`, `PATCH /v1/agents/{agent_id}`, `POST /v1/agents`, `POST /v1/agents/cache/invalidate`, `POST /v1/agents/{agent_id}/activate`, `POST /v1/agents/{agent_id}/deactivate`, `POST /v1/workflows/match` |


## `ai/llm integration and model inference orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **client** | `src/reinvention_ai_integration_hub/services/litellm_service/client` | — |


## `ai/llm integration hub — a multi-tenant service orchestrating chat, model evaluation, and agent execution via fastapi`

| Capability | Modules | Routes |
|---|---|---|
| **reinvention_ai_integration_hub** | `src/reinvention_ai_integration_hub` | — |


## `ai/llm integration hub — http api layer for multi-tenant chat completions, agent registry, and model orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/reinvention_ai_integration_hub/routers` | `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`, `GET /{chat_id}`, `PATCH /{agent_id}`, `POST /cache/invalidate`, `POST /completions`, `POST /completions/stream` |


## `ai/llm proxy infrastructure and model routing (litellm + mcp server configuration management)`

| Capability | Modules | Routes |
|---|---|---|
| **litellm_service** | `src/reinvention_ai_integration_hub/services/litellm_service` | — |


## `api testing / developer tooling for an agent orchestration and journey/workflow builder platform (a2a protocol)`

| Capability | Modules | Routes |
|---|---|---|
| **jounery builder service** | `bruno-collection/jounery builder service` | — |


## `api testing / workflow execution service configuration`

| Capability | Modules | Routes |
|---|---|---|
| **environments** | `bruno-collection/Execution Service/environments` | — |


## `application configuration / infrastructure settings for a backend hub integrating mcp services, kafka, and a schema registry`

| Capability | Modules | Routes |
|---|---|---|
| **Provides centralized application configuration for the HUB-001 backend spike** | `spikes/HUB-001/backend/app/core` | — |


## `authentication & authorization (identity/access management via keycloak)`

| Capability | Modules | Routes |
|---|---|---|
| **auth** | `src/reinvention_ai_integration_hub/auth` | — |


## `authorization / policy enforcement (development configuration)`

| Capability | Modules | Routes |
|---|---|---|
| **opa** | `spikes/SHARED-002/configs/opa` | — |


## `authorization / policy enforcement for multi-tenant connector invocations`

| Capability | Modules | Routes |
|---|---|---|
| **policy** | `spikes/HUB-006/policy` | — |


## `backend application package initialization`

| Capability | Modules | Routes |
|---|---|---|
| **app** | `spikes/HUB-001/backend/app` | — |


## `canvas journey workflow orchestration via mcp (model context protocol)`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-client** | `spikes/HUB-002/mcp-client` | — |


## `ci/cd pipeline configuration for a python-based integration hub deployed to kubernetes`

| Capability | Modules | Routes |
|---|---|---|
| **Defines the GitHub Actions CI/CD entrypoint for the Integration Hub application** | `.github/workflows` | — |


## `compliance / audit logging for an integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **audit** | `spikes/HUB-006/audit` | — |


## `configuration management for api connector/integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `spikes/HUB-006/config` | — |


## `cross-cutting observability and request validation for an ai integration/orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/reinvention_ai_integration_hub/utils` | `GET /example` |


## `database migration tooling / devops`

| Capability | Modules | Routes |
|---|---|---|
| **Provides standalone operational scripts for the project** | `scripts` | — |


## `database provisioning and schema management for a multi-tenant integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **db_configration** | `db_configration` | — |


## `database schema and seed-data migrations for a multi-tenant integration hub / agent registry platform`

| Capability | Modules | Routes |
|---|---|---|
| **versions** | `migrations/versions` | — |


## `database schema management / devops tooling`

| Capability | Modules | Routes |
|---|---|---|
| **migrations** | `migrations` | — |


## `demo/seed data provisioning for a multi-agent system`

| Capability | Modules | Routes |
|---|---|---|
| **demo01** | `migrations/seed_data/demo01` | — |


## `developer infrastructure / local environment tooling`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-002** | `spikes/SHARED-002` | — |


## `developer tooling / ai assistant configuration`

| Capability | Modules | Routes |
|---|---|---|
| **instructions** | `.github/instructions` | — |


## `developer tooling / local environment bootstrap`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/SHARED-002/scripts` | — |


## `development environment seeding / configuration bootstrap for a multi-tenant agent orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **dev01** | `migrations/seed_data/dev01` | — |


## `devops agent orchestration / system seeding`

| Capability | Modules | Routes |
|---|---|---|
| **devops11** | `migrations/seed_data/devops11` | — |


## `distributed workflow orchestration infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_service** | `src/reinvention_ai_integration_hub/services/temporal_service` | — |


## `durable workflow orchestration for ai agent journey/plan execution (execution backend)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal** | `src/execution_service/executor/temporal` | — |


## `enterprise ai assistant configuration for transformation journeys, itsm automation, and knowledge-based q&a`

| Capability | Modules | Routes |
|---|---|---|
| **skills** | `skills` | — |


## `enterprise integration / secure connector gateway for third-party saas platforms (salesforce, servicenow, zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-006** | `spikes/HUB-006` | — |


## `enterprise saas integrations (crm / itsm / customer support) for a security-audited data hub poc`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `spikes/HUB-006/connectors` | — |


## `event publishing / observability testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `event-library/tests` | — |


## `event streaming / manifest event publishing (kafka-based messaging spike, hub-004)`

| Capability | Modules | Routes |
|---|---|---|
| **producer** | `spikes/HUB-004/producer` | — |


## `event streaming / messaging infrastructure (kafka producer library)`

| Capability | Modules | Routes |
|---|---|---|
| **event-library** | `event-library` | — |


## `event streaming / observability infrastructure spike`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-004** | `spikes/HUB-004` | — |


## `event streaming / workflow event schemas (avro contracts for journey and step tracking)`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-004/schemas` | — |


## `event-driven messaging / control tower observability for manifest processing`

| Capability | Modules | Routes |
|---|---|---|
| **Provides a Kafka-based Control Tower consumer that subscribes to the `skyhigh** | `spikes/HUB-004/consumer` | — |


## `event-driven messaging / kafka integration testing for a control-tower / manifest tracking system`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-004/tests` | — |


## `event-driven messaging infrastructure / kafka event publishing`

| Capability | Modules | Routes |
|---|---|---|
| **event_library** | `event-library/src/event_library` | — |


## `infrastructure / deployment configuration for a workflow orchestration hub`

| Capability | Modules | Routes |
|---|---|---|
| **Provides Helm chart values (`temporal-values** | `spikes/HUB-001/helm` | — |


## `integration governance / connector orchestration for enterprise saas systems (crm, itsm, customer support)`

| Capability | Modules | Routes |
|---|---|---|
| **gateway** | `spikes/HUB-006/gateway` | — |


## `integration hub / developer documentation`

| Capability | Modules | Routes |
|---|---|---|
| **docs** | `docs` | — |


## `integration/workflow orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/HUB-006/hub` | — |


## `journey compilation/execution api (performance spike comparing rest vs rpc)`

| Capability | Modules | Routes |
|---|---|---|
| **rest-api** | `spikes/HUB-002/rest-api` | `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run` |


## `journey manifest compilation and temporal workflow orchestration (proof-of-concept spike)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-003** | `spikes/HUB-003` | — |


## `journey manifest compilation and validation testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-003/tests` | — |


## `journey orchestration / tenant-scoped event processing (test fixtures)`

| Capability | Modules | Routes |
|---|---|---|
| **configs** | `spikes/SHARED-002/configs` | — |


## `journey orchestration / workflow execution exposed via the model context protocol (mcp)`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-server** | `spikes/HUB-002/mcp-server` | — |


## `journey orchestration hub / api gateway for a multi-service memory-storage spike`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/SHARED-002/services/hub` | `GET /health`, `POST /journey` |


## `journey/pipeline execution test fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **inputs** | `spikes/HUB-002/inputs` | — |


## `kafka/schema registry provisioning for manifest event streaming (skyhigh hub spike)`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/HUB-004/scripts` | — |


## `kubernetes deployment / infrastructure-as-code for the integration-hub api service`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `k8s` | — |


## `llm integration / ai model inference connectivity`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | — |


## `llm integration testing / observability artifacts`

| Capability | Modules | Routes |
|---|---|---|
| **Stores JSON test output artifacts produced by the litellm_service test suite** | `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — |


## `llm integration testing and benchmarking (multi-tenant ai gateway qa)`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `src/reinvention_ai_integration_hub/services/litellm_service/test` | — |


## `llm prompt engineering / ai agent orchestration templates`

| Capability | Modules | Routes |
|---|---|---|
| **prompts** | `src/reinvention_ai_integration_hub/prompts` | — |


## `llm proxy / ai model gateway infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **server** | `src/reinvention_ai_integration_hub/services/litellm_service/server` | — |


## `marketplace api testing / secrets management integration`

| Capability | Modules | Routes |
|---|---|---|
| **Marketplace API** | `bruno-collection/Marketplace API` | — |


## `mcp (model context protocol) server prototyping / developer journey tooling`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-002** | `spikes/HUB-002` | — |


## `mcp journey workflow orchestration — spike/prototype testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-002/tests` | — |


## `multi-region data residency and tenant compliance architecture`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-001** | `spikes/SHARED-001` | — |


## `multi-region data residency and tenant routing (compliance/geo-partitioning)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/SHARED-001/tests` | — |


## `multi-region multi-tenant data storage / data residency`

| Capability | Modules | Routes |
|---|---|---|
| **regions** | `spikes/SHARED-001/regions` | — |


## `multi-region tenant data residency and access control (data sovereignty / regional isolation)`

| Capability | Modules | Routes |
|---|---|---|
| **api** | `spikes/SHARED-001/api` | `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access` |


## `multi-tenant / multi-region metadata management`

| Capability | Modules | Routes |
|---|---|---|
| **metadata** | `spikes/SHARED-001/metadata` | — |


## `multi-tenant ai agent platform provisioning / environment seeding (uat)`

| Capability | Modules | Routes |
|---|---|---|
| **uat01** | `migrations/seed_data/uat01` | — |


## `multi-tenant ai/llm integration hub configuration and agent marketplace`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `config` | — |


## `multi-tenant configuration management / tenant onboarding infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **Provides tenant configuration persistence and retrieval for the integration hub** | `src/reinvention_ai_integration_hub/tenantconfig` | — |


## `multi-tenant data residency / regional access control`

| Capability | Modules | Routes |
|---|---|---|
| **enforcement** | `spikes/SHARED-001/enforcement` | — |


## `multi-tenant geographic request routing / data residency`

| Capability | Modules | Routes |
|---|---|---|
| **router** | `spikes/SHARED-001/router` | — |


## `multi-tenant memory/state storage microservice`

| Capability | Modules | Routes |
|---|---|---|
| **memory** | `spikes/SHARED-002/services/memory` | `GET /get/{tenant_id}`, `GET /health`, `POST /store` |


## `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `spikes/HUB-001/k8s` | — |


## `request/observability header validation for an execution service api`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/execution_service/utils` | `GET /example` |


## `security / authentication and threat mediation layer for an integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **shim** | `spikes/HUB-006/shim` | — |


## `security, compliance, and integration testing for an enterprise saas connector hub (salesforce/servicenow/zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-006/tests` | — |


## `service dependency/environment configuration for a shared spike prototype`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/SHARED-002/services` | — |


## `spike/prototype output artifacts for a hub feature (hub-003), likely involving branching workflows and human-in-the-loop processes`

| Capability | Modules | Routes |
|---|---|---|
| **compiled_outputs** | `spikes/HUB-003/compiled_outputs` | — |


## `test fixtures for llm-based transcript/conversation processing`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — |


## `test fixtures for workflow orchestration and agent-matching`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `tests/data` | — |


## `uncategorised`

| Capability | Modules | Routes |
|---|---|---|
| **(no responsibility returned)** | `src/reinvention_ai_integration_hub/services` | — |
| **subskills** | `skills/subskills` | — |


## `workflow execution planning and event observability`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-001/backend/app/schemas` | — |


## `workflow orchestration / customer journey execution (temporal-driven backend spike)`

| Capability | Modules | Routes |
|---|---|---|
| **backend** | `spikes/HUB-001/backend` | — |


## `workflow orchestration / distributed system reliability testing (temporal-based data processing hub)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-001/tests` | — |


## `workflow orchestration / durable execution for journey planning and execution`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/execution_service/core` | — |


## `workflow orchestration / journey execution engine (hub-003 spike) with human-in-the-loop support built on temporal`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_executor** | `spikes/HUB-003/temporal_executor` | — |


## `workflow orchestration / temporal-based workflow execution context retrieval for ai integration`

| Capability | Modules | Routes |
|---|---|---|
| **workflow_context_source** | `src/reinvention_ai_integration_hub/services/workflow_context_source` | — |


## `workflow orchestration and execution (temporal-based) for ai/agent journey and plan execution, with observability event streaming`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/HUB-001/backend/app/services` | — |


## `workflow orchestration infrastructure / multi-tenant temporal cluster spike`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-001** | `spikes/HUB-001` | — |


## `workflow/journey execution and orchestration api testing`

| Capability | Modules | Routes |
|---|---|---|
| **Execution Service** | `bruno-collection/Execution Service` | — |


## `workflow/journey execution orchestration (temporal-backed)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/execution_service/services` | — |


## `workflow/journey execution orchestration api layer`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/execution_service/routers` | `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`, `GET /{journey_id}/stream`, `PATCH /{journey_id}`, `POST /{journey_id}/execute/stream`, `POST /{journey_id}/input`, `POST /{journey_id}/plan/approve`, `POST /{journey_id}/plan/attach`, `POST /{journey_id}/plan/complete`, `POST /{journey_id}/plan/indicative-context`, `POST /{journey_id}/plan/reject`, `POST /{journey_id}/plan/replan`, `POST /{journey_id}/plan/thinking-state`, `PUT /{journey_id}/steps/{step_id}/output` |


## `workflow/journey execution orchestration service (temporal-based)`

| Capability | Modules | Routes |
|---|---|---|
| **Bootstraps and exposes the execution service as a FastAPI application** | `src/execution_service` | — |


## `workflow/journey execution service api contracts`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/execution_service/models` | — |


## `workflow/journey orchestration (ci/cd pipeline manifests)`

| Capability | Modules | Routes |
|---|---|---|
| **manifests** | `spikes/HUB-003/manifests` | — |


## `workflow/journey orchestration schema definitions`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-003/schemas` | — |


## `workflow/journey orchestration — manifest compilation and validation pipeline`

| Capability | Modules | Routes |
|---|---|---|
| **compiler** | `spikes/HUB-003/compiler` | — |


## `workflow/plan template generation for data processing pipelines`

| Capability | Modules | Routes |
|---|---|---|
| **templates** | `spikes/HUB-001/backend/app/templates` | — |

