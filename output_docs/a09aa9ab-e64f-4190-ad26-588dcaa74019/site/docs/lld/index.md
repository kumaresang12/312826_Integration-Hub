# code-analyser-repo-7wur7mhr — Low-Level Design

The system comprises **110 modules** distributed across a two-layer architecture in which only nine edges connect them—a topology that reveals runtime orchestration through Temporal workflows rather than compile-time static coupling. The `config` directory (fan-in 6) and `tests` (fan-in 3) form the only shared spine; beyond those, the bulk of the graph consists of isolated **leaf modules** that communicate via FastAPI boundaries or Temporal activities rather than direct Python imports. Two composition roots anchor the deployable system: `src/reinvention_ai_integration_hub` (chat completions, agent registry, evaluation) and `src/execution_service` (journey lifecycle, streaming execution, human-in-the-loop input), both of which depend on a Temporal-backed durable execution core (`src/execution_service/core`, `src/execution_service/executor/temporal`) and a LiteLLM proxy (`services/litellm_service` with its `client`, `connectors`, and `server` subpackages).

Alongside the operational platform sit **six spike modules** (`spikes/HUB-001` through `HUB-006`, plus `spikes/SHARED-001` and `SHARED-002`) that explore multi-tenancy patterns, MCP server integration, journey manifest compilation, Kafka event backbones, connector-gateway security, and multi-region data residency; these prototypes exhibit minimal fan-out (at most one outbound edge each to `config` or `tests`) and function as self-contained research artifacts. The near-absence of cyclic dependencies (zero SCCs beyond singletons) and the shallow layering reflect a deliberate trade-off: service-boundary decoupling at the cost of discoverability—navigating call chains requires tracing Temporal workflow definitions and FastAPI route handlers rather than following import paths.

For the higher-level view of how these modules group into logical components and how Temporal workflows, Kafka events, and MCP tools bind them at runtime, consult the **HLD Components** page.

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
| [.](modules/root.md) | Repository root for the Reinvention AI Integration Hub / Journey Builder API. It houses project-wide config… |
| [.github/instructions](modules/github__instructions.md) | Holds repository-level coding instructions for AI/automation agents working in this project. Specifically,… |
| [.github/workflows](modules/github__workflows.md) | Defines the GitHub Actions CI/CD entrypoint for the Integration Hub application. Triggers on pull requests… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | Provides a Bruno API testing collection for the Execution Service, defining HTTP request configurations to… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno API client environment configuration for the Execution Service in local development. Defines… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Provides a Bruno/Postman collection artifact for manually testing the Marketplace API, specifically a Graph… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | Provides a Bruno API collection ('Journey Builder API') that documents and exercises the HTTP endpoints of… |
| [config](modules/config.md) | Central repository of static JSON configuration files and sample data used across the platform, including L… |
| [db_configration](modules/db_configration.md) | Provides the database schema definition and setup tooling for the Integration Hub's PostgreSQL backend. Con… |
| [docs](modules/docs.md) | Houses project documentation assets describing the Integration Hub's architecture and workflows. Contents i… |
| [event-library](modules/event__library.md) | Packages and distributes `reinvention-ai-kafka`, a reusable Kafka producer library intended to be installed… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | Provides a self-contained event publishing library that emits CloudEvents-compatible messages to Kafka. It… |
| [event-library/tests](modules/event__library__tests.md) | Provides the unit test suite for the `event-library` module, verifying the behavior of `send_event` and `Ev… |
| [k8s](modules/k8s.md) | Provides the complete Kubernetes deployment manifests for the integration-hub application, composed via Kus… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project, including environment configuration… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Holds static seed data for the 'demo01' demonstration environment, specifically an `agents.json` file that… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Provides seed data for the demo02 demonstration environment, defining a set of orchestrator and specialized… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Contains static JSON seed data for the dev01 development environment, providing initial configurations for… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides seed data for initializing the devops11 environment's agent registry, defining an orchestrator age… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Provides seed data for the UAT01 tenant environment, defining the initial agent roster (orchestrator plus s… |
| [migrations/versions](modules/migrations__versions.md) | Contains the Alembic migration version scripts that define and evolve the Integration Hub database schema o… |
| [scripts](modules/scripts.md) | Provides standalone operational scripts for the project. Currently contains a single utility, `check_migrat… |
| [skills](modules/skills.md) | This module houses declarative Markdown skill specifications and prompt-style operating manuals for various… |
| [skills/subskills](modules/skills__subskills.md) | This module is the subskill catalog for Ask Mode's dynamic skill-composition system. It contains a large li… |
| [spikes/HUB-001](modules/spikes__hub__001.md) | Provides the HUB-001 spike environment for validating Temporal Cluster Deployment & Multi-Tenancy. It bundl… |
| [spikes/HUB-001/backend](modules/spikes__hub__001__backend.md) | Backend container and operational entrypoints for a Temporal-based journey execution system. Defines the Do… |
| [spikes/HUB-001/backend/app](modules/spikes__hub__001__backend__app.md) | Serves as the root Python package marker for the backend application in the HUB-001 spike, enabling the `ap… |
| [spikes/HUB-001/backend/app/core](modules/spikes__hub__001__backend__app__core.md) | Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class th… |
| [spikes/HUB-001/backend/app/schemas](modules/spikes__hub__001__backend__app__schemas.md) | Defines and centralizes Pydantic schema models used for data validation and serialization across the backen… |
| [spikes/HUB-001/backend/app/services](modules/spikes__hub__001__backend__app__services.md) | Provides the service layer for the HUB-001 backend spike, primarily implementing Temporal-based workflow or… |
| [spikes/HUB-001/backend/app/templates](modules/spikes__hub__001__backend__app__templates.md) | Provides predefined plan structure templates for generating standardized workflow definitions. Currently ex… |
| [spikes/HUB-001/helm](modules/spikes__hub__001__helm.md) | Provides Helm chart values (`temporal-values.yaml`) for deploying a Temporal server with Cassandra persiste… |
| [spikes/HUB-001/k8s](modules/spikes__hub__001__k8s.md) | Provides Kubernetes deployment manifests for the HUB-001 spike, defining per-tenant Temporal worker Deploym… |
| [spikes/HUB-001/tests](modules/spikes__hub__001__tests.md) | Integration test suite for the HUB-001 spike, validating Temporal workflow behavior across three concerns:… |
| [spikes/HUB-002](modules/spikes__hub__002.md) | Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server. I… |
| [spikes/HUB-002/inputs](modules/spikes__hub__002__inputs.md) | Provides static JSON fixture files representing example journey definitions used as inputs for the HUB-002… |
| [spikes/HUB-002/mcp-client](modules/spikes__hub__002__mcp__client.md) | Standalone spike module (HUB-002) providing an MCP (Model Context Protocol) client for executing and monito… |
| [spikes/HUB-002/mcp-server](modules/spikes__hub__002__mcp__server.md) | Standalone spike implementation of a Journey MCP (Model Context Protocol) server that exposes tools for com… |
| [spikes/HUB-002/rest-api](modules/spikes__hub__002__rest__api.md) | Provides a standalone REST API spike (HUB-002) for the Journey system, exposing FastAPI endpoints to compil… |
| [spikes/HUB-002/tests](modules/spikes__hub__002__tests.md) | Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Pro… |
| [spikes/HUB-003](modules/spikes__hub__003.md) | Contains the HUB-003 spike/POC that validates journey manifest schema design, compilation, and Temporal wor… |
| [spikes/HUB-003/compiled_outputs](modules/spikes__hub__003__compiled_outputs.md) | Holds compiled JSON output artifacts for the HUB-003 spike, including general compiled results (`compiled.j… |
| [spikes/HUB-003/compiler](modules/spikes__hub__003__compiler.md) | Implements a self-contained journey manifest compilation toolchain for the HUB-003 spike. Loads JSON journe… |
| [spikes/HUB-003/manifests](modules/spikes__hub__003__manifests.md) | Provides example JSON journey manifests for the HUB-003 spike, illustrating four canonical workflow topolog… |
| [spikes/HUB-003/schemas](modules/spikes__hub__003__schemas.md) | Provides JSON Schema definitions for validating journey configuration files in the HUB-003 spike. Contains… |
| [spikes/HUB-003/temporal_executor](modules/spikes__hub__003__temporal_executor.md) | This module implements a Temporal-based workflow executor for running compiled journey manifests as distrib… |
| [spikes/HUB-003/tests](modules/spikes__hub__003__tests.md) | Provides the test suite for the HUB-003 journey compiler spike, covering positive compilation of example ma… |
| [spikes/HUB-004](modules/spikes__hub__004.md) | Standalone spike (HUB-004) exploring Kafka event backbone integration for event-driven observability with T… |
| [spikes/HUB-004/consumer](modules/spikes__hub__004__consumer.md) | Provides a Kafka-based Control Tower consumer that subscribes to the `skyhigh.manifest.events.v1` topic, de… |
| [spikes/HUB-004/producer](modules/spikes__hub__004__producer.md) | Provides a Kafka producer package for emitting manifest journey and step events to a Kafka topic. It handle… |
| [spikes/HUB-004/schemas](modules/spikes__hub__004__schemas.md) | Provides Avro schema definitions for events emitted in the HUB-004 spike, defining the on-the-wire contract… |
| [spikes/HUB-004/scripts](modules/spikes__hub__004__scripts.md) | Provides operational shell scripts for bootstrapping the Kafka infrastructure used in the HUB-004 spike: `c… |
| [spikes/HUB-004/tests](modules/spikes__hub__004__tests.md) | Provides integration tests for the HUB-004 spike's Kafka messaging layer, validating end-to-end production… |
| [spikes/HUB-006](modules/spikes__hub__006.md) | Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector in… |
| [spikes/HUB-006/audit](modules/spikes__hub__006__audit.md) | Provides a centralized audit logging module for the Integration Hub system, capturing and reporting events… |
| [spikes/HUB-006/config](modules/spikes__hub__006__config.md) | Provides centralized configuration management for the HUB-006 spike, loading and validating JSON configurat… |
| [spikes/HUB-006/connectors](modules/spikes__hub__006__connectors.md) | Provides a unified package of mock external service connectors (Salesforce, ServiceNow, Zendesk) for the HU… |
| [spikes/HUB-006/gateway](modules/spikes__hub__006__gateway.md) | This isolated module provides a gateway orchestration layer for external service connector invocations. The… |
| [spikes/HUB-006/hub](modules/spikes__hub__006__hub.md) | Provides the `hub` package which centralizes workflow orchestration via the `IntegrationHub` class. It coor… |
| [spikes/HUB-006/policy](modules/spikes__hub__006__policy.md) | Provides an OPA-like (Open Policy Agent) policy engine for tenant-specific authorization of connector invoc… |
| [spikes/HUB-006/shim](modules/spikes__hub__006__shim.md) | Provides a security shim layer that mediates between external requests and backend connectors within the HU… |
| [spikes/HUB-006/tests](modules/spikes__hub__006__tests.md) | Provides the unittest-based test suite for the HUB-006 security/compliance spike, exercising token exchange… |
| [spikes/SHARED-001](modules/spikes__shared__001.md) | Serves as a self-contained spike project (SHARED-001) exploring multi-region data residency patterns for te… |
| [spikes/SHARED-001/api](modules/spikes__shared__001__api.md) | Exposes a FastAPI HTTP service that provides multi-region, tenant-scoped data access. It composes internal… |
| [spikes/SHARED-001/enforcement](modules/spikes__shared__001__enforcement.md) | Enforces data residency and cross-region access rules for tenants, providing validation logic to determine… |
| [spikes/SHARED-001/metadata](modules/spikes__shared__001__metadata.md) | Provides a global metadata store for tenant configuration data, mapping tenants to their regions and holdin… |
| [spikes/SHARED-001/regions](modules/spikes__shared__001__regions.md) | Provides region-specific mock data stores for multi-tenant data management across geographic regions (EU, U… |
| [spikes/SHARED-001/router](modules/spikes__shared__001__router.md) | Provides region-based request routing for a multi-tenant, geographically-distributed system. It maintains a… |
| [spikes/SHARED-001/tests](modules/spikes__shared__001__tests.md) | Contains the test suite for the SHARED-001 spike, validating multi-region tenant data handling across four… |
| [spikes/SHARED-002](modules/spikes__shared__002.md) | Provides the SHARED-002 spike that defines a local development environment via Docker Compose, orchestratin… |
| [spikes/SHARED-002/configs](modules/spikes__shared__002__configs.md) | Provides static configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` f… |
| [spikes/SHARED-002/configs/opa](modules/spikes__shared__002__configs__opa.md) | Provides an Open Policy Agent (OPA) policy configuration for local development environments. Contains a sin… |
| [spikes/SHARED-002/scripts](modules/spikes__shared__002__scripts.md) | Provides cross-platform developer convenience scripts for launching the SHARED-002 spike's local developmen… |
| [spikes/SHARED-002/services](modules/spikes__shared__002__services.md) | Declares the Python runtime dependencies for the SHARED-002 spike's services module, pinning versions for t… |
| [spikes/SHARED-002/services/hub](modules/spikes__shared__002__services__hub.md) | Defines the Hub microservice for a SHARED-002 spike: a small FastAPI application (`main.py`) exposing a POS… |
| [spikes/SHARED-002/services/memory](modules/spikes__shared__002__services__memory.md) | Provides a standalone FastAPI-based memory service, containerized via Docker and served through uvicorn on… |
| [src/execution_service](modules/src__execution_service.md) | Bootstraps and exposes the execution service as a FastAPI application. Initializes the shared Temporal SDK… |
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core Temporal-based orchestration layer for the Execution Service, hosting the `JourneyStoreWo… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | This module is the core Journey Executor for the execution service, responsible for taking agent-matched jo… |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | Implements the Temporal-based execution backend for the execution service, providing durable, distributed w… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines the Pydantic request and response schemas that constitute the wire-level API contract for the execu… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides data access for agent registry entries, exposing CRUD operations over agent configurations. Suppor… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | Defines the HTTP/SSE API surface of the Execution Service via FastAPI routers, exposing endpoints for the f… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides a service layer for journey lifecycle management, exposing operations to create, update, cancel, a… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides shared utility helpers for the `execution_service`, currently focused on validating HTTP tracing a… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | This module is the top-level FastAPI application package for the Reinvention AI Integration Hub. Its `app.p… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent matching capabilities for assigning AI agents to workflow steps within the reinvention AI in… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | This module implements Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provi… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides authentication and authorization infrastructure for the application, centered on Keycloak-based JW… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | This module is the core orchestration layer of the AI integration hub, responsible for coordinating agentic… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides tool-matching strategies for mapping workflow plan steps to concrete MCP (Model Context Protocol)… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides a collection of cross-cutting helper utilities for the AI integration hub, including: streaming LL… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) | Central Pydantic model layer for the reinvention AI integration hub, defining all domain data structures in… |
| [src/reinvention_ai_integration_hub/prompts](modules/src__reinvention_ai_integration_hub__prompts.md) | Centralizes prompt templates and prompt-generation utilities used across the AI integration hub. The subpac… |
| [src/reinvention_ai_integration_hub/repositories](modules/src__reinvention_ai_integration_hub__repositories.md) | Provides the data access layer for the integration hub, encapsulating persistence logic for agent registry… |
| [src/reinvention_ai_integration_hub/routers](modules/src__reinvention_ai_integration_hub__routers.md) | Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub application, exposing endpoin… |
| [src/reinvention_ai_integration_hub/services](modules/src__reinvention_ai_integration_hub__services.md) | (no responsibility returned) |
| [src/reinvention_ai_integration_hub/services/litellm_service](modules/src__reinvention_ai_integration_hub__services__litellm_service.md) | Deploys and configures a LiteLLM proxy server as a self-contained, isolated service within the integration… |
| [src/reinvention_ai_integration_hub/services/litellm_service/client](modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) | Provides a unified LiteLLM client facade that abstracts model inference operations behind a single interfac… |
| [src/reinvention_ai_integration_hub/services/litellm_service/connectors](modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) | Provides connector implementations for the LiteLLM service, offering two interchangeable strategies for int… |
| [src/reinvention_ai_integration_hub/services/litellm_service/server](modules/src__reinvention_ai_integration_hub__services__litellm_service__server.md) | Bootstraps and configures a LiteLLM proxy server that fronts a large catalog of third-party LLM providers (… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test](modules/src__reinvention_ai_integration_hub__services__litellm_service__test.md) | This module contains a suite of test harnesses and benchmarking utilities for the LiteLLM service, exercisi… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/data](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__data.md) | Provides static test fixture data (sample transcripts) used by the litellm_service test suite. Contains a Q… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/output](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__output.md) | Stores JSON test output artifacts produced by the litellm_service test suite. These files capture historica… |
| [src/reinvention_ai_integration_hub/services/temporal_service](modules/src__reinvention_ai_integration_hub__services__temporal_service.md) | Provides the core Temporal workflow infrastructure integration for the Integration Hub, wrapping the Tempor… |
| [src/reinvention_ai_integration_hub/services/workflow_context_source](modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) | Defines an abstraction layer for fetching workflow execution context data used in Workflow Ask Mode. It pro… |
| [src/reinvention_ai_integration_hub/tenantconfig](modules/src__reinvention_ai_integration_hub__tenantconfig.md) | Provides tenant configuration persistence and retrieval for the integration hub. Defines an abstract `Datab… |
| [src/reinvention_ai_integration_hub/utils](modules/src__reinvention_ai_integration_hub__utils.md) | Provides shared utility functions for the Integration Hub, primarily focused on observability and request h… |
| [tests](modules/tests.md) | Provides the automated test suite for the wider `reinvention_ai_integration_hub` project. Contains pytest-b… |
| [tests/data](modules/tests__data.md) | Holds static JSON fixtures used by the test suite to simulate various workflow and agent-matching scenarios… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
