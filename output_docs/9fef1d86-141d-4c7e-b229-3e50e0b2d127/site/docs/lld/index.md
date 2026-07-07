# code-analyser-repo-afbcz2pr — Low-Level Design

The system comprises 118 modules arranged in a two-layer, acyclic topology with only nine cross-module edges—an unusually flat structure that signals production code is primarily wired through in-package imports invisible to this module-level view. The sole genuine composition roots are `config` (fan-in 6) and `tests` (fan-in 3); `config` supplies static tenant and MCP-server JSON to the `SHARED-001` data residency spike, the `HUB-006` connector shim spike, and the LiteLLM test fixtures, while `tests` feeds three spike harnesses. The remaining 115 modules are leaf nodes—zero fan-in—including the entire production surface (`src/reinvention_ai_integration_hub`, `src/execution_service`, `tenantconfig`, `repositories`, `migrations`) and the spike constellation (`spikes/HUB-001..006`, `spikes/SHARED-001..002`).

This topology reveals that runtime orchestration flows vertically through Python package boundaries rather than horizontally across module directories; each spike is an isolated proof-of-concept (Temporal durability, MCP tooling, Kafka event backbones, multi-region residency) with no dependencies on its siblings. The lack of cycles and the degraded-count of zero confirm structural hygiene, but the near-total absence of fan-in to production modules means the LLD edge graph captures only configuration injection and test harness wiring—collaboration happens at finer granularity.

For the higher-level component view—how `src/reinvention_ai_integration_hub/core`, `src/execution_service/executor/temporal`, and `src/reinvention_ai_integration_hub/services/litellm_service` partition responsibilities—consult the **HLD Components** page, which abstracts away spike modules and focuses on the multi-tenant runtime topology.

## Modular structure at a glance

| Dimension | Value |
|---|---|
| Modules | 118 |
| Degraded summaries | 0 |
| Dependency edges | 9 |
| Acyclic | yes |
| Topological layers | 2 |
| Cycles | 0 |
| Per-module pages emitted | 118 |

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
| [.](modules/root.md) | Root of the reinvention-ai-integration-hub repository (aka Journey Builder / Integration Hub API). This mod… |
| [.github/instructions](modules/github__instructions.md) | Holds project-level coding instruction files (e.g., `coding.instructions.md`) that guide contributor and AI… |
| [.github/workflows](modules/github__workflows.md) | Defines GitHub Actions CI/CD workflow configuration for the Integration Hub application. The active workflo… |
| [backend/src/app/models](modules/backend__src__app__models.md) | Package initialization marker for the application's models directory. Currently contains only empty `__init… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | Provides a Bruno API client collection for manually testing and documenting the Execution Service's HTTP en… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno environment configuration for local development of the Execution Service, defining variables… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Provides a Postman collection for testing the Marketplace API, specifically a GraphQL query (`fetchSecretDe… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definition… |
| [config](modules/config.md) | Central repository of static JSON configuration and documentation for the Integration Hub. Holds sample see… |
| [db_configration](modules/db_configration.md) | Provides database bootstrap and schema definition for a multi-tenant agent orchestration system. Contains t… |
| [deploy](modules/deploy.md) | Provides the Kubernetes deployment configuration (`values.yaml`) for the integration-hub application, mappi… |
| [docs](modules/docs.md) | Houses project documentation and architectural references for the Integration Hub system, including a DrawI… |
| [event-library](modules/event__library.md) | Packages and documents the `reinvention-ai-kafka` library, which provides Kafka producer and consumer funct… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | Provides a Kafka-based event publishing library that emits CloudEvents-compliant, contextually enriched eve… |
| [event-library/tests](modules/event__library__tests.md) | Provides the unit test suite for the `event_library` module, exercising the `send_event` functionality end-… |
| [k8s](modules/k8s.md) | Provides the top-level Kustomize configuration for deploying the integration-hub application to Kubernetes.… |
| [k8s/base](modules/k8s__base.md) | Provides the base Kustomize manifest set for deploying the integration-hub application to Kubernetes. It bu… |
| [k8s/overlays/development](modules/k8s__overlays__development.md) | Provides the Kustomize overlay for the development environment of the integration-hub service, layering env… |
| [k8s/overlays/performance](modules/k8s__overlays__performance.md) | Provides a Kustomize overlay for performance/production-tier deployment of the `integration-hub` service, l… |
| [k8s/overlays/production](modules/k8s__overlays__production.md) | Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environme… |
| [k8s/overlays/sandbox](modules/k8s__overlays__sandbox.md) | Provides the Kustomize sandbox overlay for the integration-hub Kubernetes deployment, patching base resourc… |
| [k8s/overlays/test](modules/k8s__overlays__test.md) | Provides the Kustomize overlay for the test environment of the integration-hub service, layering environmen… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project, including the migration environment… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Provides static JSON seed data for the demo01 environment, defining initial agent specifications (orchestra… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Provides static JSON seed data for the demo02 environment, defining initial agent configurations (capabilit… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Holds JSON seed data for the dev01 development environment, providing initial configuration for agents (orc… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides static JSON seed data for initializing the `devops11` environment. Contains bootstrap definitions… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Provides environment-specific seed data (JSON fixtures) for the `uat01` deployment, defining initial agent… |
| [migrations/versions](modules/migrations__versions.md) | Contains the Alembic migration revision chain for the Integration Hub database. The baseline migration (`00… |
| [scripts](modules/scripts.md) | Provides standalone operational/maintenance scripts for the project. Currently contains a single utility, `… |
| [skills](modules/skills.md) | This module contains markdown-based skill specification and prompt documents that define the behavior, rule… |
| [skills/subskills](modules/skills__subskills.md) | Defines the catalog of domain-specific subskills that are dynamically composed on top of the base `ask_mode… |
| [spikes/HUB-001](modules/spikes__hub__001.md) | This module is an isolated spike/proof-of-concept (HUB-001) that validates Temporal workflow engine capabil… |
| [spikes/HUB-001/backend](modules/spikes__hub__001__backend.md) | Provides the backend runtime scaffolding for executing Temporal-based journey workflows integrated with Kaf… |
| [spikes/HUB-001/backend/app](modules/spikes__hub__001__backend__app.md) | Marks the backend `app` directory as a Python package for the HUB-001 spike. Currently an empty initializer… |
| [spikes/HUB-001/backend/app/core](modules/spikes__hub__001__backend__app__core.md) | Provides core application configuration for the backend service by exposing a `Settings` class that reads e… |
| [spikes/HUB-001/backend/app/schemas](modules/spikes__hub__001__backend__app__schemas.md) | Defines the Pydantic data models used across the application for validation and serialization. It provides… |
| [spikes/HUB-001/backend/app/services](modules/spikes__hub__001__backend__app__services.md) | Provides the service layer for the HUB-001 backend, primarily orchestrating Temporal-based workflow executi… |
| [spikes/HUB-001/backend/app/templates](modules/spikes__hub__001__backend__app__templates.md) | Provides pre-configured plan template factories that generate standard plan structures conforming to the ap… |
| [spikes/HUB-001/helm](modules/spikes__hub__001__helm.md) | Provides Helm chart values configuration for deploying a Temporal workflow engine instance backed by Cassan… |
| [spikes/HUB-001/k8s](modules/spikes__hub__001__k8s.md) | Provides Kubernetes Deployment manifests for the HUB-001 spike's Temporal worker fleet, defining per-tenant… |
| [spikes/HUB-001/tests](modules/spikes__hub__001__tests.md) | Provides integration/spike tests for the HUB-001 Temporal-based workflow system, validating end-to-end plan… |
| [spikes/HUB-002](modules/spikes__hub__002.md) | Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server, p… |
| [spikes/HUB-002/inputs](modules/spikes__hub__002__inputs.md) | Provides sample JSON fixture files used as test inputs for a journey/workflow processing spike (HUB-002). C… |
| [spikes/HUB-002/mcp-client](modules/spikes__hub__002__mcp__client.md) | Provides a standalone MCP (Model Context Protocol) client for loading, compiling, and executing journey man… |
| [spikes/HUB-002/mcp-server](modules/spikes__hub__002__mcp__server.md) | Implements a standalone MCP (Model Context Protocol) server that compiles, executes, and tracks journey scr… |
| [spikes/HUB-002/rest-api](modules/spikes__hub__002__rest__api.md) | Implements a standalone FastAPI-based REST API server for the HUB-002 spike, exposing endpoints to compile… |
| [spikes/HUB-002/tests](modules/spikes__hub__002__tests.md) | Provides an isolated integration test suite for the HUB-002 spike's FastMCP server, exercising journey work… |
| [spikes/HUB-003](modules/spikes__hub__003.md) | Contains the HUB-003 spike: a proof-of-concept implementation with a top-level test runner (`run_tests.py`)… |
| [spikes/HUB-003/compiled_outputs](modules/spikes__hub__003__compiled_outputs.md) | Stores compiled JSON output artifacts for the HUB-003 spike, including placeholder files for branching (`br… |
| [spikes/HUB-003/compiler](modules/spikes__hub__003__compiler.md) | This module implements a journey manifest compiler for the HUB-003 spike. It loads JSON journey manifest fi… |
| [spikes/HUB-003/manifests](modules/spikes__hub__003__manifests.md) | Provides example journey manifest configurations (JSON) demonstrating four workflow orchestration patterns:… |
| [spikes/HUB-003/schemas](modules/spikes__hub__003__schemas.md) | Provides JSON Schema definitions for journey manifests in the HUB-003 spike, establishing a base schema (`j… |
| [spikes/HUB-003/temporal_executor](modules/spikes__hub__003__temporal_executor.md) | Provides a Temporal-based execution engine for compiled journey manifests, converting them into runnable Te… |
| [spikes/HUB-003/tests](modules/spikes__hub__003__tests.md) | Provides the test suite for the HUB-003 spike's journey manifest compiler, validating both positive cases (… |
| [spikes/HUB-004](modules/spikes__hub__004.md) | Isolated spike (HUB-004) exploring integration of a Kafka event backbone for manifest-based event streaming… |
| [spikes/HUB-004/consumer](modules/spikes__hub__004__consumer.md) | Provides a standalone Kafka consumer for the Control Tower spike (HUB-004) that subscribes to manifest even… |
| [spikes/HUB-004/producer](modules/spikes__hub__004__producer.md) | Provides a Kafka producer component for emitting manifest events (journey and step events) to a Kafka topic… |
| [spikes/HUB-004/schemas](modules/spikes__hub__004__schemas.md) | Defines Avro schema contracts for event records used in the HUB-004 spike, including journey-level events (… |
| [spikes/HUB-004/scripts](modules/spikes__hub__004__scripts.md) | Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure: `create_topics.s… |
| [spikes/HUB-004/tests](modules/spikes__hub__004__tests.md) | Provides integration tests for the HUB-004 Kafka spike, verifying that the manifest event producer and Cont… |
| [spikes/HUB-006](modules/spikes__hub__006.md) | Provides a Docker-based deployment and testing harness for the HUB-006 Integration Hub spike. It packages t… |
| [spikes/HUB-006/audit](modules/spikes__hub__006__audit.md) | Provides a centralized audit logging service for the HUB-006 spike, capturing and categorizing events acros… |
| [spikes/HUB-006/config](modules/spikes__hub__006__config.md) | Provides centralized configuration management for connectors, loading and exposing connector configurations… |
| [spikes/HUB-006/connectors](modules/spikes__hub__006__connectors.md) | This module packages three mock enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk) for the HUB-00… |
| [spikes/HUB-006/gateway](modules/spikes__hub__006__gateway.md) | Provides a governed entry point for connector invocations, orchestrating the request lifecycle including re… |
| [spikes/HUB-006/hub](modules/spikes__hub__006__hub.md) | Provides the `IntegrationHub` orchestration layer that manages workflow runs, executes connector steps via… |
| [spikes/HUB-006/policy](modules/spikes__hub__006__policy.md) | Implements the policy evaluation subsystem for the HUB-006 spike, providing an OPA-style (Open Policy Agent… |
| [spikes/HUB-006/shim](modules/spikes__hub__006__shim.md) | Provides an authentication shim layer that sits between connectors and external services, mediating request… |
| [spikes/HUB-006/tests](modules/spikes__hub__006__tests.md) | Provides the unittest-based test suite for the HUB-006 spike, validating the security architecture across t… |
| [spikes/SHARED-001](modules/spikes__shared__001.md) | This module is a spike prototype (SHARED-001) investigating the Multi-Region Data Residency Pattern, explor… |
| [spikes/SHARED-001/api](modules/spikes__shared__001__api.md) | Exposes the FastAPI HTTP layer for a multi-region tenant data platform, wiring together region routing, reg… |
| [spikes/SHARED-001/enforcement](modules/spikes__shared__001__enforcement.md) | Provides region-based access control enforcement for a multi-tenant system, validating that tenants are onl… |
| [spikes/SHARED-001/metadata](modules/spikes__shared__001__metadata.md) | Provides a global metadata store package for managing tenant configurations across regions. It initializes… |
| [spikes/SHARED-001/regions](modules/spikes__shared__001__regions.md) | Provides region-specific mock data stores for a multi-tenant system, with per-region implementations for EU… |
| [spikes/SHARED-001/router](modules/spikes__shared__001__router.md) | Provides tenant-to-region routing logic for a multi-region tenant management system, mapping tenant IDs to… |
| [spikes/SHARED-001/tests](modules/spikes__shared__001__tests.md) | Provides the test suite for the SHARED-001 spike, validating region-based tenant routing, data residency en… |
| [spikes/SHARED-002](modules/spikes__shared__002.md) | Provides a self-contained local development environment spike (SHARED-002) that orchestrates the full appli… |
| [spikes/SHARED-002/configs](modules/spikes__shared__002__configs.md) | Holds sample JSON configuration files used as fixtures for the SHARED-002 spike, illustrating the expected… |
| [spikes/SHARED-002/configs/opa](modules/spikes__shared__002__configs__opa.md) | Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike environment. Contains a… |
| [spikes/SHARED-002/scripts](modules/spikes__shared__002__scripts.md) | Provides cross-platform convenience scripts (`run_local.ps1` for Windows PowerShell and `run_local.sh` for… |
| [spikes/SHARED-002/services](modules/spikes__shared__002__services.md) | Declares Python runtime dependencies for the SHARED-002 spike's services component, pinning minimum version… |
| [spikes/SHARED-002/services/hub](modules/spikes__shared__002__services__hub.md) | Provides a containerized FastAPI-based Hub service that acts as an orchestration layer, receiving journey r… |
| [spikes/SHARED-002/services/memory](modules/spikes__shared__002__services__memory.md) | Provides a standalone in-memory storage microservice built with FastAPI, exposing a REST endpoint that acce… |
| [src/execution_service](modules/src__execution_service.md) | Bootstraps and exposes the execution service as a runnable application module. It initializes the Temporal… |
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core Temporal-based infrastructure for the execution service, orchestrating durable journey st… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | Implements the core journey/plan execution engine for the execution service. It normalizes raw agent-matchi… |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | This module implements the Temporal-based execution backend for the execution service, orchestrating durabl… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines the Pydantic request and response schemas for the execution service's REST API, providing typed dat… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides data access repositories for the execution service, currently exposing `AgentRegistryRepository` w… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | Defines the FastAPI HTTP layer for the Execution Service, exposing routers for the full journey execution l… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides the service layer for journey lifecycle management within the execution service, exposing a facade… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides shared utility helpers for the execution service, currently focused on HTTP header validation. It… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | Serves as the top-level package for the Reinvention AI Integration Hub, providing the FastAPI application e… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent matching strategies that assign the most suitable AI agents to workflow steps. It defines sh… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | Implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem, providing three… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides authentication and authorization services for the integration hub, centered on Keycloak/OIDC integ… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | This module is the core execution engine of the Reinvention AI Integration Hub, orchestrating agentic AI wo… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides tool-matching logic that maps abstract workflow steps to concrete MCP tools during workflow execut… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides a collection of cross-cutting helper utilities for the AI integration hub, including Claude Agent… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) | This module defines the Pydantic data models and enumerations that form the shared schema layer for the AI… |
| [src/reinvention_ai_integration_hub/prompts](modules/src__reinvention_ai_integration_hub__prompts.md) | This module centralizes prompt templates and prompt-generation utilities for the Reinvention AI Integration… |
| [src/reinvention_ai_integration_hub/repositories](modules/src__reinvention_ai_integration_hub__repositories.md) | Provides the data-access layer for the integration hub, implementing the repository pattern over domain ent… |
| [src/reinvention_ai_integration_hub/routers](modules/src__reinvention_ai_integration_hub__routers.md) | Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub service, exposing endpoints f… |
| [src/reinvention_ai_integration_hub/services](modules/src__reinvention_ai_integration_hub__services.md) | (no responsibility returned) |
| [src/reinvention_ai_integration_hub/services/litellm_service](modules/src__reinvention_ai_integration_hub__services__litellm_service.md) | Packages and deploys a self-contained LiteLLM proxy server as a multi-tenant LLM gateway. Provides Docker-b… |
| [src/reinvention_ai_integration_hub/services/litellm_service/client](modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) | Provides a unified client facade for LiteLLM model inference within the integration hub, exposing a single… |
| [src/reinvention_ai_integration_hub/services/litellm_service/connectors](modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) | Provides connector implementations for the LiteLLM service, offering two integration modes: direct SDK-base… |
| [src/reinvention_ai_integration_hub/services/litellm_service/server](modules/src__reinvention_ai_integration_hub__services__litellm_service__server.md) | This module packages the runtime for a local LiteLLM proxy server used by the integration hub. It bundles a… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test](modules/src__reinvention_ai_integration_hub__services__litellm_service__test.md) | Provides a test/benchmark suite for the LiteLLM service, exercising the `LiteLLMClient` through both SDK an… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/data](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__data.md) | Provides static test fixture data (sample transcripts) for the litellm_service test suite. Contains a Q1 pl… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/output](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__output.md) | Stores JSON test output artifacts produced by the LiteLLM service test suite, capturing historical results… |
| [src/reinvention_ai_integration_hub/services/temporal_service](modules/src__reinvention_ai_integration_hub__services__temporal_service.md) | Provides the foundational Temporal workflow service infrastructure for the integration hub, wrapping the Te… |
| [src/reinvention_ai_integration_hub/services/workflow_context_source](modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) | Defines a pluggable abstraction for fetching workflow execution context used in Workflow Ask Mode. It expos… |
| [src/reinvention_ai_integration_hub/tenantconfig](modules/src__reinvention_ai_integration_hub__tenantconfig.md) | Provides tenant configuration persistence for the integration hub, defining an abstract `DatabaseAdapter` i… |
| [src/reinvention_ai_integration_hub/utils](modules/src__reinvention_ai_integration_hub__utils.md) | Provides shared utility functionality for the Integration Hub, primarily focused on two cross-cutting conce… |
| [tests](modules/tests.md) | (no responsibility returned) |
| [tests/data](modules/tests__data.md) | Holds static JSON test fixtures used by the test suite to simulate workflows, journeys, and API payloads ac… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
