# code-analyser-repo-ndngakzq — Low-Level Design

The system comprises 110 modules partitioned into two production service trees, six numbered research spikes, and shared infrastructure. The production trees—`src/reinvention_ai_integration_hub` (a FastAPI LLM proxy and agent-matching API) and `src/execution_service` (a Temporal workflow engine for durable journey execution)—communicate over HTTP and Temporal queues rather than direct imports, yielding an intentionally flat static dependency graph: only nine edges span 110 modules because inter-service coupling is choreographed through protocol dispatch, FastAPI dependency injection, and Temporal sandbox-compatible lazy imports. The recorded edges reveal that `config` has fan-in six, serving the four SHARED-001 multi-tenancy enforcement components (`api`, `enforcement`, `metadata`, `router`), the HUB-006 regional-residency shim, and the LiteLLM test harness, while `tests` has fan-in three, reused by spikes HUB-003, HUB-006, and SHARED-001 as their canonical validation fixture set.

The spike directories (HUB-001 through HUB-006, SHARED-001, SHARED-002) are isolated prototypes exploring Temporal multi-tenancy, MCP server registration, journey manifest compilation, Kafka event backbone, secure connector gateways, and regional data residency; their existence alongside the two production trees reflects the repository's dual role as a deliverable platform and an R&D workbench. All modules are acyclic—the zero-cycle count and two-layer structure confirm that no strongly connected components exist. For the higher-level component view that maps these 110 modules back to the six logical subsystems (Hub Core, Agent Infrastructure, Execution Service, Control Team, Connectors, Spikes), consult the HLD Components page.

## Modular structure at a glance

| Dimension | Value |
|---|---|
| Modules | 110 |
| Degraded summaries | 0 |
| Dependency edges | 9 |
| Acyclic | yes |
| Topological layers | 2 |
| Cycles | 0 |
| Per-module pages emitted | 110 |

## Top fan-in modules

_Modules with the most dependents — these are the natural stable APIs of the system. Editing them ripples furthest._

| Module | Fan-in |
|---|---|
| [`config`](modules/config.md) | 6 |
| [`tests`](modules/tests.md) | 3 |

## Composition roots

_Modules with the most outgoing dependencies — they orchestrate the most collaborators and are the natural place to start a code walk._

| Module | Fan-out |
|---|---|
| [`spikes/HUB-003`](modules/spikes__hub__003.md) | 1 |
| [`spikes/HUB-006`](modules/spikes__hub__006.md) | 1 |
| [`spikes/HUB-006/shim`](modules/spikes__hub__006__shim.md) | 1 |
| [`spikes/SHARED-001`](modules/spikes__shared__001.md) | 1 |
| [`spikes/SHARED-001/api`](modules/spikes__shared__001__api.md) | 1 |

## All modules

| Module | Responsibility |
|---|---|
| [.](modules/root.md) | This is the repository root of the Integration Hub / Journey Builder API project — a multi-tenant chat comp… |
| [.github/instructions](modules/github__instructions.md) | Houses contributor-facing coding instructions in Markdown form, specifying conventions such as avoiding cre… |
| [.github/workflows](modules/github__workflows.md) | Defines the GitHub Actions CI/CD workflow for the Integration Hub application. This module orchestrates the… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | Bruno API collection that documents and tests the Execution Service HTTP API for managing journey workflows… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno API client environment configuration for the Execution Service, defining the local developme… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Contains a Postman collection for the Marketplace API, defining a GraphQL query (`fetchSecretDetails`) that… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | Provides a Bruno API collection ('Journey Builder API') containing HTTP request definitions for manually te… |
| [config](modules/config.md) | Central static configuration directory holding JSON files that seed and parameterize the platform: LLM mode… |
| [db_configration](modules/db_configration.md) | Provisions and initializes the Integration Hub PostgreSQL database. Defines the schema for tenant configura… |
| [docs](modules/docs.md) | Houses architectural and process documentation for the Integration Hub system. Includes a draw.io diagram (… |
| [event-library](modules/event__library.md) | Packages a reusable Kafka event-producer library (`reinvention-ai-kafka`) with build metadata and consumer-… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | Provides a Kafka-based event publishing library that offers a high-level `send_event` convenience API for e… |
| [event-library/tests](modules/event__library__tests.md) | Provides the pytest test suite for the event-library, exercising `send_event` and related event-context hel… |
| [k8s](modules/k8s.md) | Provides the complete Kubernetes deployment manifests for the integration-hub service, including workload d… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project. Contains the migration environment… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Provides static seed data (JSON files) for the demo01 tenant environment, containing initial agent configur… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Provides seed data files for the demo02 demonstration environment used during database migrations. Contains… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Provides development-environment (dev01) seed data as static JSON fixtures for database migrations. Contain… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides static JSON seed data for the `devops11` environment/tenant, defining both the roster of DevOps ag… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Contains environment-specific seed data (JSON fixtures) for the `uat01` tenant, used during database migrat… |
| [migrations/versions](modules/migrations__versions.md) | Contains the ordered Alembic migration revisions that build and evolve the Integration Hub's database schem… |
| [scripts](modules/scripts.md) | Provides operational/maintenance scripts for the project, currently containing a standalone utility (`check… |
| [skills](modules/skills.md) | This module contains markdown-based skill specifications and prompt instructions that define the behavior,… |
| [skills/subskills](modules/skills__subskills.md) | This module is the subskill catalog for Ask Mode's dynamic skill composition system. It contains a large li… |
| [spikes/HUB-001](modules/spikes__hub__001.md) | This module is an isolated spike/experiment (HUB-001) that prototypes a multi-tenant Temporal workflow engi… |
| [spikes/HUB-001/backend](modules/spikes__hub__001__backend.md) | Provides the backend runtime environment for executing Temporal-based journey workflows. Packages a Python… |
| [spikes/HUB-001/backend/app](modules/spikes__hub__001__backend__app.md) | Marks the `app` directory as a Python package for the HUB-001 backend spike, enabling its submodules to be… |
| [spikes/HUB-001/backend/app/core](modules/spikes__hub__001__backend__app__core.md) | Provides the core configuration package for the backend application. It defines a `Settings` class that cen… |
| [spikes/HUB-001/backend/app/schemas](modules/spikes__hub__001__backend__app__schemas.md) | Defines and centralizes Pydantic data schemas for the backend application, providing typed models for two c… |
| [spikes/HUB-001/backend/app/services](modules/spikes__hub__001__backend__app__services.md) | Provides the service layer for the HUB-001 backend, centered on Temporal-based workflow orchestration. It d… |
| [spikes/HUB-001/backend/app/templates](modules/spikes__hub__001__backend__app__templates.md) | Provides pre-configured plan template factories that generate structured plan schemas (with steps, delays,… |
| [spikes/HUB-001/helm](modules/spikes__hub__001__helm.md) | Provides Helm chart values configuration for deploying a Temporal server with Cassandra as the persistence… |
| [spikes/HUB-001/k8s](modules/spikes__hub__001__k8s.md) | Provides Kubernetes deployment manifests for the HUB-001 spike, defining three per-tenant Temporal worker d… |
| [spikes/HUB-001/tests](modules/spikes__hub__001__tests.md) | Provides integration tests for the HUB-001 spike's Temporal-based orchestration hub, validating end-to-end… |
| [spikes/HUB-002](modules/spikes__hub__002.md) | Contains the HUB-002 spike: a Minimal Journey MCP (Model Context Protocol) Server proof-of-concept. Provide… |
| [spikes/HUB-002/inputs](modules/spikes__hub__002__inputs.md) | Provides example JSON journey manifest inputs for the HUB-002 spike, including a happy-path multi-step data… |
| [spikes/HUB-002/mcp-client](modules/spikes__hub__002__mcp__client.md) | Standalone spike (HUB-002) implementing an MCP (Model Context Protocol) client called `canvas` that orchest… |
| [spikes/HUB-002/mcp-server](modules/spikes__hub__002__mcp__server.md) | Standalone spike (HUB-002) implementing a Journey MCP server that lets AI assistants compile, execute, and… |
| [spikes/HUB-002/rest-api](modules/spikes__hub__002__rest__api.md) | Provides a standalone FastAPI REST API server used as a baseline for latency comparison against an MCP serv… |
| [spikes/HUB-002/tests](modules/spikes__hub__002__tests.md) | Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, validating… |
| [spikes/HUB-003](modules/spikes__hub__003.md) | Hosts the HUB-003 spike, a proof-of-concept for defining and compiling journey manifest schemas targeted at… |
| [spikes/HUB-003/compiled_outputs](modules/spikes__hub__003__compiled_outputs.md) | Holds compiled JSON output artifacts (branching, general compiled results, and HITL-related data) produced… |
| [spikes/HUB-003/compiler](modules/spikes__hub__003__compiler.md) | This module implements a journey manifest compiler as a standalone spike (HUB-003). It provides end-to-end… |
| [spikes/HUB-003/manifests](modules/spikes__hub__003__manifests.md) | Provides example JSON manifests demonstrating different journey workflow patterns for the HUB-003 spike: li… |
| [spikes/HUB-003/schemas](modules/spikes__hub__003__schemas.md) | Provides JSON Schema definitions for validating Journey data structures within the HUB-003 spike. Contains… |
| [spikes/HUB-003/temporal_executor](modules/spikes__hub__003__temporal_executor.md) | Provides a Temporal-based execution runtime for compiled journey manifests, spanning workflow orchestration… |
| [spikes/HUB-003/tests](modules/spikes__hub__003__tests.md) | Provides the test suite for the HUB-003 journey compiler spike, exercising both positive and negative flows… |
| [spikes/HUB-004](modules/spikes__hub__004.md) | Isolated spike (HUB-004) prototyping Kafka Event Backbone integration for manifest journey and step events.… |
| [spikes/HUB-004/consumer](modules/spikes__hub__004__consumer.md) | Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializ… |
| [spikes/HUB-004/producer](modules/spikes__hub__004__producer.md) | Provides a Kafka producer module for emitting manifest journey and step events to Kafka topics using Avro s… |
| [spikes/HUB-004/schemas](modules/spikes__hub__004__schemas.md) | Provides Avro schema definitions for event records used in the HUB-004 spike, including `JourneyEvent` for… |
| [spikes/HUB-004/scripts](modules/spikes__hub__004__scripts.md) | Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike. `c… |
| [spikes/HUB-004/tests](modules/spikes__hub__004__tests.md) | Provides an integration test suite (isolated from other modules per the graph) that validates the HUB-004 s… |
| [spikes/HUB-006](modules/spikes__hub__006.md) | This module is a spike/prototype (HUB-006) for an Integration Hub system that mediates requests between cli… |
| [spikes/HUB-006/audit](modules/spikes__hub__006__audit.md) | Provides an audit logging subsystem for capturing, storing, analyzing, and reporting security and complianc… |
| [spikes/HUB-006/config](modules/spikes__hub__006__config.md) | Provides centralized configuration management for API connectors within the HUB-006 spike, loading and pars… |
| [spikes/HUB-006/connectors](modules/spikes__hub__006__connectors.md) | Provides mock third-party service connectors for the HUB-006 spike, simulating integrations with Salesforce… |
| [spikes/HUB-006/gateway](modules/spikes__hub__006__gateway.md) | Provides a mediating gateway layer that intercepts all connector requests to enforce governance controls be… |
| [spikes/HUB-006/hub](modules/spikes__hub__006__hub.md) | Provides the central `hub` package that coordinates integration workflow execution. The `IntegrationHub` cl… |
| [spikes/HUB-006/policy](modules/spikes__hub__006__policy.md) | Provides policy enforcement for connector invocations via an Open Policy Agent (OPA) integration. Implement… |
| [spikes/HUB-006/shim](modules/spikes__hub__006__shim.md) | Provides an authentication and security shim layer that mediates credentials between upstream callers and d… |
| [spikes/HUB-006/tests](modules/spikes__hub__006__tests.md) | Provides the comprehensive test suite for the HUB-006 spike, validating end-to-end behavior of the Hub-Gate… |
| [spikes/SHARED-001](modules/spikes__shared__001.md) | Contains a self-contained spike (SHARED-001) demonstrating a Multi-Region Data Residency Pattern, ensuring… |
| [spikes/SHARED-001/api](modules/spikes__shared__001__api.md) | Provides the FastAPI-based HTTP entrypoint for the SHARED-001 spike on multi-region tenant data residency.… |
| [spikes/SHARED-001/enforcement](modules/spikes__shared__001__enforcement.md) | Enforces regional data access policies for tenants, ensuring that access requests respect the tenant's desi… |
| [spikes/SHARED-001/metadata](modules/spikes__shared__001__metadata.md) | Provides a centralized metadata layer for the SHARED-001 spike, exposing a `GlobalMetadataStore` that track… |
| [spikes/SHARED-001/regions](modules/spikes__shared__001__regions.md) | Provides mock region-specific data stores for a multi-tenant, multi-region system (EU, US, AP), each offeri… |
| [spikes/SHARED-001/router](modules/spikes__shared__001__router.md) | Provides tenant-to-region routing logic for a multi-region system. It maps tenants to their assigned geogra… |
| [spikes/SHARED-001/tests](modules/spikes__shared__001__tests.md) | Provides the test suite for the SHARED-001 spike, validating multi-region tenant infrastructure. Contains u… |
| [spikes/SHARED-002](modules/spikes__shared__002.md) | Provides a self-contained local development environment for the SHARED-002 spike, orchestrating a full stac… |
| [spikes/SHARED-002/configs](modules/spikes__shared__002__configs.md) | Provides sample JSON configuration fixtures for the SHARED-002 spike, containing example journey request pa… |
| [spikes/SHARED-002/configs/opa](modules/spikes__shared__002__configs__opa.md) | Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike. Contains a single Rego… |
| [spikes/SHARED-002/scripts](modules/spikes__shared__002__scripts.md) | Provides cross-platform developer convenience scripts (PowerShell for Windows, Bash for Unix-like systems)… |
| [spikes/SHARED-002/services](modules/spikes__shared__002__services.md) | Declares the Python runtime dependencies for the SHARED-002 spike's services component, pinning the web fra… |
| [spikes/SHARED-002/services/hub](modules/spikes__shared__002__services__hub.md) | Implements the Hub service for the SHARED-002 spike — a FastAPI-based API gateway that receives `JourneyReq… |
| [spikes/SHARED-002/services/memory](modules/spikes__shared__002__services__memory.md) | Provides a standalone in-memory storage microservice for tenant-scoped action/payload data, exposed via a F… |
| [src/execution_service](modules/src__execution_service.md) | Bootstraps and exposes the execution service as a FastAPI application module. It initializes the shared Tem… |
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core Temporal-backed infrastructure for the execution service, defining the durable `JourneySt… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | This module implements the Journey Executor subsystem responsible for orchestrating the execution of normal… |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | Implements the Temporal-based execution backend for journey/plan orchestration in the execution service. It… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines the Pydantic request and response data models (API schema/DTOs) for the execution service's HTTP AP… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides the data-access layer for the execution service, encapsulating persistence operations for agent re… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | Defines the FastAPI HTTP router layer for the execution service, exposing REST and SSE endpoints for the fu… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides the service layer for the execution service, encapsulating business logic for managing journey lif… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides shared utility helpers for the execution_service, currently focused on request-level validation. I… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | Serves as the top-level package for the AI Integration Hub, providing a FastAPI application (`app.py`) that… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent matching strategies that pair workflow steps with suitable agents from a registry. Defines s… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | Implements the Agent-to-Agent (A2A) protocol integration layer for the agent matching subsystem. It provide… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides authentication and authorization services for the reinvention_ai_integration_hub, centered on Keyc… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | Provides the core orchestration and execution layer for the Reinvention AI Integration Hub, encompassing ag… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides shared helper utilities for the reinvention_ai_integration_hub, including SSE stream response buil… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) | This module centralizes all Pydantic data models used across the Reinvention AI Integration Hub, defining t… |
| [src/reinvention_ai_integration_hub/prompts](modules/src__reinvention_ai_integration_hub__prompts.md) | Central repository for prompt templates used across the AI integration hub, organizing prompts by functiona… |
| [src/reinvention_ai_integration_hub/repositories](modules/src__reinvention_ai_integration_hub__repositories.md) | Provides the data access layer for the integration hub, encapsulating persistence operations for agent regi… |
| [src/reinvention_ai_integration_hub/routers](modules/src__reinvention_ai_integration_hub__routers.md) | Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing REST endpoints across several d… |
| [src/reinvention_ai_integration_hub/services](modules/src__reinvention_ai_integration_hub__services.md) | This module implements the service layer of the Reinvention AI Integration Hub, orchestrating business logi… |
| [src/reinvention_ai_integration_hub/services/litellm_service](modules/src__reinvention_ai_integration_hub__services__litellm_service.md) | Self-contained deployment module that packages and configures a LiteLLM proxy server for multi-tenant LLM r… |
| [src/reinvention_ai_integration_hub/services/litellm_service/client](modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) | Provides a unified client facade for LiteLLM model inference within the integration hub, abstracting the ch… |
| [src/reinvention_ai_integration_hub/services/litellm_service/connectors](modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) | Provides connector implementations for interfacing with LiteLLM in two modes: direct SDK-based access (`SDK… |
| [src/reinvention_ai_integration_hub/services/litellm_service/server](modules/src__reinvention_ai_integration_hub__services__litellm_service__server.md) | Provides the runtime configuration and launcher for a self-hosted LiteLLM proxy server that fronts multiple… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test](modules/src__reinvention_ai_integration_hub__services__litellm_service__test.md) | Provides a test/validation suite for the LiteLLM service, exercising client behavior across multiple scenar… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/data](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__data.md) | Holds static test fixture data (sample transcript text files) used by the litellm_service test suite. Conta… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/output](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__output.md) | This module serves as an output artifact directory for the LiteLLM service test suite, storing JSON files t… |
| [src/reinvention_ai_integration_hub/services/temporal_service](modules/src__reinvention_ai_integration_hub__services__temporal_service.md) | Provides shared Temporal workflow infrastructure for the Integration Hub monorepo, wrapping the Temporal SD… |
| [src/reinvention_ai_integration_hub/services/workflow_context_source](modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) | Defines an abstraction for retrieving workflow execution context data for journeys, along with a factory fo… |
| [src/reinvention_ai_integration_hub/tenantconfig](modules/src__reinvention_ai_integration_hub__tenantconfig.md) | Provides tenant configuration persistence abstraction for the integration hub, defining a `DatabaseAdapter`… |
| [src/reinvention_ai_integration_hub/utils](modules/src__reinvention_ai_integration_hub__utils.md) | Provides shared utility functionality for the Integration Hub, including a comprehensive Control Team event… |
| [tests](modules/tests.md) | Provides the pytest-based test suite for the reinvention_ai_integration_hub project, covering unit and inte… |
| [tests/data](modules/tests__data.md) | Holds static JSON test fixtures used by the test suite, including sample workflows (collect-to-cash, propos… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
