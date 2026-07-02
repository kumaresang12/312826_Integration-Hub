# code-analyser-repo-hqyadf9e — Low-Level Design

The system comprises **110 modules** organized into a two-layer, acyclic static dependency graph with only nine import edges, placing runtime orchestration and plugin discovery—not compile-time coupling—at the center of its architecture. The composition roots are `start_server.py` (launching `reinvention_ai_integration_hub.app`) and `start_execution_service.py` (launching `execution_service.app`), which stand side by side as peer services rather than layered tiers; beyond them, the graph is almost entirely flat, with isolated pillars for the integration hub's core agentic logic (`src/reinvention_ai_integration_hub/core`), the execution service's Temporal workflows and executors (`src/execution_service/*`), the Kafka-backed `event-library`, and a sprawling `spikes/*` tree of self-contained prototypes. The only cross-module fan-in of note is **`config`** (in-degree 6), pulled by the SHARED-001 multi-region spike's four sub-modules, the HUB-006 auth `shim`, and the LiteLLM test suite, and **`tests`** (in-degree 3), reused as a fixture library by three spike packages; this minimal coupling confirms that feature packages communicate at runtime via HTTP, Temporal workflows, or Kafka topics rather than through direct imports.

Two modules carry **degraded** summaries, signaling either incomplete documentation or evolving scope; reviewers should verify that responsibilities remain bounded. The static graph's extreme flatness and lack of cycles simplify incremental builds but push the burden of understanding execution flows onto runtime tracing and workflow definitions. For a higher-level view of how these modules group into logical components and the request paths that tie them together, see the **HLD Components** page.

## Modular structure at a glance

| Dimension | Value |
|---|---|
| Modules | 110 |
| Degraded summaries | 2 |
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
| [.](modules/root.md) | Repository root for the Reinvention AI Integration Hub / Journey Builder API — a multi-tenant FastAPI backe… |
| [.github/instructions](modules/github__instructions.md) | Holds GitHub Copilot instruction files that configure AI coding assistant behavior for the repository, spec… |
| [.github/workflows](modules/github__workflows.md) | Defines the GitHub Actions CI/CD pipeline for the Integration Hub project. This workflow builds a Docker im… |
| [bruno-collection/Execution Service](modules/bruno__collection__execution__service.md) | Provides a Bruno API test collection documenting and exercising the Execution Service's HTTP endpoints. Cov… |
| [bruno-collection/Execution Service/environments](modules/bruno__collection__execution__service__environments.md) | Provides Bruno environment configuration for local development of the Execution Service API collection, def… |
| [bruno-collection/Marketplace API](modules/bruno__collection__marketplace__api.md) | Provides a Postman collection artifact for testing and documenting the Marketplace API, specifically contai… |
| [bruno-collection/jounery builder service](modules/bruno__collection__jounery__builder__service.md) | Provides a Bruno API test collection for the Journey Builder service, defining HTTP request specifications… |
| [config](modules/config.md) | Central repository for static JSON configuration and documentation used across the Integration Hub. Provide… |
| [db_configration](modules/db_configration.md) | Provides database provisioning and schema definition for the Integration Hub's PostgreSQL backend. Defines… |
| [docs](modules/docs.md) | Provides human-readable documentation and architectural diagrams for the Integration Hub system. Contains d… |
| [event-library](modules/event__library.md) | Packages and documents the `reinvention-ai-kafka` library, a reusable Kafka producer used by Reinvention AI… |
| [event-library/src/event_library](modules/event__library__src__event_library.md) | This module provides a self-contained Kafka event publishing library that emits structured, CloudEvents-com… |
| [event-library/tests](modules/event__library__tests.md) | Provides the unit test suite for the `event-library` package, validating event publishing behavior via `sen… |
| [k8s](modules/k8s.md) | Provides the Kubernetes deployment manifests for the integration-hub application, packaging all cluster res… |
| [migrations](modules/migrations.md) | Provides the Alembic database migration infrastructure for the project. Contains the environment configurat… |
| [migrations/seed_data/demo01](modules/migrations__seed_data__demo01.md) | Provides static JSON seed data for the demo01 environment, defining initial agent definitions (`orchestrato… |
| [migrations/seed_data/demo02](modules/migrations__seed_data__demo02.md) | Contains static JSON seed data for the demo02 environment, providing initial database fixtures for agent re… |
| [migrations/seed_data/dev01](modules/migrations__seed_data__dev01.md) | Provides JSON seed data for initializing the dev01 environment database, containing predefined agent config… |
| [migrations/seed_data/devops11](modules/migrations__seed_data__devops11.md) | Provides JSON seed data files for initializing the devops11 environment database, including agent configura… |
| [migrations/seed_data/uat01](modules/migrations__seed_data__uat01.md) | Provides static JSON seed data for bootstrapping the `uat01` (user acceptance testing) environment. Contain… |
| [migrations/versions](modules/migrations__versions.md) | Contains the ordered set of Alembic migration revisions for the Integration Hub database. The baseline migr… |
| [scripts](modules/scripts.md) | Provides operational scripts for the project; currently contains a standalone CLI utility (`check_migration… |
| [skills](modules/skills.md) | This module is a collection of Markdown-based prompt/configuration documents that define the system prompts… |
| [skills/subskills](modules/skills__subskills.md) ⚠️ | Defines the catalog of dynamically-loadable subskills for Ask Mode, providing specialized capability extens… |
| [spikes/HUB-001](modules/spikes__hub__001.md) | Provides the local deployment and verification harness for spike HUB-001 (Temporal Cluster Deployment & Mul… |
| [spikes/HUB-001/backend](modules/spikes__hub__001__backend.md) | Provides the containerized Temporal worker backend infrastructure and command-line utilities for the HUB-00… |
| [spikes/HUB-001/backend/app](modules/spikes__hub__001__backend__app.md) | Marks the `app` directory as a Python package for the HUB-001 spike backend, enabling imports from `app.*`… |
| [spikes/HUB-001/backend/app/core](modules/spikes__hub__001__backend__app__core.md) | Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class th… |
| [spikes/HUB-001/backend/app/schemas](modules/spikes__hub__001__backend__app__schemas.md) | Defines Pydantic data models used across the backend for structured messaging and API contracts. Contains t… |
| [spikes/HUB-001/backend/app/services](modules/spikes__hub__001__backend__app__services.md) | This module provides the service layer for a Temporal-based workflow orchestration system, encompassing two… |
| [spikes/HUB-001/backend/app/templates](modules/spikes__hub__001__backend__app__templates.md) | Provides pre-configured plan template factories that produce standardized, schema-conforming plan structure… |
| [spikes/HUB-001/helm](modules/spikes__hub__001__helm.md) | Provides Helm chart configuration values for deploying the Temporal workflow engine as part of the HUB-001… |
| [spikes/HUB-001/k8s](modules/spikes__hub__001__k8s.md) | Provides Kubernetes deployment manifests for running Temporal workers in a multi-tenant configuration. Defi… |
| [spikes/HUB-001/tests](modules/spikes__hub__001__tests.md) | Provides integration tests for the HUB-001 spike, validating Temporal workflow-based plan execution, worker… |
| [spikes/HUB-002](modules/spikes__hub__002.md) | Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server. P… |
| [spikes/HUB-002/inputs](modules/spikes__hub__002__inputs.md) | Provides static JSON fixture inputs for the HUB-002 spike, supplying example journey configurations used to… |
| [spikes/HUB-002/mcp-client](modules/spikes__hub__002__mcp__client.md) | Provides a standalone command-line MCP (Model Context Protocol) client for the HUB-002 spike that loads jou… |
| [spikes/HUB-002/mcp-server](modules/spikes__hub__002__mcp__server.md) | Implements a standalone MCP (Model Context Protocol) server spike (HUB-002) that exposes a 'journey' lifecy… |
| [spikes/HUB-002/rest-api](modules/spikes__hub__002__rest__api.md) | Standalone spike implementing a FastAPI-based REST API for journey compilation, execution, and status monit… |
| [spikes/HUB-002/tests](modules/spikes__hub__002__tests.md) | Integration and performance test suite for the HUB-002 spike's FastMCP journey server. Exercises the full j… |
| [spikes/HUB-003](modules/spikes__hub__003.md) | Contains the HUB-003 spike, a proof-of-concept validating the Journey Manifest Schema and a minimal compile… |
| [spikes/HUB-003/compiled_outputs](modules/spikes__hub__003__compiled_outputs.md) | Stores compiled JSON output artifacts produced by the HUB-003 spike, including placeholders for general com… |
| [spikes/HUB-003/compiler](modules/spikes__hub__003__compiler.md) | Provides a journey manifest compiler toolchain that loads, validates, and compiles journey workflow definit… |
| [spikes/HUB-003/manifests](modules/spikes__hub__003__manifests.md) | Provides example journey manifest configurations in JSON format for the HUB-003 spike, demonstrating four d… |
| [spikes/HUB-003/schemas](modules/spikes__hub__003__schemas.md) | Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Contains a base sch… |
| [spikes/HUB-003/temporal_executor](modules/spikes__hub__003__temporal_executor.md) | Provides a Temporal-based execution runtime for compiled journey manifests, orchestrating multi-step workfl… |
| [spikes/HUB-003/tests](modules/spikes__hub__003__tests.md) | Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. Contains positive… |
| [spikes/HUB-004](modules/spikes__hub__004.md) | Isolated spike (HUB-004) prototyping Kafka Event Backbone Integration for event-driven communication betwee… |
| [spikes/HUB-004/consumer](modules/spikes__hub__004__consumer.md) | Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializ… |
| [spikes/HUB-004/producer](modules/spikes__hub__004__producer.md) | Provides a Kafka producer component (for the HUB-004 spike) that serializes manifest journey/step events us… |
| [spikes/HUB-004/schemas](modules/spikes__hub__004__schemas.md) | Defines Avro schemas for event records used in the HUB-004 spike, covering journey-level (`JourneyEvent`),… |
| [spikes/HUB-004/scripts](modules/spikes__hub__004__scripts.md) | Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure, handling one-tim… |
| [spikes/HUB-004/tests](modules/spikes__hub__004__tests.md) | Provides integration tests for the HUB-004 Kafka messaging spike, validating end-to-end production and cons… |
| [spikes/HUB-006](modules/spikes__hub__006.md) | This module (spike HUB-006) is an experimental Integration Hub prototype that provides containerized infras… |
| [spikes/HUB-006/audit](modules/spikes__hub__006__audit.md) | Provides centralized audit logging capability for the HUB-006 spike, capturing compliance events at system… |
| [spikes/HUB-006/config](modules/spikes__hub__006__config.md) | Provides centralized configuration management for the HUB-006 spike, loading and parsing JSON configuration… |
| [spikes/HUB-006/connectors](modules/spikes__hub__006__connectors.md) | Provides mock service connectors for external SaaS/enterprise systems (Salesforce CRM, ServiceNow ITSM, and… |
| [spikes/HUB-006/gateway](modules/spikes__hub__006__gateway.md) | Provides a governance layer between the hub and external connectors, enforcing security policies (via OPA),… |
| [spikes/HUB-006/hub](modules/spikes__hub__006__hub.md) | Implements the integration hub package, which orchestrates workflow execution by managing workflow runs, di… |
| [spikes/HUB-006/policy](modules/spikes__hub__006__policy.md) | Provides an OPA (Open Policy Agent)-style policy engine for enforcing deny-by-default access control on ten… |
| [spikes/HUB-006/shim](modules/spikes__hub__006__shim.md) | Implements a security shim layer that sits between clients and connectors, providing configuration-driven a… |
| [spikes/HUB-006/tests](modules/spikes__hub__006__tests.md) | Provides the integration and unit test suite for the HUB-006 security spike, exercising the end-to-end flow… |
| [spikes/SHARED-001](modules/spikes__shared__001.md) | Top-level scaffolding for the SHARED-001 spike exploring multi-region data residency patterns, providing co… |
| [spikes/SHARED-001/api](modules/spikes__shared__001__api.md) | Provides the HTTP API surface for the SHARED-001 spike, exposing a FastAPI application (`app`) with endpoin… |
| [spikes/SHARED-001/enforcement](modules/spikes__shared__001__enforcement.md) | Provides region-based access control enforcement for tenants, validating tenant regional assignments and ga… |
| [spikes/SHARED-001/metadata](modules/spikes__shared__001__metadata.md) | Defines the global metadata store for tenant configuration data accessible across all regions. Exposes `Glo… |
| [spikes/SHARED-001/regions](modules/spikes__shared__001__regions.md) | Provides mock region-specific data stores for multi-region tenant data management, with per-region implemen… |
| [spikes/SHARED-001/router](modules/spikes__shared__001__router.md) | Provides region-based routing for multi-tenant requests, mapping tenants to their designated regions and di… |
| [spikes/SHARED-001/tests](modules/spikes__shared__001__tests.md) | Provides the test suite for the SHARED-001 spike, validating multi-region data residency architecture. Cove… |
| [spikes/SHARED-002](modules/spikes__shared__002.md) | Contains the SHARED-002 spike that prototypes a local development environment setup using Docker Compose. I… |
| [spikes/SHARED-002/configs](modules/spikes__shared__002__configs.md) | Provides sample configuration fixtures for the SHARED-002 spike, specifically a JSON journey request payloa… |
| [spikes/SHARED-002/configs/opa](modules/spikes__shared__002__configs__opa.md) | Provides an Open Policy Agent (OPA) Rego policy configuration for the SHARED-002 spike, defining a permissi… |
| [spikes/SHARED-002/scripts](modules/spikes__shared__002__scripts.md) | Provides cross-platform convenience scripts (PowerShell for Windows and Bash for Unix-like systems) to boot… |
| [spikes/SHARED-002/services](modules/spikes__shared__002__services.md) | Declares the Python runtime dependencies for the SHARED-002 spike's services component, pinning the web/API… |
| [spikes/SHARED-002/services/hub](modules/spikes__shared__002__services__hub.md) | Provides a containerized FastAPI-based `hub` service that exposes an HTTP endpoint for receiving journey re… |
| [spikes/SHARED-002/services/memory](modules/spikes__shared__002__services__memory.md) | Provides a standalone, tenant-scoped in-memory storage microservice built with FastAPI, exposing a REST end… |
| [src/execution_service](modules/src__execution_service.md) | Bootstraps and manages the lifecycle of the execution service, a FastAPI-based microservice that orchestrat… |
| [src/execution_service/core](modules/src__execution_service__core.md) | Provides the core Temporal orchestration layer for the execution service, exposing a durable `JourneyStoreW… |
| [src/execution_service/executor](modules/src__execution_service__executor.md) | (no responsibility returned) |
| [src/execution_service/executor/temporal](modules/src__execution_service__executor__temporal.md) | Implements the Temporal-backed execution backend for the execution service, providing durable orchestration… |
| [src/execution_service/models](modules/src__execution_service__models.md) | Defines the Pydantic request and response schemas for the execution service's journey lifecycle API. This m… |
| [src/execution_service/repositories](modules/src__execution_service__repositories.md) | Provides the data-access (repository) layer for the execution service, encapsulating persistence logic for… |
| [src/execution_service/routers](modules/src__execution_service__routers.md) | This module defines the FastAPI HTTP layer for the Execution Service, exposing REST and Server-Sent Event (… |
| [src/execution_service/services](modules/src__execution_service__services.md) | Provides the service layer for the execution_service, encapsulating journey lifecycle operations such as cr… |
| [src/execution_service/utils](modules/src__execution_service__utils.md) | Provides shared utility functions for the execution_service, currently focused on validating optional HTTP… |
| [src/reinvention_ai_integration_hub](modules/src__reinvention_ai_integration_hub.md) | Serves as the top-level package for the Reinvention AI Integration Hub, exposing a FastAPI application (`ap… |
| [src/reinvention_ai_integration_hub/agent_matching](modules/src__reinvention_ai_integration_hub__agent_matching.md) | Provides agent-to-workflow-step matching capabilities, offering two complementary strategies: a two-stage `… |
| [src/reinvention_ai_integration_hub/agent_matching/a2a](modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) | Implements the Agent-to-Agent (A2A) protocol layer for the agent_matching subsystem, providing agent discov… |
| [src/reinvention_ai_integration_hub/auth](modules/src__reinvention_ai_integration_hub__auth.md) | Provides authentication and authorization primitives for the reinvention_ai_integration_hub system, integra… |
| [src/reinvention_ai_integration_hub/core](modules/src__reinvention_ai_integration_hub__core.md) | This module is the core engine of the AI integration hub, providing the central orchestration, execution, a… |
| [src/reinvention_ai_integration_hub/executor](modules/src__reinvention_ai_integration_hub__executor.md) | Provides tool-matching strategies that map workflow plan steps to appropriate MCP tools for execution. Expo… |
| [src/reinvention_ai_integration_hub/helpers](modules/src__reinvention_ai_integration_hub__helpers.md) | Provides a collection of shared helper utilities supporting the integration hub's journey execution and str… |
| [src/reinvention_ai_integration_hub/models](modules/src__reinvention_ai_integration_hub__models.md) | Defines the canonical Pydantic data models and enums for the Reinvention AI Integration Hub, covering tenan… |
| [src/reinvention_ai_integration_hub/prompts](modules/src__reinvention_ai_integration_hub__prompts.md) | This module centralizes prompt templates and prompt-generation logic for various AI-driven capabilities in… |
| [src/reinvention_ai_integration_hub/repositories](modules/src__reinvention_ai_integration_hub__repositories.md) | Provides the data access layer for the integration hub, encapsulating persistence operations for agent regi… |
| [src/reinvention_ai_integration_hub/routers](modules/src__reinvention_ai_integration_hub__routers.md) | Defines the FastAPI HTTP routing layer for the Reinvention AI Integration Hub, exposing endpoints for chat… |
| [src/reinvention_ai_integration_hub/services](modules/src__reinvention_ai_integration_hub__services.md) | (no responsibility returned) |
| [src/reinvention_ai_integration_hub/services/litellm_service](modules/src__reinvention_ai_integration_hub__services__litellm_service.md) | Deploys and configures a self-contained LiteLLM proxy service that provides a unified interface to multiple… |
| [src/reinvention_ai_integration_hub/services/litellm_service/client](modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) | Provides the top-level client abstraction for the LiteLLM service, exposing a unified interface (`LiteLLMCl… |
| [src/reinvention_ai_integration_hub/services/litellm_service/connectors](modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) | This module provides connector implementations for interfacing with LiteLLM through two distinct integratio… |
| [src/reinvention_ai_integration_hub/services/litellm_service/server](modules/src__reinvention_ai_integration_hub__services__litellm_service__server.md) | Bootstraps and runs a standalone LiteLLM proxy server that fronts multiple LLM providers (OpenAI, Anthropic… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test](modules/src__reinvention_ai_integration_hub__services__litellm_service__test.md) | Provides a suite of standalone test scripts and utility classes for validating the LiteLLM service integrat… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/data](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__data.md) | Provides static test fixture data (sample transcripts) used by the litellm_service test suite. Contains a Q… |
| [src/reinvention_ai_integration_hub/services/litellm_service/test/output](modules/src__reinvention_ai_integration_hub__services__litellm_service__test__output.md) | Stores JSON test output artifacts generated by the litellm_service test suite. These files capture historic… |
| [src/reinvention_ai_integration_hub/services/temporal_service](modules/src__reinvention_ai_integration_hub__services__temporal_service.md) | Provides infrastructure and configuration for integrating Temporal workflow orchestration into the Integrat… |
| [src/reinvention_ai_integration_hub/services/workflow_context_source](modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) | Defines an abstraction for fetching workflow execution context (status, steps) used in Workflow Ask Mode, w… |
| [src/reinvention_ai_integration_hub/tenantconfig](modules/src__reinvention_ai_integration_hub__tenantconfig.md) | Provides the tenant configuration persistence layer for the integration hub, defining a `DatabaseAdapter` a… |
| [src/reinvention_ai_integration_hub/utils](modules/src__reinvention_ai_integration_hub__utils.md) | Provides shared utility functionality for the reinvention_ai_integration_hub package, including a comprehen… |
| [tests](modules/tests.md) ⚠️ | Provides the test suite for the Reinvention AI Integration Hub, covering unit and integration tests across… |
| [tests/data](modules/tests__data.md) | Holds static JSON fixture data used by the test suite. Provides mock payloads representing workflows (colle… |


---

**Related surfaces.** [HLD Components](../hld/components.md) · [HLD Architecture](../hld/architecture.md) · [Codebase Guide](../modules/index.md)
