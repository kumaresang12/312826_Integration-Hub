# code-analyser-repo-o8tcn_xw — Low-Level Design

The reinvention-ai-integration-hub decomposes into **117 modules** arranged in a nearly flat dependency graph: only 9 edges connect the entire codebase, and 117 of 120 modules occupy layer 0, meaning almost every directory stands as an independent leaf with no internal import relationships. This extreme flatness reflects the architecture style—*modular monolith with isolated spike sandboxes*—where the production runtime (`src/reinvention_ai_integration_hub` and `src/execution_service`) coexists with a constellation of exploratory spikes (HUB-001 through HUB-006, SHARED-001/002) that share minimal code. The two composition roots, `start_server.py` and `start_execution_service.py`, wire the hub's agentic orchestration, LiteLLM model routing, and Keycloak/OPA authentication alongside the execution service's Temporal-backed journey workflows, but neither composition root appears in the module graph because they live at the package boundary rather than inside reusable directories.

Within the flat landscape, **`config`** emerges as the highest fan-in node (6 dependents), feeding static JSON configuration to the LiteLLM test harness, `spikes/HUB-006/shim`, and every SHARED-001 sub-package; **`tests`** follows with fan-in 3, supplying shared test utilities to HUB-003, HUB-006, and SHARED-001. The top fan-out holders—`spikes/HUB-003`, `spikes/HUB-006`, and `spikes/HUB-006/shim`—each export a single edge, underscoring the spike pattern where proof-of-concept code reaches into a narrow slice of shared infrastructure without entangling the broader system. Zero cyclic strongly-connected components and zero degraded modules confirm that the isolation boundaries remain intact.

For the higher-level view of components, responsibilities, and cross-cutting concerns that span multiple modules, consult the **HLD Components** page; it abstracts away the spike/sandbox distinction and groups the 117 directories into logical subsystems.

## Modular structure at a glance

| Dimension | Value |
|---|---|
| Modules | 117 |
| Degraded summaries | 0 |
| Dependency edges | 9 |
| Acyclic | yes |
| Topological layers | 2 |
| Cycles | 0 |
| Per-module pages emitted | 117 |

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
| [.](modules/root.md) | This is the repository root of the `reinvention-ai-integration-hub` project, an enterprise integration plat… |
| [.github/instructions](modules/github__instructions.md) | Holds project-level coding instruction files (e.g., `coding.instructions.md`) that guide contributor and AI… |
| [.github/workflows](modules/github__workflows.md) | Defines GitHub Actions CI/CD workflow configuration for the Integration Hub application. The active workflo… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | Provides a Bruno API client collection for manually testing and documenting the Execution Service's HTTP en… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno environment configuration for local development of the Execution Service, defining variables… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Provides a Postman collection for testing the Marketplace API, specifically a GraphQL query (`fetchSecretDe… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definition… |
| [config](modules/config.md) | Central repository of static JSON configuration and documentation used to bootstrap and tune the Integratio… |
| [db_configration](modules/db_configration.md) | Provides database bootstrap and schema definition for a multi-tenant agent orchestration system. Contains t… |
| [deploy](modules/deploy.md) | Provides deployment configuration for the integration-hub service by declaring environment variable mapping… |
| [docs](modules/docs.md) | Houses human-readable architectural and operational documentation for the Integration Hub system. It contai… |
| [event-library](modules/event__library.md) | Packages and documents the `reinvention-ai-kafka` library, a reusable Kafka producer utility intended for o… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | Provides a Kafka-based event publishing library that emits structured, CloudEvents-compliant events enriche… |
| [event-library/tests](modules/event__library__tests.md) | Provides the unit test suite for the `event_library` module, exercising the `send_event` functionality end-… |
| [k8s](modules/k8s.md) | Provides the top-level Kustomize configuration for deploying the integration-hub application to Kubernetes.… |
| [k8s/base](modules/k8s__base.md) | Provides the base Kustomize overlay of Kubernetes manifests for deploying the integration-hub API service.… |
| [k8s/overlays/performance](modules/k8s__overlays__performance.md) | Provides Kustomize overlay patches for the `integration-hub` Kubernetes deployment tuned for performance te… |
| [k8s/overlays/production](modules/k8s__overlays__production.md) | Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environme… |
| [k8s/overlays/sandbox](modules/k8s__overlays__sandbox.md) | Provides Kustomize overlay patches that customize the integration-hub Kubernetes manifests for the sandbox… |
| [k8s/overlays/test](modules/k8s__overlays__test.md) | Provides the Kustomize overlay for the test/development environment of the integration-hub service, composi… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project, including the migration environment… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Provides static seed data for the 'demo01' tenant, specifically declaring initial agent records ('Polymorph… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Provides seed data for the 'demo02' environment, containing JSON-defined configurations for a suite of spec… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Holds JSON seed data fixtures for the 'dev01' development environment, providing initial configuration reco… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides static seed data for the 'devops11' environment, defining a roster of AI agent configurations (orc… |
| [migrations/seed_data/sbeng30](modules/migrations__seed_data__sbeng30.md) | Provides seed data files for the sbeng30 migration environment, supplying initial database records for AI a… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Holds environment-specific seed data for the `uat01` deployment, providing a JSON fixture that defines a ca… |
| [migrations/versions](modules/migrations__versions.md) | Contains the Alembic migration revision scripts that define the database schema evolution for Integration H… |
| [scripts](modules/scripts.md) | Provides standalone operational/maintenance scripts for the project. Currently contains a single utility, `… |
| [skills](modules/skills.md) | Contains markdown-based skill/prompt specifications that configure the Integration Hub Journey Builder AI a… |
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
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core orchestration layer for the execution service, built on Temporal. It defines the durable… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | Implements the Journey Executor subsystem responsible for turning normalized plans into orchestrated, strea… |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | Implements the Temporal-backed execution backend for the execution service, providing durable workflow orch… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines the Pydantic request and response schemas for the execution service's REST API, providing typed dat… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides data access for agent registry entities, abstracting persistence behind a repository that can oper… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | Defines the FastAPI HTTP routing layer for the execution service, exposing endpoints for journey lifecycle… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides the service layer for journey lifecycle management within the execution service, exposing a facade… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides shared utility helpers for the execution service, primarily header validation for HTTP requests. I… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | Top-level package for the AI Integration Hub, exposing a FastAPI application (`app.py`) that wires together… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent matching capabilities that assign the most suitable AI agents to workflow steps. It defines… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | Implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem, providing three… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides the authentication and authorization layer for the integration hub, wrapping Keycloak-based JWT va… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | This module is the core orchestration layer of the Reinvention AI Integration Hub, responsible for coordina… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides tool-matching logic that maps abstract workflow steps to concrete MCP tools during workflow execut… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides a collection of cross-cutting helper utilities for the AI integration hub, including Claude Agent… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) | Defines the canonical Pydantic data models and enumerations for the AI integration hub, covering tenant con… |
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
| [tests](modules/tests.md) | Provides the test suite and test utilities for the reinvention_ai_integration_hub project, covering unit an… |
| [tests/data](modules/tests__data.md) | Holds static JSON test fixtures used by the test suite to simulate workflows, journeys, and API payloads ac… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
