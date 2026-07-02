# code-analyser-repo-5_vr8tho — Low-Level Design

The repository contains 110 modules organized into two layers: the production integration hub and execution service at the root, and a large parallel collection of exploratory spikes that prototype next-generation orchestration and policy enforcement patterns. The dependency graph is nearly flat—only `config` (fan-in 6) and `tests` (fan-in 3) act as recurring hubs, consumed respectively by SHARED-001 metadata/enforcement modules, HUB-006 shim layers, and the spike test suites. This deliberate decoupling reflects the architectural decision to package `src/reinvention_ai_integration_hub` and `src/execution_service` as independently deployable FastAPI surfaces, each with its own composition root, while spikes (HUB-001 through HUB-006, SHARED-001/002) remain self-contained experiments that share only configuration and test scaffolding.

Zero cyclic strongly connected components confirm that the system enforces strict acyclic dependencies, even across the 110-module boundary. One degraded module exists, signaling incomplete or placeholder code that warrants inspection during review. The production services compose atop `core`, `agent_matching`, `tenantconfig`, and `services/litellm_service`, with the execution service's `executor/temporal` layer implementing `JourneyExecutionWorkflow` and `PlanningWorkflow` orchestration. Spikes explore Temporal multi-region data residency, MCP connector gateways with OPA policy enforcement, Kafka event backbones via `event-library`, and journey compiler prototypes, none of which yet feed back into the production surface.

For the higher-level component view—grouping these modules into logical subsystems and tracing capability flows—consult the **HLD Components** page.

## Modular structure at a glance

| Dimension | Value |
|---|---|
| Modules | 110 |
| Degraded summaries | 1 |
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
| [.](modules/root.md) | Root project directory for the Reinvention AI Integration Hub / Journey Builder API. It holds top-level con… |
| [.github/instructions](modules/github__instructions.md) | Holds project-level coding instructions for contributors and AI assistants, specifying practices such as av… |
| [.github/workflows](modules/github__workflows.md) | Defines the GitHub Actions CI/CD workflow for the Integration Hub application by delegating to a reusable w… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | Provides a Bruno API collection for manually testing and documenting the Execution Service HTTP API. It gro… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno environment configuration for local development against the Execution Service API, supplying… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Provides a Postman/Bruno collection artifact for the Marketplace API, defining a GraphQL request (`fetchSec… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | This module is a Bruno API test collection for the Journey Builder service, providing pre-configured HTTP r… |
| [config](modules/config.md) | Holds static JSON and Markdown configuration assets that seed and parameterize the Integration Hub platform… |
| [db_configration](modules/db_configration.md) | Provides database initialization and schema definition for a multi-tenant agent system. Contains the SQL sc… |
| [docs](modules/docs.md) | Provides human-readable documentation and architectural diagrams for the Integration Hub system, covering o… |
| [event-library](modules/event__library.md) | Packages and distributes the `reinvention-ai-kafka` library — a reusable Kafka producer/event-handling util… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | Provides a self-contained Kafka event publishing library that offers a high-level API (`send_event`) for em… |
| [event-library/tests](modules/event__library__tests.md) | Provides the test suite for the `event_library` module, verifying `send_event` behavior, `EventContext` ini… |
| [k8s](modules/k8s.md) | Provides the Kubernetes deployment manifests for the `integration-hub` application, packaged as a Kustomize… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project, including the environment bootstrap… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Contains static seed data (JSON) for the `demo01` demo environment, used by database migrations to populate… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Provides static JSON seed data for the 'demo02' demonstration environment, containing agent configurations… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Provides static JSON seed data for initializing the dev01 development environment database. Contains agent… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides static JSON seed data for the `devops11` tenant environment, supplying initial agent definitions (… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Provides static JSON seed data for the UAT01 environment, defining agent configurations (an orchestrator pl… |
| [migrations/versions](modules/migrations__versions.md) | Contains the Alembic migration revision scripts that define and evolve the Integration Hub database schema.… |
| [scripts](modules/scripts.md) | Provides operational scripts for the project; currently contains a single utility `check_migration_state.py… |
| [skills](modules/skills.md) | This module is a collection of Markdown skill specification documents that define the behavioral prompts, p… |
| [skills/subskills](modules/skills__subskills.md) | Defines the catalog of dynamic subskills for Ask Mode — domain-specific skill specifications that can be co… |
| [spikes/HUB-001](modules/spikes__hub__001.md) | Standalone spike project (HUB-001) that prototypes a multi-tenant Temporal workflow orchestration environme… |
| [spikes/HUB-001/backend](modules/spikes__hub__001__backend.md) | Provides the backend runtime for a Temporal-based journey/workflow orchestration spike (HUB-001). Packages… |
| [spikes/HUB-001/backend/app](modules/spikes__hub__001__backend__app.md) | Marks the `app` directory as a Python package for the HUB-001 spike backend, enabling its submodules to be… |
| [spikes/HUB-001/backend/app/core](modules/spikes__hub__001__backend__app__core.md) | Provides the core configuration package for the backend application, centralizing environment-driven settin… |
| [spikes/HUB-001/backend/app/schemas](modules/spikes__hub__001__backend__app__schemas.md) | Defines and centralizes Pydantic data schemas for the backend, covering execution plan structures (steps, m… |
| [spikes/HUB-001/backend/app/services](modules/spikes__hub__001__backend__app__services.md) | Provides the service layer for the HUB-001 backend, implementing Temporal-based workflow orchestration for… |
| [spikes/HUB-001/backend/app/templates](modules/spikes__hub__001__backend__app__templates.md) | Provides predefined plan template generators that produce structured, sequential step definitions for commo… |
| [spikes/HUB-001/helm](modules/spikes__hub__001__helm.md) | Provides Helm chart configuration values for deploying a Temporal server instance to Kubernetes as part of… |
| [spikes/HUB-001/k8s](modules/spikes__hub__001__k8s.md) | Provides Kubernetes deployment manifests that run per-tenant Temporal worker pods (for `acme`, `contoso`, a… |
| [spikes/HUB-001/tests](modules/spikes__hub__001__tests.md) | Provides integration and resilience tests for the HUB-001 Temporal-based workflow spike. Exercises end-to-e… |
| [spikes/HUB-002](modules/spikes__hub__002.md) | Contains the HUB-002 spike: a self-contained proof-of-concept for a Minimal Journey MCP Server, packaging i… |
| [spikes/HUB-002/inputs](modules/spikes__hub__002__inputs.md) | Provides static JSON test fixtures for the HUB-002 spike, defining example journey configurations used as i… |
| [spikes/HUB-002/mcp-client](modules/spikes__hub__002__mcp__client.md) | Provides a standalone command-line MCP (Model Context Protocol) client that loads journey definitions from… |
| [spikes/HUB-002/mcp-server](modules/spikes__hub__002__mcp__server.md) | Standalone spike implementation of a Model Context Protocol (MCP) server that compiles, executes, and monit… |
| [spikes/HUB-002/rest-api](modules/spikes__hub__002__rest__api.md) | Implements a standalone FastAPI-based REST API server spike (HUB-002) for compiling, executing, and monitor… |
| [spikes/HUB-002/tests](modules/spikes__hub__002__tests.md) | Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Pro… |
| [spikes/HUB-003](modules/spikes__hub__003.md) | Contains the HUB-003 spike project — a proof-of-concept exploring compiler validation, compilation, and neg… |
| [spikes/HUB-003/compiled_outputs](modules/spikes__hub__003__compiled_outputs.md) | Holds compiled JSON output artifacts for the HUB-003 spike, including outputs for branching experiments (`b… |
| [spikes/HUB-003/compiler](modules/spikes__hub__003__compiler.md) | Provides a self-contained journey manifest compilation toolchain: it loads JSON manifests from disk, detect… |
| [spikes/HUB-003/manifests](modules/spikes__hub__003__manifests.md) | Provides example journey manifest JSON configurations for the HUB-003 spike, demonstrating four canonical w… |
| [spikes/HUB-003/schemas](modules/spikes__hub__003__schemas.md) | Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Establishes a base… |
| [spikes/HUB-003/temporal_executor](modules/spikes__hub__003__temporal_executor.md) | Provides a Temporal-based durable execution runtime for compiled journey manifests. It defines the `Journey… |
| [spikes/HUB-003/tests](modules/spikes__hub__003__tests.md) | Provides the test suite for the HUB-003 journey manifest compiler spike, covering positive validation of ex… |
| [spikes/HUB-004](modules/spikes__hub__004.md) | Standalone spike (HUB-004) that validates Kafka as the event backbone for the platform. It provides the loc… |
| [spikes/HUB-004/consumer](modules/spikes__hub__004__consumer.md) | Provides a Kafka consumer package for Control Tower that subscribes to manifest event topics, deserializes… |
| [spikes/HUB-004/producer](modules/spikes__hub__004__producer.md) | Provides a Kafka producer package for the HUB-004 spike, responsible for emitting manifest events (journey… |
| [spikes/HUB-004/schemas](modules/spikes__hub__004__schemas.md) | Defines Avro schema specifications for event records used within the HUB-004 spike, providing serialization… |
| [spikes/HUB-004/scripts](modules/spikes__hub__004__scripts.md) | Provides shell-based provisioning scripts for the HUB-004 spike's Kafka infrastructure, handling the creati… |
| [spikes/HUB-004/tests](modules/spikes__hub__004__tests.md) | Provides integration tests for the HUB-004 spike's Kafka event pipeline, validating end-to-end producer/con… |
| [spikes/HUB-006](modules/spikes__hub__006.md) | Contains the HUB-006 spike—an exploratory Integration Hub prototype packaged for container-based deployment… |
| [spikes/HUB-006/audit](modules/spikes__hub__006__audit.md) | Provides a centralized audit logging capability for the HUB-006 spike, capturing and persisting compliance-… |
| [spikes/HUB-006/config](modules/spikes__hub__006__config.md) | Provides centralized configuration management for the HUB-006 spike, loading and querying JSON configuratio… |
| [spikes/HUB-006/connectors](modules/spikes__hub__006__connectors.md) | Provides a unified package of mock external service connectors (Salesforce, ServiceNow, Zendesk) for a HUB-… |
| [spikes/HUB-006/gateway](modules/spikes__hub__006__gateway.md) | Provides a governance gateway layer that mediates connector invocations by orchestrating OPA policy checks,… |
| [spikes/HUB-006/hub](modules/spikes__hub__006__hub.md) | Provides the Integration Hub package, which orchestrates workflow execution by creating workflow runs, rout… |
| [spikes/HUB-006/policy](modules/spikes__hub__006__policy.md) | Provides an OPA (Open Policy Agent) style policy engine for the HUB-006 spike, enforcing deny-by-default ac… |
| [spikes/HUB-006/shim](modules/spikes__hub__006__shim.md) | Provides a security shim layer for the HUB-006 spike that sits between clients and backend connectors, medi… |
| [spikes/HUB-006/tests](modules/spikes__hub__006__tests.md) | Provides the unit test suite for the HUB-006 security spike, validating secure token exchange, OPA policy e… |
| [spikes/SHARED-001](modules/spikes__shared__001.md) | Top-level scaffolding for the SHARED-001 Multi-Region Data Residency Pattern spike. Provides project config… |
| [spikes/SHARED-001/api](modules/spikes__shared__001__api.md) | Exposes the HTTP surface for the Multi-Region Data Residency spike as a FastAPI application. Defines reques… |
| [spikes/SHARED-001/enforcement](modules/spikes__shared__001__enforcement.md) | Enforces data residency and cross-region access rules for tenants, validating that a tenant can only access… |
| [spikes/SHARED-001/metadata](modules/spikes__shared__001__metadata.md) | Provides a centralized metadata layer for a multi-tenant system, exposing tenant-to-region mappings and ten… |
| [spikes/SHARED-001/regions](modules/spikes__shared__001__regions.md) | Provides region-specific mock data stores for tenant data across multiple geographic regions (EU, US, Asia… |
| [spikes/SHARED-001/router](modules/spikes__shared__001__router.md) | Provides tenant-to-region routing logic for multi-region request dispatch, mapping tenant IDs to their desi… |
| [spikes/SHARED-001/tests](modules/spikes__shared__001__tests.md) | Contains the test suite for the SHARED-001 spike, validating multi-region tenant data isolation and routing… |
| [spikes/SHARED-002](modules/spikes__shared__002.md) | Provides the local development infrastructure for the SHARED-002 spike by declaring a Docker Compose-based… |
| [spikes/SHARED-002/configs](modules/spikes__shared__002__configs.md) | Holds sample JSON configuration data used to exercise a local development journey workflow. The lone file `… |
| [spikes/SHARED-002/configs/opa](modules/spikes__shared__002__configs__opa.md) | Provides an Open Policy Agent (OPA) configuration for local development, defining a permissive Rego policy… |
| [spikes/SHARED-002/scripts](modules/spikes__shared__002__scripts.md) | Provides cross-platform launcher scripts (PowerShell and Bash) that bootstrap the local development environ… |
| [spikes/SHARED-002/services](modules/spikes__shared__002__services.md) | Declares Python package dependencies for a FastAPI-based service prototype under the SHARED-002 spike. Pins… |
| [spikes/SHARED-002/services/hub](modules/spikes__shared__002__services__hub.md) | Provides the Hub FastAPI service that acts as an API gateway/orchestrator for journey requests, forwarding… |
| [spikes/SHARED-002/services/memory](modules/spikes__shared__002__services__memory.md) | Provides a standalone containerized memory microservice built with FastAPI that exposes an HTTP endpoint fo… |
| [src/execution_service](modules/src__execution_service.md) | Initializes and exposes the execution service as a FastAPI application, managing the lifecycle of Temporal… |
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core Temporal-based orchestration primitives for the execution service, including the `Journey… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | This module implements the Journey Executor subsystem responsible for taking agent-matched plans and execut… |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | Implements the Temporal-based durable execution backend for journey workflows in the execution service. It… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines the Pydantic data models (request and response schemas) used by the execution_service API layer for… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides the data access layer for the execution_service, encapsulating persistence operations for agent re… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | Defines the HTTP API surface for the Execution Service via FastAPI routers, exposing endpoints for journey… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides service-layer facades for the execution_service, primarily exposing `JourneyStoreService` which ma… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides utility helpers for the execution service, currently focused on validating HTTP headers used for d… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | Serves as the top-level FastAPI application package for the AI Integration Hub, wiring together HTTP router… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent-to-workflow-step matching strategies for orchestrating multi-agent workflows. It defines sha… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | This module implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It p… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides authentication and authorization infrastructure for the Reinvention AI Integration Hub, centered o… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | Provides the core orchestration and execution engine for the Reinvention AI Integration Hub, coordinating a… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides tool-matching logic that maps workflow steps to appropriate MCP (Model Context Protocol) tools. Ex… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides shared helper utilities for the reinvention_ai_integration_hub, centered on streaming response con… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) ⚠️ | This module defines the core Pydantic data models and enumerations for the Reinvention AI Integration Hub,… |
| [src/reinvention_ai_integration_hub/prompts](modules/src__reinvention_ai_integration_hub__prompts.md) | This module is intended to house prompt templates and prompt-related logic for the reinvention AI integrati… |
| [src/reinvention_ai_integration_hub/repositories](modules/src__reinvention_ai_integration_hub__repositories.md) | Provides the data access layer for the integration hub, encapsulating persistence of agent registrations, t… |
| [src/reinvention_ai_integration_hub/routers](modules/src__reinvention_ai_integration_hub__routers.md) | This module defines the FastAPI routing layer for the reinvention AI integration hub, exposing HTTP endpoin… |
| [src/reinvention_ai_integration_hub/services](modules/src__reinvention_ai_integration_hub__services.md) | (no responsibility returned) |
| [src/reinvention_ai_integration_hub/services/litellm_service](modules/src__reinvention_ai_integration_hub__services__litellm_service.md) | Packages and operates a self-contained LiteLLM proxy deployment for the integration hub, providing a Docker… |
| [src/reinvention_ai_integration_hub/services/litellm_service/client](modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) | Provides a unified client facade for LiteLLM model inference, abstracting over multiple connector backends… |
| [src/reinvention_ai_integration_hub/services/litellm_service/connectors](modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) | Provides connector implementations for interfacing with LiteLLM in two distinct modes: direct SDK-based inv… |
| [src/reinvention_ai_integration_hub/services/litellm_service/server](modules/src__reinvention_ai_integration_hub__services__litellm_service__server.md) | Bootstraps and configures a self-hosted LiteLLM proxy server that exposes a unified API surface over 50+ AI… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test](modules/src__reinvention_ai_integration_hub__services__litellm_service__test.md) | Provides an integration/performance test suite for the `litellm_service`, exercising the LiteLLM client via… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/data](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__data.md) | Provides static test fixture data (sample transcripts) used by the LiteLLM service's test suite. Contains r… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/output](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__output.md) | Stores JSON test output artifacts produced by the LiteLLM service test suite. These files serve as historic… |
| [src/reinvention_ai_integration_hub/services/temporal_service](modules/src__reinvention_ai_integration_hub__services__temporal_service.md) | Provides the foundational Temporal workflow orchestration infrastructure for the Integration Hub, including… |
| [src/reinvention_ai_integration_hub/services/workflow_context_source](modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) | Defines an abstraction layer for retrieving workflow execution context (for Workflow Ask Mode) via a plugga… |
| [src/reinvention_ai_integration_hub/tenantconfig](modules/src__reinvention_ai_integration_hub__tenantconfig.md) | Provides the tenant configuration persistence layer for the integration hub, defining an abstract `Database… |
| [src/reinvention_ai_integration_hub/utils](modules/src__reinvention_ai_integration_hub__utils.md) | Provides shared utility infrastructure for the Integration Hub, primarily focused on observability and requ… |
| [tests](modules/tests.md) | Provides the pytest-based test suite and testing utilities for the reinvention AI integration hub, covering… |
| [tests/data](modules/tests__data.md) | Provides static JSON test fixture data for the test suite, including mock workflow definitions (collect-to-… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
