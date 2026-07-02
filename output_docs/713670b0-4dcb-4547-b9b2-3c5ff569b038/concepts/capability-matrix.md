# Multi-tenant AI/LLM agent orchestration and workflow (journey) execution platform for enterprise automation (ITSM, integration hub) Documentation — Capability matrix

One row per capability, with its bounded context, the modules that implement it, and the routes it exposes (when an HTTP surface is involved). Routes deep-link into the per-route reference page so readers can pivot from the domain view to the technical contract.

## `access control / policy enforcement for connector invocations in a data hub / integration platform`

| Capability | Modules | Routes |
|---|---|---|
| **policy** | `spikes/HUB-006/policy` | — |


## `agent-to-agent (a2a) protocol interoperability and agent discovery/task delegation within an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **a2a** | `src/reinvention_ai_integration_hub/agent_matching/a2a` | `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills` |


## `agentic ai orchestration and tool integration (mcp/a2a protocols)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/reinvention_ai_integration_hub/core` | — |


## `ai agent integration hub / multi-tenant workflow orchestration persistence`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/reinvention_ai_integration_hub/repositories` | — |


## `ai agent orchestration / journey (workflow) builder api testing`

| Capability | Modules | Routes |
|---|---|---|
| **jounery builder service** | `bruno-collection/jounery builder service` | — |


## `ai agent orchestration and streaming response infrastructure for a journey-building integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **helpers** | `src/reinvention_ai_integration_hub/helpers` | — |


## `ai agent orchestration and workflow routing`

| Capability | Modules | Routes |
|---|---|---|
| **agent_matching** | `src/reinvention_ai_integration_hub/agent_matching` | — |


## `ai agent workflow orchestration and execution (multi-agent journey/plan runtime with hitl)`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/execution_service/executor` | — |


## `ai integration hub / journey builder — orchestration platform for chat completions and workflow execution (temporal-based) in an itsm / enterprise automation domain`

| Capability | Modules | Routes |
|---|---|---|
| **.** | `.` | — |


## `ai workflow orchestration / mcp tool routing for integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **executor** | `src/reinvention_ai_integration_hub/executor` | — |


## `ai/llm integration and orchestration platform (multi-tenant ai service hub)`

| Capability | Modules | Routes |
|---|---|---|
| **reinvention_ai_integration_hub** | `src/reinvention_ai_integration_hub` | — |


## `ai/llm integration platform api layer (multi-tenant chat, agent registry, and model orchestration)`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/reinvention_ai_integration_hub/routers` | `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`, `GET /{chat_id}`, `PATCH /{agent_id}`, `POST /cache/invalidate`, `POST /completions`, `POST /completions/stream` |


## `ai/llm integration platform — multi-tenant orchestration of agents, chat completions, workflows, and agent-to-agent protocol interoperability`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/reinvention_ai_integration_hub/models` | — |


## `ai/llm integration test fixtures (meeting and call transcripts)`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `src/reinvention_ai_integration_hub/services/litellm_service/test/data` | — |


## `ai/llm integration testing (multi-tenant llm proxy validation and performance benchmarking)`

| Capability | Modules | Routes |
|---|---|---|
| **test** | `src/reinvention_ai_integration_hub/services/litellm_service/test` | — |


## `ai/llm integration testing artifacts`

| Capability | Modules | Routes |
|---|---|---|
| **Stores JSON test output artifacts produced by the LiteLLM service test suite** | `src/reinvention_ai_integration_hub/services/litellm_service/test/output` | — |


## `ai/llm prompt engineering for an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **prompts** | `src/reinvention_ai_integration_hub/prompts` | — |


## `api gateway / journey orchestration microservice`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/SHARED-002/services/hub` | `GET /health`, `POST /journey` |


## `api gateway / policy-enforced connector governance`

| Capability | Modules | Routes |
|---|---|---|
| **gateway** | `spikes/HUB-006/gateway` | — |


## `api security / authentication gateway (auth mediation and threat validation for a connector hub)`

| Capability | Modules | Routes |
|---|---|---|
| **shim** | `spikes/HUB-006/shim` | — |


## `authorization / policy enforcement (dev environment configuration)`

| Capability | Modules | Routes |
|---|---|---|
| **opa** | `spikes/SHARED-002/configs/opa` | — |


## `backend application configuration / infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `spikes/HUB-001/backend/app/core` | — |


## `ci/cd automation and deployment orchestration for the integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **workflows** | `.github/workflows` | — |


## `compiler/schema validation spike (proof-of-concept research)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-003** | `spikes/HUB-003` | — |


## `compliance / audit logging for an integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **audit** | `spikes/HUB-006/audit` | — |


## `configuration management for a connector/integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `spikes/HUB-006/config` | — |


## `database migration seed data for multi-tenant ai agent platform (demo environment)`

| Capability | Modules | Routes |
|---|---|---|
| **demo01** | `migrations/seed_data/demo01` | — |


## `database migration tooling / devops`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `scripts` | — |


## `database migrations / environment seed data for a multi-tenant agent orchestration platform`

| Capability | Modules | Routes |
|---|---|---|
| **dev01** | `migrations/seed_data/dev01` | — |


## `database schema management / infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **migrations** | `migrations` | — |


## `database schema migrations and configuration seeding for a multi-tenant integration hub / agent registry platform`

| Capability | Modules | Routes |
|---|---|---|
| **versions** | `migrations/versions` | — |


## `demo/seed data for a multi-agent orchestration platform (tenant provisioning)`

| Capability | Modules | Routes |
|---|---|---|
| **demo02** | `migrations/seed_data/demo02` | — |


## `developer documentation / architectural reference for an integration hub platform`

| Capability | Modules | Routes |
|---|---|---|
| **docs** | `docs` | — |


## `developer tooling / contributor guidelines`

| Capability | Modules | Routes |
|---|---|---|
| **instructions** | `.github/instructions` | — |


## `developer tooling / local environment orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/SHARED-002/scripts` | — |


## `devops tenant provisioning / agent orchestration seed data`

| Capability | Modules | Routes |
|---|---|---|
| **devops11** | `migrations/seed_data/devops11` | — |


## `durable workflow orchestration for ai agent journey execution (multi-tenant, hitl-aware)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal** | `src/execution_service/executor/temporal` | — |


## `durable workflow orchestration for ai/agent journey execution (hub-003 spike)`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_executor** | `spikes/HUB-003/temporal_executor` | — |


## `durable workflow orchestration for journey planning and execution (temporal-backed execution service)`

| Capability | Modules | Routes |
|---|---|---|
| **core** | `src/execution_service/core` | — |


## `enterprise integration / workflow orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **hub** | `spikes/HUB-006/hub` | — |


## `enterprise integration hub / connector platform (salesforce, servicenow, zendesk integrations)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-006** | `spikes/HUB-006` | — |


## `enterprise saas integration / connector hub (crm, itsm, customer support) — likely for data governance or pii-handling proof-of-concept`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `spikes/HUB-006/connectors` | — |


## `enterprise transformation journey planning / ai assistant skill definitions for an integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **skills** | `skills` | — |


## `environment-specific database seed data for multi-agent/multi-tenant platform provisioning (uat01)`

| Capability | Modules | Routes |
|---|---|---|
| **uat01** | `migrations/seed_data/uat01` | — |


## `event publishing / observability testing`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `event-library/tests` | — |


## `event streaming / manifest event publishing (kafka-based messaging spike)`

| Capability | Modules | Routes |
|---|---|---|
| **producer** | `spikes/HUB-004/producer` | — |


## `event streaming / messaging infrastructure spike (kafka event backbone for journey and step manifest events)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-004** | `spikes/HUB-004` | — |


## `event streaming / observability integration testing for a manifest-driven journey orchestration system`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-004/tests` | — |


## `event-driven messaging / kafka consumer for a control tower manifest-event system`

| Capability | Modules | Routes |
|---|---|---|
| **consumer** | `spikes/HUB-004/consumer` | — |


## `event-driven messaging / kafka event publishing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **event_library** | `event-library/src/event_library` | — |


## `event-driven workflow/journey orchestration and observability`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-004/schemas` | — |


## `identity and access management (authentication/authorization) for an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **auth** | `src/reinvention_ai_integration_hub/auth` | — |


## `infrastructure/deployment configuration for workflow orchestration (temporal)`

| Capability | Modules | Routes |
|---|---|---|
| **helm** | `spikes/HUB-001/helm` | — |


## `journey orchestration / mcp tooling spike (hub-002)`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-server** | `spikes/HUB-002/mcp-server` | — |


## `journey orchestration / workflow execution api (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **rest-api** | `spikes/HUB-002/rest-api` | `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run` |


## `journey/workflow execution test fixtures for the hub-002 spike`

| Capability | Modules | Routes |
|---|---|---|
| **inputs** | `spikes/HUB-002/inputs` | — |


## `kafka/event-streaming infrastructure provisioning for a manifest-events pipeline (skyhigh hub spike)`

| Capability | Modules | Routes |
|---|---|---|
| **scripts** | `spikes/HUB-004/scripts` | — |


## `kubernetes deployment / infrastructure-as-code for the integration-hub service`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `k8s` | — |


## `llm (large language model) inference integration / ai service abstraction layer`

| Capability | Modules | Routes |
|---|---|---|
| **client** | `src/reinvention_ai_integration_hub/services/litellm_service/client` | — |


## `llm proxy / ai gateway infrastructure (multi-tenant litellm deployment with mcp configuration sync)`

| Capability | Modules | Routes |
|---|---|---|
| **litellm_service** | `src/reinvention_ai_integration_hub/services/litellm_service` | — |


## `llm proxy / ai model gateway infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **server** | `src/reinvention_ai_integration_hub/services/litellm_service/server` | — |


## `llm/ai model integration and inference routing`

| Capability | Modules | Routes |
|---|---|---|
| **connectors** | `src/reinvention_ai_integration_hub/services/litellm_service/connectors` | — |


## `local development infrastructure / devops orchestration for a microservices platform`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-002** | `spikes/SHARED-002` | — |


## `marketplace api integration / secrets management (developer tooling)`

| Capability | Modules | Routes |
|---|---|---|
| **Marketplace API** | `bruno-collection/Marketplace API` | — |


## `mcp (model context protocol) client tooling for journey/workflow orchestration, likely in the canvas api integration domain`

| Capability | Modules | Routes |
|---|---|---|
| **mcp-client** | `spikes/HUB-002/mcp-client` | — |


## `mcp (model context protocol) server spike / exploratory prototype`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-002** | `spikes/HUB-002` | — |


## `mcp server testing / journey workflow orchestration spike (hub-002)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-002/tests` | — |


## `multi-region / multi-tenant request routing infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **router** | `spikes/SHARED-001/router` | — |


## `multi-region data residency / geographic data sovereignty for multi-tenant systems`

| Capability | Modules | Routes |
|---|---|---|
| **SHARED-001** | `spikes/SHARED-001` | — |


## `multi-region data residency / tenant data access api`

| Capability | Modules | Routes |
|---|---|---|
| **api** | `spikes/SHARED-001/api` | `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access` |


## `multi-region tenant data residency and routing (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/SHARED-001/tests` | — |


## `multi-region tenant data storage / data residency`

| Capability | Modules | Routes |
|---|---|---|
| **regions** | `spikes/SHARED-001/regions` | — |


## `multi-tenant agent execution and configuration management`

| Capability | Modules | Routes |
|---|---|---|
| **repositories** | `src/execution_service/repositories` | — |


## `multi-tenant data residency / regional access control`

| Capability | Modules | Routes |
|---|---|---|
| **enforcement** | `spikes/SHARED-001/enforcement` | — |


## `multi-tenant database provisioning / infrastructure setup for an agent registry system`

| Capability | Modules | Routes |
|---|---|---|
| **db_configration** | `db_configration` | — |


## `multi-tenant infrastructure / tenant metadata and region routing`

| Capability | Modules | Routes |
|---|---|---|
| **metadata** | `spikes/SHARED-001/metadata` | — |


## `multi-tenant journey/workflow orchestration (test fixtures)`

| Capability | Modules | Routes |
|---|---|---|
| **configs** | `spikes/SHARED-002/configs` | — |


## `multi-tenant memory/storage service (likely part of a shared platform spike, shared-002)`

| Capability | Modules | Routes |
|---|---|---|
| **memory** | `spikes/SHARED-002/services/memory` | `GET /get/{tenant_id}`, `GET /health`, `POST /store` |


## `multi-tenant saas configuration management / tenant provisioning`

| Capability | Modules | Routes |
|---|---|---|
| **tenantconfig** | `src/reinvention_ai_integration_hub/tenantconfig` | — |


## `multi-tenant workflow orchestration infrastructure (temporal worker deployment)`

| Capability | Modules | Routes |
|---|---|---|
| **k8s** | `spikes/HUB-001/k8s` | — |


## `observability and request-tracing utilities for an ai integration hub`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/reinvention_ai_integration_hub/utils` | `GET /example` |


## `platform configuration for a multi-tenant ai/llm integration hub (tenants, agents, model routing, context retrieval)`

| Capability | Modules | Routes |
|---|---|---|
| **config** | `config` | — |


## `request validation / distributed tracing infrastructure for an execution service`

| Capability | Modules | Routes |
|---|---|---|
| **utils** | `src/execution_service/utils` | `GET /example` |


## `security and compliance testing for enterprise integration hub (saas connectors: salesforce, servicenow, zendesk)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-006/tests` | — |


## `service infrastructure / dependency management for a spike prototype`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/SHARED-002/services` | — |


## `shared infrastructure library for kafka-based event streaming`

| Capability | Modules | Routes |
|---|---|---|
| **event-library** | `event-library` | — |


## `spike/experimental build artifacts (human-in-the-loop workflow compilation)`

| Capability | Modules | Routes |
|---|---|---|
| **compiled_outputs** | `spikes/HUB-003/compiled_outputs` | — |


## `testing and qa harness for an ai integration hub (agent registry, chat/llm orchestration, itsm/servicenow integration, routing)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `tests` | `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`, `GET /v1/agents/type/hyperscalar`, `GET /v1/agents/{agent_id}`, `PATCH /v1/agents/{agent_id}`, `POST /v1/agents`, `POST /v1/agents/cache/invalidate`, `POST /v1/agents/{agent_id}/activate`, `POST /v1/agents/{agent_id}/deactivate`, `POST /v1/workflows/match` |


## `testing for a journey manifest compilation/validation system (workflow orchestration dsl)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-003/tests` | — |


## `uncategorised`

| Capability | Modules | Routes |
|---|---|---|
| **(no responsibility returned)** | `src/reinvention_ai_integration_hub/services` | — |
| **app** | `spikes/HUB-001/backend/app` | — |
| **subskills** | `skills/subskills` | — |


## `workflow / journey orchestration schema definitions`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-003/schemas` | — |


## `workflow execution context retrieval for ai-assisted workflow querying (ask mode)`

| Capability | Modules | Routes |
|---|---|---|
| **workflow_context_source** | `src/reinvention_ai_integration_hub/services/workflow_context_source` | — |


## `workflow execution service — api testing environment`

| Capability | Modules | Routes |
|---|---|---|
| **environments** | `bruno-collection/Execution Service/environments` | — |


## `workflow orchestration / distributed task execution infrastructure`

| Capability | Modules | Routes |
|---|---|---|
| **temporal_service** | `src/reinvention_ai_integration_hub/services/temporal_service` | — |


## `workflow orchestration / journey execution platform (temporal-based automation hub)`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `spikes/HUB-001/backend/app/services` | — |


## `workflow orchestration / temporal-based data processing platform (tenant-isolated hub)`

| Capability | Modules | Routes |
|---|---|---|
| **tests** | `spikes/HUB-001/tests` | — |


## `workflow orchestration / temporal-based journey execution backend`

| Capability | Modules | Routes |
|---|---|---|
| **backend** | `spikes/HUB-001/backend` | — |


## `workflow orchestration infrastructure spike (multi-tenant temporal deployment)`

| Capability | Modules | Routes |
|---|---|---|
| **HUB-001** | `spikes/HUB-001` | — |


## `workflow/journey execution and orchestration (api testing collection)`

| Capability | Modules | Routes |
|---|---|---|
| **Execution Service** | `bruno-collection/Execution Service` | — |


## `workflow/journey execution orchestration`

| Capability | Modules | Routes |
|---|---|---|
| **services** | `src/execution_service/services` | — |


## `workflow/journey execution orchestration api layer`

| Capability | Modules | Routes |
|---|---|---|
| **routers** | `src/execution_service/routers` | `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`, `GET /{journey_id}/stream`, `PATCH /{journey_id}`, `POST /{journey_id}/execute/stream`, `POST /{journey_id}/input`, `POST /{journey_id}/plan/approve`, `POST /{journey_id}/plan/attach`, `POST /{journey_id}/plan/complete`, `POST /{journey_id}/plan/indicative-context`, `POST /{journey_id}/plan/reject`, `POST /{journey_id}/plan/replan`, `POST /{journey_id}/plan/thinking-state`, `PUT /{journey_id}/steps/{step_id}/output` |


## `workflow/journey execution orchestration via temporal`

| Capability | Modules | Routes |
|---|---|---|
| **execution_service** | `src/execution_service` | — |


## `workflow/journey execution service api contracts`

| Capability | Modules | Routes |
|---|---|---|
| **models** | `src/execution_service/models` | — |


## `workflow/journey manifest compilation and validation (spike prototype)`

| Capability | Modules | Routes |
|---|---|---|
| **compiler** | `spikes/HUB-003/compiler` | — |


## `workflow/journey orchestration and execution planning`

| Capability | Modules | Routes |
|---|---|---|
| **schemas** | `spikes/HUB-001/backend/app/schemas` | — |


## `workflow/journey orchestration manifests (ci/cd pipeline configuration)`

| Capability | Modules | Routes |
|---|---|---|
| **manifests** | `spikes/HUB-003/manifests` | — |


## `workflow/journey orchestration test fixtures`

| Capability | Modules | Routes |
|---|---|---|
| **data** | `tests/data` | — |


## `workflow/plan templating for data processing pipelines`

| Capability | Modules | Routes |
|---|---|---|
| **templates** | `spikes/HUB-001/backend/app/templates` | — |

