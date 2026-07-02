# code-analyser-repo-gord7d8b — Low-Level Design

The Reinvention AI Integration Hub comprises **110 modules** arranged in a remarkably sparse, two-layer graph with only 9 static import edges. The system decomposes into two production services—`src/reinvention_ai_integration_hub` (the FastAPI composition root wiring routers, agent matching, LiteLLM gateway, and auth) and `src/execution_service` (a Temporal orchestrator housing `JourneyStoreWorkflow`, `JourneyExecutionWorkflow`, and `PlanningWorkflow`)—plus a constellation of 88 spike modules, infrastructure automation (Kubernetes, migrations, event-library), and shared test/configuration modules. The near-zero coupling (0.08 edges per module) reflects a deliberate choice: inter-service communication flows over HTTP and Temporal task queues rather than Python imports, and spike modules remain graph-isolated, exercising dynamic composition or independent deployment.

Only two modules show measurable fan-in: `config` (fan-in 6) supplies tenant/model/marketplace JSON to spikes and LiteLLM tests, while `tests` (fan-in 3) exports shared fixtures reused by HUB-003, HUB-006, and SHARED-001. The rest of the application and spike tree is composed at runtime or wired via external brokers (Temporal, Kafka), leaving the static dependency graph intentionally skeletal. This architecture tolerates a large R&D surface—spikes for multi-region residency, MCP servers, connector security shims, and journey compilers—without creating import cycles or fan-out hotspots.

For the higher-level conceptual map of journeys, agents, and workflow orchestration, consult the **HLD Components** page; the tables below catalog every module's directory, responsibility, and nearest neighbours in the import graph.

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
| [.](modules/root.md) | Root module of the Reinvention AI Integration Hub (Journey Builder API) — a Python/FastAPI application prov… |
| [.github/instructions](modules/github__instructions.md) | Provides AI assistant coding instructions for the repository, specifying behavioral guidelines such as avoi… |
| [.github/workflows](modules/github__workflows.md) | Defines the GitHub Actions CI/CD pipeline for the Integration Hub application, orchestrating Docker image b… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | This module is a Bruno API test/documentation collection for the Execution Service, providing HTTP request… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno API client environment configuration for local development of the Execution Service, definin… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Provides a Bruno/Postman collection definition for the Marketplace API, exposing a GraphQL `fetchSecretDeta… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definition… |
| [config](modules/config.md) | Provides static JSON configuration and sample data used across the Integration Hub, including tenant config… |
| [db_configration](modules/db_configration.md) | Provides the database initialization layer for the Integration Hub, defining the PostgreSQL schema (tenant… |
| [docs](modules/docs.md) | Houses human-readable and diagrammatic documentation for the Integration Hub system, covering overall archi… |
| [event-library](modules/event__library.md) | Packages a reusable Kafka producer library (`reinvention-ai-kafka`) intended to be consumed by other Reinve… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | Provides a self-contained event publishing library that abstracts Kafka producer interactions behind a Clou… |
| [event-library/tests](modules/event__library__tests.md) | Provides unit tests for the event-library's event publishing functionality, verifying `send_event` behavior… |
| [k8s](modules/k8s.md) | Provides the Kubernetes deployment manifests for the integration-hub application, assembled via Kustomize.… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project, including the environment configura… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Provides static seed data for bootstrapping the demo01 demonstration environment, specifically defining two… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Provides static seed data (JSON) for initializing agent records in the demo02 demo/test environment. Each e… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Provides development-environment seed data (JSON fixtures) for the `dev01` tenant, supplying initial databa… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides seed data for the devops11 environment, specifically a JSON fixture describing agent configuration… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Provides environment-specific seed data (JSON fixtures) for the UAT01 deployment, used by database migratio… |
| [migrations/versions](modules/migrations__versions.md) | Contains Alembic database migration scripts for the Integration Hub, defining the schema evolution and data… |
| [scripts](modules/scripts.md) | Provides operational/maintenance scripts for the project, currently a standalone utility that verifies whet… |
| [skills](modules/skills.md) | This module is a catalog of markdown-based system prompts and skill definitions that configure the behavior… |
| [skills/subskills](modules/skills__subskills.md) | Defines the catalog of domain-specific subskills that can be dynamically loaded and composed on top of a ba… |
| [spikes/HUB-001](modules/spikes__hub__001.md) | Isolated spike (HUB-001) that validates Temporal's viability as the durable workflow engine for the platfor… |
| [spikes/HUB-001/backend](modules/spikes__hub__001__backend.md) | Provides the backend deployment and operational tooling for a Temporal-based workflow execution system. Pac… |
| [spikes/HUB-001/backend/app](modules/spikes__hub__001__backend__app.md) | Marks the `app` directory as a Python package for the HUB-001 backend spike. Currently empty with no initia… |
| [spikes/HUB-001/backend/app/core](modules/spikes__hub__001__backend__app__core.md) | Provides core application configuration infrastructure for the HUB-001 backend spike, exposing a `Settings`… |
| [spikes/HUB-001/backend/app/schemas](modules/spikes__hub__001__backend__app__schemas.md) | Defines and centralizes Pydantic schema models for the backend application, providing validated data struct… |
| [spikes/HUB-001/backend/app/services](modules/spikes__hub__001__backend__app__services.md) | Provides the service layer for the HUB-001 backend spike, implementing Temporal-based workflow orchestratio… |
| [spikes/HUB-001/backend/app/templates](modules/spikes__hub__001__backend__app__templates.md) | Provides predefined plan template generators that produce standardized plan structures with sequential step… |
| [spikes/HUB-001/helm](modules/spikes__hub__001__helm.md) | Provides Helm chart configuration values for deploying a Temporal server with Cassandra persistence in a lo… |
| [spikes/HUB-001/k8s](modules/spikes__hub__001__k8s.md) | Provides Kubernetes deployment manifests for tenant-scoped Temporal worker services in the HUB-001 spike. D… |
| [spikes/HUB-001/tests](modules/spikes__hub__001__tests.md) | Provides integration tests for the HUB-001 spike, validating Temporal workflow behavior including end-to-en… |
| [spikes/HUB-002](modules/spikes__hub__002.md) | Contains the HUB-002 spike: a proof-of-concept 'Minimal Journey MCP Server' packaged for Docker-based orche… |
| [spikes/HUB-002/inputs](modules/spikes__hub__002__inputs.md) | Provides example journey configuration JSON files used as input fixtures for the HUB-002 spike. Contains a… |
| [spikes/HUB-002/mcp-client](modules/spikes__hub__002__mcp__client.md) | A standalone command-line MCP (Model Context Protocol) client spike that loads journey manifests from JSON… |
| [spikes/HUB-002/mcp-server](modules/spikes__hub__002__mcp__server.md) | Implements a standalone MCP (Model Context Protocol) server spike for journey compilation, execution, and s… |
| [spikes/HUB-002/rest-api](modules/spikes__hub__002__rest__api.md) | Implements a standalone spike REST API server (HUB-002) built with FastAPI for compiling and executing jour… |
| [spikes/HUB-002/tests](modules/spikes__hub__002__tests.md) | Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, exercising… |
| [spikes/HUB-003](modules/spikes__hub__003.md) | Spike/POC directory for HUB-003 that prototypes a Journey Manifest Schema & Compilation system, including J… |
| [spikes/HUB-003/compiled_outputs](modules/spikes__hub__003__compiled_outputs.md) | Stores compiled JSON output artifacts produced by the HUB-003 spike, including a branching flow definition… |
| [spikes/HUB-003/compiler](modules/spikes__hub__003__compiler.md) | This module implements a self-contained journey manifest compiler toolchain. It loads JSON journey manifest… |
| [spikes/HUB-003/manifests](modules/spikes__hub__003__manifests.md) | Provides example journey manifest JSON configurations for the HUB-003 spike, illustrating different workflo… |
| [spikes/HUB-003/schemas](modules/spikes__hub__003__schemas.md) | Provides JSON Schema definitions for validating journey manifest files across multiple journey topologies.… |
| [spikes/HUB-003/temporal_executor](modules/spikes__hub__003__temporal_executor.md) | This module implements a Temporal-based workflow executor that runs compiled journey manifests as durable w… |
| [spikes/HUB-003/tests](modules/spikes__hub__003__tests.md) | Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. It exercises posit… |
| [spikes/HUB-004](modules/spikes__hub__004.md) | Isolated spike (HUB-004) that validates Apache Kafka as the event backbone for the manifest event system. I… |
| [spikes/HUB-004/consumer](modules/spikes__hub__004__consumer.md) | Provides a Kafka-based Control Tower consumer for the HUB-004 spike that subscribes to manifest event topic… |
| [spikes/HUB-004/producer](modules/spikes__hub__004__producer.md) | Provides a Kafka producer for publishing manifest events (journey and step events) to a Kafka topic with Av… |
| [spikes/HUB-004/schemas](modules/spikes__hub__004__schemas.md) | Defines Avro schemas for event contracts used in a workflow/journey tracking system. Provides three record… |
| [spikes/HUB-004/scripts](modules/spikes__hub__004__scripts.md) | Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike: cr… |
| [spikes/HUB-004/tests](modules/spikes__hub__004__tests.md) | Provides integration tests for the HUB-004 spike's Kafka messaging layer, exercising the `kafka_producer` a… |
| [spikes/HUB-006](modules/spikes__hub__006.md) | Provides the top-level scaffolding and deployment configuration for the HUB-006 Integration Hub spike, incl… |
| [spikes/HUB-006/audit](modules/spikes__hub__006__audit.md) | Provides a centralized audit logging subsystem for the HUB-006 spike, responsible for capturing, storing, a… |
| [spikes/HUB-006/config](modules/spikes__hub__006__config.md) | Provides centralized configuration management for connector settings within the HUB-006 spike, loading conn… |
| [spikes/HUB-006/connectors](modules/spikes__hub__006__connectors.md) | Provides mock enterprise SaaS connector implementations (Salesforce, ServiceNow, Zendesk) for the HUB-006 s… |
| [spikes/HUB-006/gateway](modules/spikes__hub__006__gateway.md) | Implements the connector gateway package for the HUB-006 spike, exposing a `ConnectorGateway` that coordina… |
| [spikes/HUB-006/hub](modules/spikes__hub__006__hub.md) | This module provides the core integration hub orchestration layer, exposing the `IntegrationHub` class whic… |
| [spikes/HUB-006/policy](modules/spikes__hub__006__policy.md) | Provides an authorization policy engine module implementing deny-by-default access control via an OPA (Open… |
| [spikes/HUB-006/shim](modules/spikes__hub__006__shim.md) | Implements a security shim that sits between the hub and external connectors, mediating authentication, req… |
| [spikes/HUB-006/tests](modules/spikes__hub__006__tests.md) | Provides the integration and unit test suite for the HUB-006 security spike, validating end-to-end behavior… |
| [spikes/SHARED-001](modules/spikes__shared__001.md) | Contains a technical spike (SHARED-001) exploring multi-region data residency patterns to ensure tenant dat… |
| [spikes/SHARED-001/api](modules/spikes__shared__001__api.md) | Provides the HTTP entry point for the SHARED-001 spike: a FastAPI application exposing REST endpoints for m… |
| [spikes/SHARED-001/enforcement](modules/spikes__shared__001__enforcement.md) | Enforces regional data residency and access control policies for tenants, validating that tenant operations… |
| [spikes/SHARED-001/metadata](modules/spikes__shared__001__metadata.md) | Provides a global metadata store module for tenant configuration management across regions. It exposes cent… |
| [spikes/SHARED-001/regions](modules/spikes__shared__001__regions.md) | Provides regional data store implementations for tenant data, with separate mock stores for EU, US, and Asi… |
| [spikes/SHARED-001/router](modules/spikes__shared__001__router.md) | Provides region-based routing logic for multi-tenant requests, mapping tenant IDs to regional endpoints and… |
| [spikes/SHARED-001/tests](modules/spikes__shared__001__tests.md) | This module contains the test suite for the SHARED-001 spike, validating region-based tenant routing and da… |
| [spikes/SHARED-002](modules/spikes__shared__002.md) | Provides a self-contained local development environment spike (SHARED-002/SHARED-004) that stands up the fu… |
| [spikes/SHARED-002/configs](modules/spikes__shared__002__configs.md) | Holds sample configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file… |
| [spikes/SHARED-002/configs/opa](modules/spikes__shared__002__configs__opa.md) | Provides the Open Policy Agent (OPA) authorization policy configuration for a local development environment… |
| [spikes/SHARED-002/scripts](modules/spikes__shared__002__scripts.md) | Provides cross-platform convenience scripts (PowerShell and Bash variants) to launch the local development… |
| [spikes/SHARED-002/services](modules/spikes__shared__002__services.md) | Declares Python runtime dependencies for the FastAPI-based services in the SHARED-002 spike, pinning versio… |
| [spikes/SHARED-002/services/hub](modules/spikes__shared__002__services__hub.md) | Provides the `hub` microservice — a FastAPI application exposing a POST endpoint that receives `JourneyRequ… |
| [spikes/SHARED-002/services/memory](modules/spikes__shared__002__services__memory.md) | Provides a minimal containerized FastAPI microservice for storing tenant-scoped memory/action payloads in a… |
| [src/execution_service](modules/src__execution_service.md) | Bootstraps and exposes the execution service application, wiring together FastAPI routers (context, execute… |
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core Temporal integration layer for the execution service, defining the durable `JourneyStoreW… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | This module implements the Journey Executor, a sequential execution engine responsible for running agent-ma… |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | Implements the Temporal-backed execution backend for the execution service, providing durable, distributed… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines Pydantic request and response models for the execution service's REST API, providing the schema lay… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides a repository layer for agent registry persistence within the execution service, exposing CRUD oper… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | Defines the FastAPI HTTP/SSE API layer for the Execution Service, exposing REST endpoints for the full jour… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides the service layer for journey lifecycle management within the execution service, exposing operatio… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides shared utility helpers for the execution service, primarily HTTP header validation for tracing and… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | Serves as the top-level package and FastAPI application entry point for the Reinvention AI Integration Hub.… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent matching capabilities that assign the most suitable agents to workflow steps. Defines shared… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | This module implements the Agent-to-Agent (A2A) protocol infrastructure for discovering, matching, and dele… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides authentication and authorization infrastructure for the integration hub, centered on Keycloak-base… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | Implements the core agentic orchestration engine of the AI integration hub. Runs multi-turn LLM conversatio… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides tool-matching logic that maps multi-step LLM-generated workflow plans to concrete MCP (Model Conte… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides shared helper utilities for the reinvention AI integration hub, including SSE stream response form… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) | Central Pydantic data-model layer for the Reinvention AI Integration Hub, defining schemas for multi-tenant… |
| [src/reinvention_ai_integration_hub/prompts](modules/src__reinvention_ai_integration_hub__prompts.md) | This module is intended to be the central registry of prompt templates used by the Reinvention AI Integrati… |
| [src/reinvention_ai_integration_hub/repositories](modules/src__reinvention_ai_integration_hub__repositories.md) | Provides the data access layer for the integration hub, encapsulating persistence operations for agent regi… |
| [src/reinvention_ai_integration_hub/routers](modules/src__reinvention_ai_integration_hub__routers.md) | Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing endpoints for chat completions… |
| [src/reinvention_ai_integration_hub/services](modules/src__reinvention_ai_integration_hub__services.md) | This module is the service layer of the reinvention AI integration hub, orchestrating business logic for AI… |
| [src/reinvention_ai_integration_hub/services/litellm_service](modules/src__reinvention_ai_integration_hub__services__litellm_service.md) | Self-contained deployment module that packages and configures the LiteLLM proxy server as a multi-tenant LL… |
| [src/reinvention_ai_integration_hub/services/litellm_service/client](modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) | Provides the client-layer entry point for the LiteLLM service, exposing a unified `LiteLLMClient` that abst… |
| [src/reinvention_ai_integration_hub/services/litellm_service/connectors](modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) | Provides connector implementations for interacting with LiteLLM services through two distinct transport mec… |
| [src/reinvention_ai_integration_hub/services/litellm_service/server](modules/src__reinvention_ai_integration_hub__services__litellm_service__server.md) | Provides the LiteLLM proxy server bootstrap for the integration hub. It manages dependency installation, lo… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test](modules/src__reinvention_ai_integration_hub__services__litellm_service__test.md) | Provides a suite of manual/integration test scripts for the LiteLLM service, exercising its client against… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/data](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__data.md) | Holds static text fixtures (sample meeting and banking call transcripts) used as input data for tests of th… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/output](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__output.md) | Stores historical test output artifacts (JSON files) generated by the litellm_service test suite. These fil… |
| [src/reinvention_ai_integration_hub/services/temporal_service](modules/src__reinvention_ai_integration_hub__services__temporal_service.md) | Provides shared Temporal workflow infrastructure for the application, including a Docker Compose stack (Pos… |
| [src/reinvention_ai_integration_hub/services/workflow_context_source](modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) | Defines an abstraction for fetching workflow execution context (status, steps completed, total steps, etc.)… |
| [src/reinvention_ai_integration_hub/tenantconfig](modules/src__reinvention_ai_integration_hub__tenantconfig.md) | Provides the tenant configuration persistence layer for the integration hub, defining an abstract `Database… |
| [src/reinvention_ai_integration_hub/utils](modules/src__reinvention_ai_integration_hub__utils.md) | Provides cross-cutting utility helpers for the Integration Hub, primarily (1) a Kafka-backed control team e… |
| [tests](modules/tests.md) | Provides the automated test suite for the `reinvention_ai_integration_hub` project, covering unit and integ… |
| [tests/data](modules/tests__data.md) | Holds static JSON test fixtures used by the test suite to validate workflow, journey, and payload processin… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
