# Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution Documentation — Bounded contexts

A bounded context is a self-consistent area of the domain — its own language, its own rules, its own model boundaries. Modules within a context speak the same dialect; modules across contexts may use the same word for different concepts (e.g. `Customer` in Billing vs Support). Sourced from the business-semantics agent's domain rollup; descriptions are LLM-derived against the modules it groups.

## `agent registry / ai agent orchestration platform seed data`

Modules participating in the 'agent registry / ai agent orchestration platform seed data' domain.

**Modules in this context:**

- `migrations/seed_data/demo02`

**Capabilities (1):**

- **demo02** — Provides static seed data (JSON) for initializing agent records in the demo02 demo/test environment. Each entry describes an agent's identity, capabilities, runtime configuration, skills, supported I/O modes, integration endpoints, and lifecycle metadata used to bootstrap or reset the system state. This module is isolated with no code-level dependencies and is presumably consumed by a migration or seeding script at runtime rather than through code imports.

## `agent registry / configuration management for an ai agent execution platform`

Modules participating in the 'agent registry / configuration management for an ai agent execution platform' domain.

**Modules in this context:**

- `src/execution_service/repositories`

**Capabilities (1):**

- **repositories** — Provides a repository layer for agent registry persistence within the execution service, exposing CRUD operations and queries over agent configurations. Supports a dual-mode backend that switches between PostgreSQL (via `tenantconfig.database`) and a JSON file-based mock store depending on environment configuration. Currently isolated in the module graph, so it is not yet wired into other modules but is intended to be consumed by execution-service components needing agent registry access.

## `agent-to-agent (a2a) protocol integration and multi-agent task delegation/discovery`

Modules participating in the 'agent-to-agent (a2a) protocol integration and multi-agent task delegation/discovery' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching/a2a`

**Capabilities (1):**

- **a2a** — This module implements the Agent-to-Agent (A2A) protocol infrastructure for discovering, matching, and delegating tasks to remote agents. It exposes a `DiscoveryService` (via `AgentCardService`) for publishing A2A-compliant agent cards and matching agents by skills/capabilities, an `A2AClientAgent` for delegating tasks and tracking their lifecycle over HTTP, and an `A2ASDKAdapter` for bidirectional conversion between the project's custom `a2a_protocol` models and the official `a2a-sdk` types. The graph indicates it is currently isolated (no fan-in/fan-out), suggesting it is a self-contained integration surface intended to be consumed by higher-level orchestration layers or exposed via FastAPI endpoints.

## `agentic ai orchestration / llm tool-use integration hub (mcp + a2a protocols)`

Modules participating in the 'agentic ai orchestration / llm tool-use integration hub (mcp + a2a protocols)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/core`

**Capabilities (1):**

- **Implements the core agentic orchestration engine of the AI integration hub** — Implements the core agentic orchestration engine of the AI integration hub. Runs multi-turn LLM conversation loops (`AgenticOrchestrator`) that discover tools, sanitize messages, and route chat completions through an MCP (Model Context Protocol) backend via `MCPConnector`, execute tool calls through `MCPExecutor` and `ToolCallHandler` (including approval gating), and load prompt/skill content through `SkillsLoader`. Also provides adjacent capabilities for agent-to-agent JSON-RPC calls (`A2ACaller`), plan validation (`PlanValidator`), workflow state transitions (`WorkflowStateMachine`), and SSE-based planning lifecycle events (`AgentActivityEmitter`). The module is currently isolated in the dependency graph (no fan-in/fan-out recorded), but internally its submodules compose together to form the runtime backbone that higher-level API/service layers would consume.

## `ai agent orchestration / streaming llm integration and journey execution infrastructure`

Modules participating in the 'ai agent orchestration / streaming llm integration and journey execution infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/helpers`

**Capabilities (1):**

- **helpers** — Provides shared helper utilities for the reinvention AI integration hub, including SSE stream response formatting and enrichment (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), fluent metadata construction (`MetadataBuilder`), Claude Agent Skill loading with front-matter parsing and hot-reload (`ClaudeSkillLoader`), stateless journey context extraction from conversation history (`JourneyContextTracker`), and a standalone script for populating marketplace metadata for agents in the database (`MarketplaceInfoPopulator`). These helpers form the reusable formatting, metadata, event, and skill-loading substrate consumed across the hub's streaming and journey execution flows.

## `ai agent orchestration / workflow (journey) building and execution`

Modules participating in the 'ai agent orchestration / workflow (journey) building and execution' domain.

**Modules in this context:**

- `bruno-collection/jounery builder service`

**Capabilities (1):**

- **jounery builder service** — Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definitions for interacting with the service's REST endpoints. The collection covers agent lifecycle management (register, get, list, update status, delete), AI-powered workflow generation via streaming and non-streaming chat completions, workflow execution streaming, model listing, and health checks. This module is isolated in the dependency graph, serving as a standalone developer/QA tooling artifact for manually testing and documenting the Journey Builder service API.

## `ai agent orchestration and workflow-to-agent assignment`

Modules participating in the 'ai agent orchestration and workflow-to-agent assignment' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching`

**Capabilities (1):**

- **agent_matching** — Provides agent matching capabilities that assign the most suitable agents to workflow steps. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and offers two matching strategies: a two-stage `HybridAgentMatcher` that combines LLM-based skill inference with A2A capability matching, and a `SingleShotAgentMatcher` that sends the full agent catalogue and all steps to an LLM in a single call for simultaneous skill inference and ranking with fallback and dependency resolution. Depends on the A2A client, MCP connector, agent registry models/services, tenant configuration, and prompt templates for skill inference and agent ranking.

## `ai agent workflow orchestration / journey execution`

Modules participating in the 'ai agent workflow orchestration / journey execution' domain.

**Modules in this context:**

- `src/execution_service/executor`

**Capabilities (1):**

- **executor** — This module implements the Journey Executor, a sequential execution engine responsible for running agent-matched journey plans in the execution service. It normalizes agent-matching payloads into ordered executable plans, resolves step dependencies, and executes each step through a three-tier strategy (MCP tool chains, direct agent API calls, or LLM fallback). It manages authentication for agent/marketplace calls (JWT, OAuth2, API keys, token exchange), detects and handles Human-in-the-Loop (HITL) scenarios with checkpoint rehydration for Temporal workflow resumption, matches workflow steps to MCP tools both statically and via LLM-driven semantic matching, and streams real-time execution progress as Server-Sent Events (SSE) to clients. The graph indicates it is isolated (no recorded fan-in/fan-out at the module boundary), suggesting it is accessed via lazy imports from higher-level workflow entry points not captured in the dependency graph.

## `ai integration hub / workflow orchestration platform providing chat completion apis and journey/integration automation`

Modules participating in the 'ai integration hub / workflow orchestration platform providing chat completion apis and journey/integration automation' domain.

**Modules in this context:**

- `.`

**Capabilities (1):**

- **.** — Root module of the Reinvention AI Integration Hub (Journey Builder API) — a Python/FastAPI application providing chat completion and workflow orchestration capabilities backed by Temporal, PostgreSQL, Redis, and AWS services. This directory contains top-level bootstrapping and operational artifacts: entry point scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch Uvicorn servers, container/deployment configuration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), Python packaging (`pyproject.toml`, `requirements.txt`), database migration configuration (`alembic.ini`), API contract (`openapi.yaml`), Nx monorepo integration (`project.json`), environment templating (`.env.example`), a browser-based test harness (`test-chat.html`), and repository governance files (`README.md`, `CODEOWNERS`, `.gitignore`). It composes and launches the runtime for underlying application packages such as `reinvention_ai_integration_hub` and `execution_service`.

## `ai workflow orchestration / mcp tool execution`

Modules participating in the 'ai workflow orchestration / mcp tool execution' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/executor`

**Capabilities (1):**

- **executor** — Provides tool-matching logic that maps multi-step LLM-generated workflow plans to concrete MCP (Model Context Protocol) tool invocations. Exposes both a hardcoded matcher tailored for market-research demo scenarios and a dynamic LLM-driven matcher for general workflows, serving as the execution-planning layer that bridges high-level plans and callable MCP tools. The module is currently isolated in the dependency graph with no known internal consumers or dependents.

## `ai/llm integration and orchestration platform (multi-tenant ai service hub)`

Modules participating in the 'ai/llm integration and orchestration platform (multi-tenant ai service hub)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub`

**Capabilities (1):**

- **reinvention_ai_integration_hub** — Serves as the top-level package and FastAPI application entry point for the Reinvention AI Integration Hub. It bootstraps the web server (`app.py`), configures CORS middleware, mounts routers for chat, evaluation, health, models, and agents, runs Alembic database migrations at startup, initializes downstream services (execution service, agent registry, Redis LLM cache), and installs global exception handlers. This module is the composition root that wires routers, services, and tenant database configuration together for the integration hub.

## `ai/llm integration platform — multi-tenant api gateway for chat completions, agent registry, and model orchestration`

Modules participating in the 'ai/llm integration platform — multi-tenant api gateway for chat completions, agent registry, and model orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing endpoints for chat completions (standard, streaming, and journey reconnection with Redis-backed semantic caching), agent registry CRUD and status management, model listing (via tenant allowlist or LiteLLM proxy), evaluation result retrieval, and health/service-info checks. Acts as the entry-point web layer that authenticates tenants and delegates to underlying services (agent_registry_service, journey_builder_service, redis_llm_cache_service, evaluation_service, manifest_transformer) and repositories (tenant_config_repository).

## `ai/llm proxy infrastructure and multi-provider model gateway configuration`

Modules participating in the 'ai/llm proxy infrastructure and multi-provider model gateway configuration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/server`

**Capabilities (1):**

- **Provides the LiteLLM proxy server bootstrap for the integration hub** — Provides the LiteLLM proxy server bootstrap for the integration hub. It manages dependency installation, loads environment variables, and launches a LiteLLM proxy process configured via `config.yaml`, which enumerates model routes and credentials across multiple AI providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The module is currently isolated in the dependency graph — no other modules import from it — indicating it is used as a standalone entrypoint/script rather than a library.

## `api gateway / governance layer for external connector integrations (residency, policy, audit compliance)`

Modules participating in the 'api gateway / governance layer for external connector integrations (residency, policy, audit compliance)' domain.

**Modules in this context:**

- `spikes/HUB-006/gateway`

**Capabilities (1):**

- **gateway** — Implements the connector gateway package for the HUB-006 spike, exposing a `ConnectorGateway` that coordinates connector invocations with governance controls — residency verification, OPA policy enforcement, authentication shim preparation, audit trail emission, and response filtering. The package `__init__` re-exports the gateway module as the public entry point. Per the graph block, this module is currently isolated (no tracked fan-in or fan-out), suggesting it is a standalone spike prototype not yet wired into the broader system.

## `authorization / access control policy configuration`

Modules participating in the 'authorization / access control policy configuration' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs/opa`

**Capabilities (1):**

- **opa** — Provides the Open Policy Agent (OPA) authorization policy configuration for a local development environment. The `policy.rego` file defines an `allow` rule that unconditionally permits all requests, serving as a permissive baseline policy for spike/development scenarios where real authorization enforcement is not required. This module is isolated with no inter-module dependencies.

## `authorization / policy enforcement for multi-tenant systems`

Modules participating in the 'authorization / policy enforcement for multi-tenant systems' domain.

**Modules in this context:**

- `spikes/HUB-006/policy`

**Capabilities (1):**

- **policy** — Provides an authorization policy engine module implementing deny-by-default access control via an OPA (Open Policy Agent) style evaluator. It exposes policy decision primitives for validating tenant operations against connector access, operations, regions, and data classifications. The module is currently isolated in the dependency graph with no internal consumers or dependencies.

## `backend application configuration for an integration hub (mcp/kafka-based service)`

Modules participating in the 'backend application configuration for an integration hub (mcp/kafka-based service)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/core`

**Capabilities (1):**

- **core** — Provides core application configuration infrastructure for the HUB-001 backend spike, exposing a `Settings` class that loads environment-driven parameters such as backend URLs, MCP endpoints, and Kafka connection details. Marked as isolated in the dependency graph, this module currently has no internal collaborators, but is structured to serve as a shared configuration source for other backend components.

## `backend application package (spike prototype)`

Modules participating in the 'backend application package (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app`

**Capabilities (1):**

- **Marks the `app` directory as a Python package for the HUB-001 backend spike** — Marks the `app` directory as a Python package for the HUB-001 backend spike. Currently empty with no initialization logic or exports; serves purely as a namespace anchor for submodules within the backend application.

## `connector configuration management (integration hub / api connectors)`

Modules participating in the 'connector configuration management (integration hub / api connectors)' domain.

**Modules in this context:**

- `spikes/HUB-006/config`

**Capabilities (1):**

- **config** — Provides centralized configuration management for connector settings within the HUB-006 spike, loading connector-specific configuration (authentication strategies, filtering rules, rate limits, JWKS settings) from JSON files and exposing a queryable interface via `ConfigManager`. The package `__init__` re-exports `config_manager` as the module's public entry point. This module is isolated in the current dependency graph with no known internal collaborators.

## `control tower / event-driven manifest processing (logistics or supply-chain hub messaging)`

Modules participating in the 'control tower / event-driven manifest processing (logistics or supply-chain hub messaging)' domain.

**Modules in this context:**

- `spikes/HUB-004/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-004 spike's Kafka messaging layer, exercising the `kafka_producer` and `control_tower_consumer` components to verify end-to-end event production and consumption, correlation ID propagation, and latency requirements for manifest events. This module is isolated (no fan-in/fan-out in the graph) and functions as a standalone test suite for the spike.

## `customer journey / event-driven messaging configuration fixtures`

Modules participating in the 'customer journey / event-driven messaging configuration fixtures' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs`

**Capabilities (1):**

- **configs** — Holds sample configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file that models a journey request payload (tenant identifier, action type, and message/timestamp fields) usable for manual testing or as a reference request shape. The module is isolated in the dependency graph, indicating it is consumed externally (e.g., via CLI invocation or manual loading) rather than imported by other Python modules.

## `database migration / environment seed data for a multi-tenant ai agent platform`

Modules participating in the 'database migration / environment seed data for a multi-tenant ai agent platform' domain.

**Modules in this context:**

- `migrations/seed_data/uat01`

**Capabilities (1):**

- **uat01** — Provides environment-specific seed data (JSON fixtures) for the UAT01 deployment, used by database migrations to bootstrap tenant configurations and agent registrations. Contains `agents.json` defining agent metadata, capabilities, runtime settings, and status, alongside `tenant_configs.json` specifying tenant-level LiteLLM proxy settings, caching, MCP integration, agent orchestration flags, and allowed models. This module is isolated (no code dependencies) and serves as static input data consumed by migration scripts.

## `database migration tooling / devops`

Modules participating in the 'database migration tooling / devops' domain.

**Modules in this context:**

- `scripts`

**Capabilities (1):**

- **scripts** — Provides operational/maintenance scripts for the project, currently a standalone utility that verifies whether the database's Alembic migration state matches the latest head revision. It is isolated from the rest of the codebase (no fan-in or fan-out) and is intended to be run directly as a CLI check, likely in CI or deployment pipelines.

## `database provisioning / infrastructure setup for a multi-tenant integration hub`

Modules participating in the 'database provisioning / infrastructure setup for a multi-tenant integration hub' domain.

**Modules in this context:**

- `db_configration`

**Capabilities (1):**

- **db_configration** — Provides the database initialization layer for the Integration Hub, defining the PostgreSQL schema (tenant configurations and agent registry) and a standalone setup utility that bootstraps the database from a DATABASE_URL, applies schema.sql, and optionally seeds sample data from JSON. Operates as an isolated module with no in-repo dependencies, intended to be run as a one-time provisioning step.

## `database schema migration / devops tooling`

Modules participating in the 'database schema migration / devops tooling' domain.

**Modules in this context:**

- `migrations`

**Capabilities (1):**

- **migrations** — Provides the Alembic database migration infrastructure for the project, including the environment configuration (`env.py`) that supports both offline SQL generation and online migration application, a Mako template for scaffolding new migration scripts, and documentation for migration workflows. It bootstraps Alembic against the application's database configuration to manage schema changes and seed data across environments. This module is isolated in the dependency graph and operates as a standalone tooling layer invoked via the Alembic CLI.

## `database schema migrations and seed data management for a multi-tenant integration hub (tenant configuration and agent registry)`

Modules participating in the 'database schema migrations and seed data management for a multi-tenant integration hub (tenant configuration and agent registry)' domain.

**Modules in this context:**

- `migrations/versions`

**Capabilities (1):**

- **versions** — Contains Alembic database migration scripts for the Integration Hub, defining the schema evolution and data seeding for core tables `ih_tenant_configs` and `agent_registry`. The baseline migration (`0001`) creates the foundational tables, followed by data seeding (`0002`) from JSON seed files with environment variable resolution, and subsequent revision scripts that incrementally update tenant configuration values (Redis URLs, semantic rerank/embedding models, semantic cache tuning parameters like `distance_threshold`, `debug_top_k`, `rerank_top_k`) and agent registry entries (input/output schemas for `codebuilder-009`, `deployer-010`, and the reverse engineering agent, along with HTTP timeout and enabled status). Each migration provides both `upgrade` and `downgrade` paths. The module is isolated in the dependency graph, invoked externally by the Alembic CLI rather than imported by application code.

## `database seeding / demo environment provisioning for a multi-agent system`

Modules participating in the 'database seeding / demo environment provisioning for a multi-agent system' domain.

**Modules in this context:**

- `migrations/seed_data/demo01`

**Capabilities (1):**

- **demo01** — Provides static seed data for bootstrapping the demo01 demonstration environment, specifically defining two preconfigured agent records — an orchestrator agent (`orchestrator-001`) and an architect agent (`architect-002`) — along with their runtime settings, capabilities, and skills. This module is isolated in the dependency graph and functions as a data fixture consumed by the migration/seeding infrastructure at initialization time.

## `developer tooling / ai assistant configuration`

Modules participating in the 'developer tooling / ai assistant configuration' domain.

**Modules in this context:**

- `.github/instructions`

**Capabilities (1):**

- **instructions** — Provides AI assistant coding instructions for the repository, specifying behavioral guidelines such as avoiding unsolicited documentation generation and requiring clarification over assumption when requirements are ambiguous. This module is isolated with no code-level dependencies and serves as configuration/guidance metadata consumed by AI tooling (e.g., GitHub Copilot).

## `developer tooling / local development infrastructure`

Modules participating in the 'developer tooling / local development infrastructure' domain.

**Modules in this context:**

- `spikes/SHARED-002`

**Capabilities (1):**

- **SHARED-002** — Provides a self-contained local development environment spike (SHARED-002/SHARED-004) that stands up the full application stack via Docker Compose, including the `hub` and `memory` application services alongside supporting infrastructure (`postgres`, `redis`, `kafka`, `temporal`, `temporal-ui`, `vector-store`, `opa`, `keycloak`). Documented via README to enable developers to run the entire system locally with hot reload. This is an isolated module with no code-level dependencies on or from other modules in the graph.

## `developer tooling / local environment bootstrap`

Modules participating in the 'developer tooling / local environment bootstrap' domain.

**Modules in this context:**

- `spikes/SHARED-002/scripts`

**Capabilities (1):**

- **scripts** — Provides cross-platform convenience scripts (PowerShell and Bash variants) to launch the local development environment for the SHARED-002 spike by invoking `docker compose` from the project root. This module is an isolated tooling helper with no code-level dependencies on other modules in the repository.

## `developer/qa documentation for the integration hub platform`

Modules participating in the 'developer/qa documentation for the integration hub platform' domain.

**Modules in this context:**

- `docs`

**Capabilities (1):**

- **docs** — Houses human-readable and diagrammatic documentation for the Integration Hub system, covering overall architecture (tech stack, data flow, sequence diagrams), the Marketplace agent authentication/authorization flow (OAuth OBO with Keycloak and secret retrieval from the Marketplace GraphQL API), QA handover notes for the Reverse Engineering flow feature, and a DrawIO diagram visualizing frontend, orchestration, and processing components. This module is isolated in the dependency graph — it contains no code and is not imported by other modules; it exists purely as reference material for developers and QA.

## `devops / ci-cd pipeline automation`

Modules participating in the 'devops / ci-cd pipeline automation' domain.

**Modules in this context:**

- `.github/workflows`

**Capabilities (1):**

- **workflows** — Defines the GitHub Actions CI/CD pipeline for the Integration Hub application, orchestrating Docker image builds, tests, AWS ECR image pushes, and EKS deployments by delegating to a reusable `py-k8s-build-deploy.yml` workflow hosted in the `Accenture-NEU/312826_ci-cd` repository. This module is isolated within the code dependency graph (it is configuration, not code) and serves as the operational entry point that ties the repository's build/deploy lifecycle to shared organizational CI infrastructure and AWS cloud targets.

## `devops / kubernetes deployment infrastructure for an ai integration hub service`

Modules participating in the 'devops / kubernetes deployment infrastructure for an ai integration hub service' domain.

**Modules in this context:**

- `k8s`

**Capabilities (1):**

- **k8s** — Provides the Kubernetes deployment manifests for the integration-hub application, assembled via Kustomize. It defines the full runtime topology: an isolated `integration-hub` Namespace, a `ServiceAccount` for pod identity, a `ConfigMap` (`integration-hub-config`) holding non-sensitive environment settings (Python, skills, models, auth, document API, Keycloak, executor, agentic mode, Redis, LiteLLM), a `Secret` (`integration-hub-secrets`) for DB connection strings, auth secrets, and API keys, a 4-replica `Deployment` running `reinvention-ai/integration-hub:latest` with resource limits and scheduling rules, a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, and an NGINX `Ingress` routing `/riai/integration-hub` to the service. The `kustomization.yml` stitches these together with common labels. This module is isolated in the code graph — it is infrastructure configuration consumed by the Kubernetes cluster / CI-CD pipeline rather than by other source modules.

## `devops agent registry / seed data for a multi-tenant agent orchestration platform`

Modules participating in the 'devops agent registry / seed data for a multi-tenant agent orchestration platform' domain.

**Modules in this context:**

- `migrations/seed_data/devops11`

**Capabilities (1):**

- **devops11** — Provides seed data for the devops11 environment, specifically a JSON fixture describing agent configurations (identity, provider, protocol, skills, runtime, and lifecycle status) used to bootstrap agent records for a tenant. This module is isolated in the dependency graph and functions purely as a static data source consumed by migration/seeding tooling.

## `durable workflow orchestration for journey execution (temporal-based)`

Modules participating in the 'durable workflow orchestration for journey execution (temporal-based)' domain.

**Modules in this context:**

- `src/execution_service/core`

**Capabilities (1):**

- **core** — Provides the core Temporal integration layer for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey lifecycle state (planning, execution, step results, HITL), a `ExecutionServiceTemporalClient` wrapper that orchestrates journey and execution workflows (create/update/cancel, signals, queries, plan approval, state sync), and an `ExecutionServiceWorker` that spawns and manages Temporal workers on journey-store and per-tenant execution task queues. The package uses lazy `__getattr__` imports to keep the Temporal workflow sandbox import footprint minimal and deterministic. It appears isolated in the current graph but internally composes `execution_service.executor` components (normalizer, workflow, caller_token_store) and the shared `services.temporal_service.client`.

## `enterprise ai assistant prompt engineering for transformation journey planning, itsm automation, and knowledge-base q&a`

Modules participating in the 'enterprise ai assistant prompt engineering for transformation journey planning, itsm automation, and knowledge-base q&a' domain.

**Modules in this context:**

- `skills`

**Capabilities (1):**

- **skills** — This module is a catalog of markdown-based system prompts and skill definitions that configure the behavior of various AI assistant modes and journey builders. It contains prompt specifications for distinct operational modes — ASK MODE for constrained Q&A over enterprise knowledge bases (`ask_mode.md`), ITSM engineering workflows for ServiceNow ticket resolution (`itsm_engineering.md`), and multiple journey builder variants (`journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`) for enterprise transformation planning. It also provides skill catalogs and rulebooks (`skills.md`, `nond_skills.md`, `ump_skills.md`) defining phase naming conventions, tool execution patterns, and the shared `EXECUTION_PAYLOAD` JSON contract, plus a `planning_orchestrator.md` documenting SSE event protocols for agent activity lifecycle. As an isolated module in the dependency graph, these files are consumed externally (likely loaded at runtime as prompts) rather than importing or being imported by other code modules.

## `enterprise ai workflow automation and orchestration (agentic journey building with rag, planning, and execution)`

Modules participating in the 'enterprise ai workflow automation and orchestration (agentic journey building with rag, planning, and execution)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services`

**Capabilities (1):**

- **services** — This module is the service layer of the reinvention AI integration hub, orchestrating business logic for AI-driven workflow journey building, planning, and execution. It provides services for agent registry management with caching, RAG-based document retrieval and context building from Enterprise Memory, LLM-based conversation intent detection, summarization, and subskill classification, workflow plan parsing with agent matching, journey lifecycle orchestration via state machines, HTTP communication with the Execution Service, evaluation of journey faithfulness via LLM-as-judge, Redis-backed exact and semantic LLM response caching, transformation of marketplace manifests into internal agent registry entries, and extraction of structured form metadata from LLM outputs. The `JourneyBuilderService` acts as the central orchestrator, composing the other services with core (orchestrators, state machines, MCP connectors), repositories, models, and helpers to drive end-to-end workflow creation and streaming execution.

## `enterprise saas integration / connector hub (crm, itsm, customer support)`

Modules participating in the 'enterprise saas integration / connector hub (crm, itsm, customer support)' domain.

**Modules in this context:**

- `spikes/HUB-006/connectors`

**Capabilities (1):**

- **connectors** — Provides mock enterprise SaaS connector implementations (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, simulating third-party API operations such as CRM queries, ITSM incident/change management, and support ticket handling. Each connector performs token-based authentication and emits audit events via a shared `audit` module, serving as scaffolding for POC/testing without hitting real external systems. The module is currently isolated in the dependency graph, indicating it stands alone as a spike prototype.

## `enterprise security / integration hub testing (identity federation, policy-driven data governance, and saas connectors like salesforce, servicenow, zendesk)`

Modules participating in the 'enterprise security / integration hub testing (identity federation, policy-driven data governance, and saas connectors like salesforce, servicenow, zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006/tests`

**Capabilities (1):**

- **tests** — Provides the integration and unit test suite for the HUB-006 security spike, validating end-to-end behavior across the hub, gateway, vault, policy, audit, and shim components. Tests cover token exchange, policy enforcement, response/PII filtering, audit trail emission, data residency, threat validation (SQL injection, XSS, path traversal, rate limiting), and connector-specific flows for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, indicating it is a leaf test package that exercises the spike's runtime modules without being imported by them.

## `event streaming / kafka messaging infrastructure`

Modules participating in the 'event streaming / kafka messaging infrastructure' domain.

**Modules in this context:**

- `event-library`

**Capabilities (1):**

- **event-library** — Packages a reusable Kafka producer library (`reinvention-ai-kafka`) intended to be consumed by other Reinvention AI modules. This directory contains only packaging metadata (`pyproject.toml` using hatchling) and documentation (`README.md`) describing installation, usage, environment configuration, and package structure. It is isolated in the current dependency graph, indicating it is distributed as a standalone package rather than imported directly from sibling modules in this repository.

## `event streaming / manifest event publishing (journey and step lifecycle events)`

Modules participating in the 'event streaming / manifest event publishing (journey and step lifecycle events)' domain.

**Modules in this context:**

- `spikes/HUB-004/producer`

**Capabilities (1):**

- **producer** — Provides a Kafka producer for publishing manifest events (journey and step events) to a Kafka topic with Avro serialization backed by a schema registry. Handles schema loading, tenant/journey/step-based partitioning, and payload normalization. This module appears to be an isolated spike (no fan-in/fan-out in the graph), likely serving as a proof-of-concept for HUB-004.

## `event streaming / messaging infrastructure spike for manifest event backbone`

Modules participating in the 'event streaming / messaging infrastructure spike for manifest event backbone' domain.

**Modules in this context:**

- `spikes/HUB-004`

**Capabilities (1):**

- **HUB-004** — Isolated spike (HUB-004) that validates Apache Kafka as the event backbone for the manifest event system. It provides a self-contained local development environment via `docker-compose-kafka.yaml` (Zookeeper, Kafka broker, Schema Registry, Kafka UI), centralized connection settings in `KafkaConfig`, topic design documentation establishing `skyhigh.manifest.events.v1` as the single active topic, and experiments around correlation ID propagation and Avro schema registry integration for event versioning.

## `event-driven messaging / kafka consumer for a control tower manifest event pipeline (spike prototype)`

Modules participating in the 'event-driven messaging / kafka consumer for a control tower manifest event pipeline (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-004/consumer`

**Capabilities (1):**

- **consumer** — Provides a Kafka-based Control Tower consumer for the HUB-004 spike that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), functioning as a standalone spike artifact.

## `event-driven messaging / kafka event publishing infrastructure`

Modules participating in the 'event-driven messaging / kafka event publishing infrastructure' domain.

**Modules in this context:**

- `event-library/src/event_library`

**Capabilities (1):**

- **event_library** — Provides a self-contained event publishing library that abstracts Kafka producer interactions behind a CloudEvents-compliant envelope. It offers a high-level `send_event` helper that validates payloads, constructs event envelopes (enriching them with JWT-derived context and OpenTelemetry trace propagation), and asynchronously publishes messages to Kafka topics derived from event type names. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone reusable library intended for consumption by external services.

## `event-driven messaging / observability testing`

Modules participating in the 'event-driven messaging / observability testing' domain.

**Modules in this context:**

- `event-library/tests`

**Capabilities (1):**

- **tests** — Provides unit tests for the event-library's event publishing functionality, verifying `send_event` behavior including JWT enrichment, trace ID propagation, event context management, and validation of required event fields. This is an isolated test module with no inter-module dependencies in the project graph.

## `execution service — cross-cutting request validation and observability (tracing/caller headers)`

Modules participating in the 'execution service — cross-cutting request validation and observability (tracing/caller headers)' domain.

**Modules in this context:**

- `src/execution_service/utils`

**Capabilities (1):**

- **utils** — Provides shared utility helpers for the execution service, primarily HTTP header validation for tracing and caller identification. Exposes validators that enforce UUID formats for `trace_id`/`transaction_id` and alphanumeric format for `product_caller`, raising `HTTPException` on invalid input. Currently isolated in the module dependency graph (no fan-in or fan-out), suggesting it is either unused or consumed dynamically.

## `identity and access management (authentication/authorization) for an ai integration hub`

Modules participating in the 'identity and access management (authentication/authorization) for an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/auth`

**Capabilities (1):**

- **auth** — Provides authentication and authorization infrastructure for the integration hub, centered on Keycloak-based JWT validation. It exposes a FastAPI dependency (`get_token_claims`) that validates Bearer tokens, extracts verified claims into a `TokenClaims` dataclass, and seeds request-scoped event context, with an optional bypass when Keycloak is disabled. The `keycloak` submodule handles low-level concerns: JWT signature verification against JWKS, OAuth 2.0 Token Exchange (RFC 8693) for acting on behalf of users, and permission checks via role inspection or Keycloak's Decision API. This module is currently isolated in the dependency graph but is designed to be consumed by FastAPI route handlers throughout the hub.

## `infrastructure / workflow orchestration deployment (temporal on kubernetes)`

Modules participating in the 'infrastructure / workflow orchestration deployment (temporal on kubernetes)' domain.

**Modules in this context:**

- `spikes/HUB-001/helm`

**Capabilities (1):**

- **helm** — Provides Helm chart configuration values for deploying a Temporal server with Cassandra persistence in a local development spike environment (HUB-001), including UI, schema setup jobs, and multi-tenant namespace configuration. This module is an isolated deployment/infrastructure artifact with no code-level dependencies on other modules in the repository.

## `integration hub / connector platform for third-party saas systems (salesforce, servicenow, zendesk)`

Modules participating in the 'integration hub / connector platform for third-party saas systems (salesforce, servicenow, zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006`

**Capabilities (1):**

- **HUB-006** — Provides the top-level scaffolding and deployment configuration for the HUB-006 Integration Hub spike, including Docker containerization (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`), version control hygiene (`.gitignore`), architectural documentation (`sequencediagram.md`, `shim.drawio`), and a consolidated test runner (`run_tests.py`) that orchestrates connector test suites for Salesforce, ServiceNow, and Zendesk by composing test cases from the `tests` module and exporting audit events.

## `journey manifest schema definition and compilation (workflow/journey orchestration tooling)`

Modules participating in the 'journey manifest schema definition and compilation (workflow/journey orchestration tooling)' domain.

**Modules in this context:**

- `spikes/HUB-003`

**Capabilities (1):**

- **HUB-003** — Spike/POC directory for HUB-003 that prototypes a Journey Manifest Schema & Compilation system, including JSON schema validation and manifest compilation logic. Provides a top-level test runner (`run_tests.py`) that aggregates validation, compilation, and negative-case test suites from the `tests` module, along with documentation and dependency specifications for the proof-of-concept.

## `journey orchestration / api performance benchmarking spike`

Modules participating in the 'journey orchestration / api performance benchmarking spike' domain.

**Modules in this context:**

- `spikes/HUB-002/rest-api`

**Capabilities (1):**

- **rest-api** — Implements a standalone spike REST API server (HUB-002) built with FastAPI for compiling and executing journey definitions, exposing endpoints for journey compilation, asynchronous execution with status tracking, and health checks. Its purpose is to benchmark REST API latency against an MCP server implementation for comparison. The module is isolated with no intra-project dependencies, relying only on external libraries (FastAPI, Uvicorn, Pydantic) and local `schemas`/`session_manager` helpers.

## `journey orchestration / workflow execution via mcp (model context protocol) tooling`

Modules participating in the 'journey orchestration / workflow execution via mcp (model context protocol) tooling' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-server`

**Capabilities (1):**

- **mcp-server** — Implements a standalone MCP (Model Context Protocol) server spike for journey compilation, execution, and status monitoring. It exposes `journey_compile`, `journey_run`, and `journey_status` tool endpoints via FastMCP, backed by a thread-safe `SessionManager` that tracks journey definitions and run state in-memory, with Pydantic schemas validating journey structures and progress notifications. Packaged with a Dockerfile and requirements.txt for containerized deployment. The graph indicates this module is isolated — it is a self-contained spike (HUB-002) with no in-repo consumers or dependencies.

## `journey orchestration hub in a microservices architecture (shared-002 spike)`

Modules participating in the 'journey orchestration hub in a microservices architecture (shared-002 spike)' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/hub`

**Capabilities (1):**

- **hub** — Provides the `hub` microservice — a FastAPI application exposing a POST endpoint that receives `JourneyRequest` payloads and orchestrates journeys by forwarding data via `httpx` to a downstream memory service. Packaged as a container via a `Dockerfile` (Python 3.12-slim, uvicorn on port 8080 with hot reload). The dependency graph shows this module as isolated with no in-repo fan-in or fan-out, so it interacts with peer services only over HTTP at runtime.

## `kafka/event-streaming infrastructure provisioning for a manifest-events pipeline`

Modules participating in the 'kafka/event-streaming infrastructure provisioning for a manifest-events pipeline' domain.

**Modules in this context:**

- `spikes/HUB-004/scripts`

**Capabilities (1):**

- **scripts** — Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike: creating the `skyhigh.manifest.events.v1` topic with the desired partition and retention configuration, and registering the corresponding Avro schema (`manifest_event.avsc`) with the Confluent Schema Registry under the `-value` subject. This module is isolated in the dependency graph and serves as a one-shot setup utility for the spike environment.

## `llm gateway / ai model proxy infrastructure (litellm multi-tenant proxy with mcp server configuration management)`

Modules participating in the 'llm gateway / ai model proxy infrastructure (litellm multi-tenant proxy with mcp server configuration management)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service`

**Capabilities (1):**

- **litellm_service** — Self-contained deployment module that packages and configures the LiteLLM proxy server as a multi-tenant LLM gateway. It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) of a LiteLLM proxy backed by PostgreSQL, along with a sidecar service that synchronizes MCP (Model Context Protocol) server definitions from a YAML config into the LiteLLM database using `sync_mcp_servers_to_db`. It also exposes a Python-side `Config` class for other application code to consume LiteLLM SDK and proxy connection settings (API keys, proxy URLs, timeouts), plus operational helpers like `healthcheck.py` and `entrypoint-sync.sh` for container lifecycle. The graph reports this module as isolated, so it currently has no in-repo importers or dependencies — it functions as a standalone deployable service with a configuration surface ready for future integration.

## `llm inference / ai model integration`

Modules participating in the 'llm inference / ai model integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/client`

**Capabilities (1):**

- **client** — Provides the client-layer entry point for the LiteLLM service, exposing a unified `LiteLLMClient` that abstracts over SDK and Proxy connection modes (selected via `ConnectorType`) and routes completion, streaming, model listing, and health check operations to the appropriate underlying connector. The package `__init__` re-exports the client for convenient import. This module appears isolated in the dependency graph, suggesting it is a self-contained client facade intended to be consumed by higher-level LiteLLM service orchestration code not yet wired in.

## `llm integration / ai service connectivity`

Modules participating in the 'llm integration / ai service connectivity' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

**Capabilities (1):**

- **connectors** — Provides connector implementations for interacting with LiteLLM services through two distinct transport mechanisms: `ProxyConnector` for HTTP-based communication with a LiteLLM Proxy Server (handling completion requests, model listing, and health checks with authentication) and `SDKConnector` for direct in-process model inference via the LiteLLM SDK across multiple LLM providers (OpenAI, Anthropic, Cohere, etc.). Both connectors support streaming and non-streaming completion flows. The module is currently isolated in the dependency graph, exposing its connectors at the package level for other components to consume.

## `llm integration test artifacts / qa evidence`

Modules participating in the 'llm integration test artifacts / qa evidence' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/output`

**Capabilities (1):**

- **output** — Stores historical test output artifacts (JSON files) generated by the litellm_service test suite. These files capture results from various validation runs including SDK-vs-proxy connector performance comparisons, multi-model metric comparisons (bedrock-claude vs groq-llama), tenant-based model access restriction tests, and rate limiting/throttling tests. The directory serves purely as a persistence location for timestamped test evidence and is isolated in the dependency graph (no code imports from or into it).

## `llm integration testing / observability for a multi-tenant ai gateway`

Modules participating in the 'llm integration testing / observability for a multi-tenant ai gateway' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test`

**Capabilities (1):**

- **test** — Provides a suite of manual/integration test scripts for the LiteLLM service, exercising its client against real proxy and SDK endpoints. Tests cover SDK-vs-proxy performance comparison, multi-model routing across providers (AWS Bedrock, Groq), transcript summarization (streaming and batch), multi-tenant model access restrictions, and rate-limit/throttling enforcement. Each script loads configuration from environment (via `dotenv` and the sibling `config` module) and drives `LiteLLMClient` from the parent `litellm_service` package, emitting JSON reports of metrics like latency, token usage, and success rates.

## `llm prompt templates for an ai agent integration hub`

Modules participating in the 'llm prompt templates for an ai agent integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/prompts`

**Capabilities (1):**

- **prompts** — This module is intended to be the central registry of prompt templates used by the Reinvention AI Integration Hub, grouping prompts for tasks such as agent ranking, journey synthesis, skill inference, summarization, ask-mode intent detection, and evaluation. The package `__init__.py` re-exports submodules `agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization` for downstream consumption. In its current state, however, the submodules are placeholders with no implementations, and the module is graph-isolated (no fan-in or fan-out), meaning nothing yet imports from it and it depends on nothing.

## `marketplace api testing / secrets retrieval tooling`

Modules participating in the 'marketplace api testing / secrets retrieval tooling' domain.

**Modules in this context:**

- `bruno-collection/Marketplace API`

**Capabilities (1):**

- **Marketplace API** — Provides a Bruno/Postman collection definition for the Marketplace API, exposing a GraphQL `fetchSecretDetails` query used to retrieve AWS Secrets Manager credentials (OAuth client configuration and API headers). This is an isolated tooling artifact intended for manual API exploration and testing rather than runtime code integration.

## `mcp (model context protocol) server spike / developer tooling proof-of-concept`

Modules participating in the 'mcp (model context protocol) server spike / developer tooling proof-of-concept' domain.

**Modules in this context:**

- `spikes/HUB-002`

**Capabilities (1):**

- **HUB-002** — Contains the HUB-002 spike: a proof-of-concept 'Minimal Journey MCP Server' packaged for Docker-based orchestration. Provides build context configuration (`.dockerignore`), multi-container setup (`docker-compose.yml`) wiring together MCP server and client containers with networking, volumes, and environment variables, and documentation (`README.md`) covering validation results, features, setup, API endpoints, and architecture. This module is isolated in the dependency graph — it stands alone as an experimental spike rather than being consumed by or consuming other modules.

## `mcp (model context protocol) tooling / journey orchestration client (spike prototype)`

Modules participating in the 'mcp (model context protocol) tooling / journey orchestration client (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-client`

**Capabilities (1):**

- **mcp-client** — A standalone command-line MCP (Model Context Protocol) client spike that loads journey manifests from JSON files, compiles them via remote MCP tools using `fastmcp`, and streams real-time execution progress back to the user. Packaged as a Docker container based on Python 3.12, it runs `canvas.py` as its entry point and is isolated with no other modules in the workspace depending on it or depended upon by it.

## `mcp server integration/performance testing for a journey orchestration hub (spike hub-002)`

Modules participating in the 'mcp server integration/performance testing for a journey orchestration hub (spike hub-002)' domain.

**Modules in this context:**

- `spikes/HUB-002/tests`

**Capabilities (1):**

- **tests** — Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, exercising journey workflow operations (compile, run, status) via a `fastmcp` client. Tests cover end-to-end journey execution, server connectivity checks, session management (persistence, concurrency, isolation, multiple runs), error handling, and latency benchmarking that compares MCP tool-call overhead against equivalent REST API calls using `httpx`. The module is isolated with no internal fan-in/fan-out, functioning as a standalone verification harness for the spike.

## `multi-region data residency and compliance for multi-tenant systems`

Modules participating in the 'multi-region data residency and compliance for multi-tenant systems' domain.

**Modules in this context:**

- `spikes/SHARED-001`

**Capabilities (1):**

- **SHARED-001** — Contains a technical spike (SHARED-001) exploring multi-region data residency patterns to ensure tenant data remains within designated geographic regions for compliance. Provides configuration loading via `config.py`, dependency specification, and a consolidated test runner (`run_all_tests.py`) that orchestrates region routing, data residency, global metadata, and end-to-end test suites from the `tests` module.

## `multi-region tenant data residency and access control (data sovereignty / regional data isolation)`

Modules participating in the 'multi-region tenant data residency and access control (data sovereignty / regional data isolation)' domain.

**Modules in this context:**

- `spikes/SHARED-001/api`

**Capabilities (1):**

- **api** — Provides the HTTP entry point for the SHARED-001 spike: a FastAPI application exposing REST endpoints for multi-region tenant data access, metadata lookup, regional tenant listing, and cross-region access testing. It orchestrates request handling by composing regional routing, region-specific data stores, access enforcement, and global metadata services, pulling runtime settings from `config`.

## `multi-region tenant data residency and request routing (compliance / geo-isolation)`

Modules participating in the 'multi-region tenant data residency and request routing (compliance / geo-isolation)' domain.

**Modules in this context:**

- `spikes/SHARED-001/tests`

**Capabilities (1):**

- **tests** — This module contains the test suite for the SHARED-001 spike, validating region-based tenant routing and data residency enforcement. It exercises four main areas: global metadata lookup (`test_global_metadata`), region routing of tenant requests (`test_region_routing`), data residency and cross-region access controls (`test_data_residency`), and end-to-end integration flows combining routing, enforcement, and metadata (`test_end_to_end`). The graph indicates this module is isolated in the dependency graph (likely because the tests import sibling spike code via `sys.path` manipulation rather than as a proper package), but at runtime it exercises the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components of the spike.

## `multi-region tenant data storage / data residency`

Modules participating in the 'multi-region tenant data storage / data residency' domain.

**Modules in this context:**

- `spikes/SHARED-001/regions`

**Capabilities (1):**

- **regions** — Provides regional data store implementations for tenant data, with separate mock stores for EU, US, and Asia Pacific regions. Exposes a factory function (`get_region_store`) that maps region identifiers to their corresponding region store instances, enabling region-aware tenant data operations (store, retrieve, existence check, list). This module is currently isolated in the dependency graph.

## `multi-tenant / multi-region metadata management (shared infrastructure)`

Modules participating in the 'multi-tenant / multi-region metadata management (shared infrastructure)' domain.

**Modules in this context:**

- `spikes/SHARED-001/metadata`

**Capabilities (1):**

- **metadata** — Provides a global metadata store module for tenant configuration management across regions. It exposes centralized access to tenant-to-region mappings and related configuration, sourcing its initialization data from the `config` module's TENANT_REGION_MAPPING.

## `multi-tenant ai agent integration and workflow orchestration persistence`

Modules participating in the 'multi-tenant ai agent integration and workflow orchestration persistence' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/repositories`

**Capabilities (1):**

- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. Supports multiple storage backends including PostgreSQL (via SQLAlchemy and a database adapter factory) and mock JSON file storage for agents. Defines an abstract `WorkflowRepository` protocol with a concrete SQLAlchemy implementation, and exposes CRUD-style methods for querying agents by ID, tenant, type, provider, and tags, managing lifecycle activation, and creating/updating tenant configs. This module is currently isolated in the dependency graph but is designed as the persistence boundary between domain models and storage infrastructure.

## `multi-tenant ai agent platform bootstrap / database seeding for development environments`

Modules participating in the 'multi-tenant ai agent platform bootstrap / database seeding for development environments' domain.

**Modules in this context:**

- `migrations/seed_data/dev01`

**Capabilities (1):**

- **dev01** — Provides development-environment seed data (JSON fixtures) for the `dev01` tenant, supplying initial database records for agent registrations and tenant-level configuration. The `agents.json` file defines agent entities with their metadata, capabilities, skills, runtime settings, and protocol versions, while `tenant_configs.json` specifies tenant-scoped settings including LiteLLM proxy configuration, LLM caching with reranking, MCP server URLs and allowed tools, fallback/secondary agent behavior, agentic mode limits, and allowed models. This module is isolated in the dependency graph — it is pure static data consumed by migration/bootstrap tooling to initialize a dev environment.

## `multi-tenant ai/llm integration hub configuration`

Modules participating in the 'multi-tenant ai/llm integration hub configuration' domain.

**Modules in this context:**

- `config`

**Capabilities (1):**

- **config** — Provides static JSON configuration and sample data used across the Integration Hub, including tenant configurations (LiteLLM proxy, caches, MCP servers, allowed models), sample agent definitions for the agent registry, per-model parameter compatibility rules for various LLM backends, context builder settings for retrieval strategies, and an example marketplace agent specification. These files serve as templates and reference configs consumed by services and spike prototypes such as `services/litellm_service/test`, `spikes/HUB-006/shim`, and the `spikes/SHARED-001` API, enforcement, metadata, and router modules for tenant setup, model routing, and testing.

## `multi-tenant configuration management / tenant onboarding for an ai integration platform`

Modules participating in the 'multi-tenant configuration management / tenant onboarding for an ai integration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/tenantconfig`

**Capabilities (1):**

- **tenantconfig** — Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` interface for CRUD operations on tenant configs and offering multiple implementations: an AWS RDS PostgreSQL adapter (`AWSRDSPostgresAdapter`) backed by SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), and a JSON-file-based `MockConfigAdapter` for testing. A factory function (`get_database_adapter`) selects the appropriate implementation based on the `DATABASE_ADAPTER_TYPE` environment variable, enabling swap-in of storage backends without changing callers. The graph indicates this module is currently isolated (no tracked fan-in/out), suggesting it is consumed dynamically or via runtime configuration rather than static imports.

## `multi-tenant data residency and regional compliance enforcement`

Modules participating in the 'multi-tenant data residency and regional compliance enforcement' domain.

**Modules in this context:**

- `spikes/SHARED-001/enforcement`

**Capabilities (1):**

- **enforcement** — Enforces regional data residency and access control policies for tenants, validating that tenant operations occur within their designated region and blocking unauthorized cross-region data access. Composes configuration data from the `config` module and coordinates with region routing logic to apply geographic data boundary rules.

## `multi-tenant memory/state storage microservice`

Modules participating in the 'multi-tenant memory/state storage microservice' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/memory`

**Capabilities (1):**

- **memory** — Provides a minimal containerized FastAPI microservice for storing tenant-scoped memory/action payloads in an in-memory store. Exposes a REST endpoint on port 8081 via uvicorn, packaged as a Docker image for isolated deployment. Currently operates as a standalone module with no inter-module dependencies within the codebase.

## `multi-tenant request routing / regional infrastructure`

Modules participating in the 'multi-tenant request routing / regional infrastructure' domain.

**Modules in this context:**

- `spikes/SHARED-001/router`

**Capabilities (1):**

- **router** — Provides region-based routing logic for multi-tenant requests, mapping tenant IDs to regional endpoints and validating region identifiers. Depends on the `config` module (per the graph's fan_out) to obtain tenant-to-region mappings and regional configuration. Currently has no fan-in consumers within the analyzed graph, suggesting it is an entry-point or standalone spike component.

## `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`

Modules participating in the 'multi-tenant workflow orchestration infrastructure (temporal on kubernetes)' domain.

**Modules in this context:**

- `spikes/HUB-001/k8s`

**Capabilities (1):**

- **k8s** — Provides Kubernetes deployment manifests for tenant-scoped Temporal worker services in the HUB-001 spike. Defines three parallel Deployment resources (`acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker`) that run Temporal workers, each bound to tenant-specific task queues and MCP service endpoints across isolated namespaces. This module is isolated in the dependency graph and consumed at deploy time by cluster tooling rather than by other code modules.

## `observability and tracing utilities for an ai integration/orchestration platform`

Modules participating in the 'observability and tracing utilities for an ai integration/orchestration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/utils`

**Capabilities (1):**

- **utils** — Provides cross-cutting utility helpers for the Integration Hub, primarily (1) a Kafka-backed control team event emitter that captures tracing context (trace IDs, JWT bearer tokens, session identifiers) from HTTP requests or event payloads and publishes structured lifecycle events for journeys, streams, and step executions, and (2) HTTP header validation/sanitization for tracing fields like `trace_id`, `transaction_id`, and `product_caller`. Also includes documentation (`CT_Events_README.md`) describing the event bridge schemas. The graph reports this module as isolated, indicating it is likely imported dynamically or intended as a shared utility layer not yet reflected in static import edges.

## `security / authentication middleware for a connector hub`

Modules participating in the 'security / authentication middleware for a connector hub' domain.

**Modules in this context:**

- `spikes/HUB-006/shim`

**Capabilities (1):**

- **shim** — Implements a security shim that sits between the hub and external connectors, mediating authentication, request validation, and response sanitization. It generates tokens for multiple auth strategies (OAuth, API keys, JWT), filters PII from responses using configurable patterns, and performs defense-in-depth threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking) with threat scoring. All security boundary crossings emit audit events. It composes configuration from the `config` module while integrating internal helpers for vault access, auditing, and threat validation.

## `security auditing / compliance logging for integration hub`

Modules participating in the 'security auditing / compliance logging for integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/audit`

**Capabilities (1):**

- **audit** — Provides a centralized audit logging subsystem for the HUB-006 spike, responsible for capturing, storing, and reporting security boundary events across the Integration Hub for regulatory compliance and threat tracking. The package exposes its functionality via `audit_service`, offering event type classification and a service interface to record auditable actions. It is currently isolated in the module graph, indicating it is a self-contained utility not yet wired into other modules.

## `service dependency / build configuration`

Modules participating in the 'service dependency / build configuration' domain.

**Modules in this context:**

- `spikes/SHARED-002/services`

**Capabilities (1):**

- **services** — Declares Python runtime dependencies for the FastAPI-based services in the SHARED-002 spike, pinning versions of `fastapi`, `uvicorn`, `httpx`, and `pydantic` needed to run and develop the service layer. This module is isolated in the dependency graph (no internal fan-in or fan-out) and functions purely as a package manifest.

## `spike experimentation artifacts / compiled workflow outputs (hitl and branching flows)`

Modules participating in the 'spike experimentation artifacts / compiled workflow outputs (hitl and branching flows)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiled_outputs`

**Capabilities (1):**

- **compiled_outputs** — Stores compiled JSON output artifacts produced by the HUB-003 spike, including a branching flow definition (`branching_compiled.json`), a general compiled output (`compiled.json`), and a Human-In-The-Loop compiled result (`compiled_hitl.json`). This module is isolated with no code dependencies — it serves purely as a data/artifact directory holding serialized results from spike experimentation.

## `temporal workflow orchestration / journey execution backend`

Modules participating in the 'temporal workflow orchestration / journey execution backend' domain.

**Modules in this context:**

- `spikes/HUB-001/backend`

**Capabilities (1):**

- **backend** — Provides the backend deployment and operational tooling for a Temporal-based workflow execution system. Packages the Temporal worker as a Docker container (`Dockerfile`), and offers CLI utilities to monitor workflow state (`check_workflows.py`) and to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`). This module appears isolated in the dependency graph, functioning as a standalone entry-point layer that connects to a Temporal server and invokes workflows defined elsewhere in the application.

## `temporal workflow orchestration cluster deployment and tenant namespace isolation (infrastructure spike)`

Modules participating in the 'temporal workflow orchestration cluster deployment and tenant namespace isolation (infrastructure spike)' domain.

**Modules in this context:**

- `spikes/HUB-001`

**Capabilities (1):**

- **HUB-001** — Isolated spike (HUB-001) that validates Temporal's viability as the durable workflow engine for the platform, focusing on cluster deployment and multi-tenancy. It bundles a `docker-compose-temporal.yaml` local stack (Temporal server, admin-tools, UI, PostgreSQL, and three tenant workers), a PowerShell script `register-namespaces.ps1` for provisioning per-tenant namespaces via `tctl`/`kubectl`, and documentation (`README.md`, `IMPLEMENTATION_VERIFICATION.md`) covering deployment, verification steps, and acceptance-criteria evidence. It is a standalone module with no code fan-in/fan-out — its outputs are deployment artifacts and verified patterns to be adopted elsewhere.

## `test fixtures for a data-processing journey/workflow engine spike`

Modules participating in the 'test fixtures for a data-processing journey/workflow engine spike' domain.

**Modules in this context:**

- `spikes/HUB-002/inputs`

**Capabilities (1):**

- **inputs** — Provides example journey configuration JSON files used as input fixtures for the HUB-002 spike. Contains a correct multi-step data processing journey (initialize, load, transform, validate, save) and a variant with an intentional failure at step 2 to exercise error-handling paths. The module is isolated in the dependency graph and functions purely as static test/reference data.

## `test fixtures for llm-based transcript analysis (meeting notes, customer service call handling)`

Modules participating in the 'test fixtures for llm-based transcript analysis (meeting notes, customer service call handling)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

**Capabilities (1):**

- **data** — Holds static text fixtures (sample meeting and banking call transcripts) used as input data for tests of the LiteLLM service's transcript processing and analysis features. This module is isolated in the dependency graph and contains no code, only test data consumed by sibling test files.

## `testing and qa for an ai agent integration/orchestration hub (chat completions, agent registry, workflow matching, itsm/servicenow integration)`

Modules participating in the 'testing and qa for an ai agent integration/orchestration hub (chat completions, agent registry, workflow matching, itsm/servicenow integration)' domain.

**Modules in this context:**

- `tests`

**Capabilities (1):**

- **tests** — Provides the automated test suite for the `reinvention_ai_integration_hub` project, covering unit and integration tests across chat completion endpoints (streaming, caching, Bedrock model support), agent registry operations, workflow matching, routing/intent classification, marketplace authentication, ServiceNow client integration, Redis-based LLM caching, control team event emission, and the core integration engine. It also exposes a standalone FastAPI `agent_registry_app` and launcher script used both for manual smoke testing and by spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) that consume test fixtures and harness code from here. The package's `conftest.py` and `__init__.py` mark it as a discoverable pytest package.

## `testing/quality assurance for a journey manifest compilation and validation toolchain (workflow/journey orchestration domain)`

Modules participating in the 'testing/quality assurance for a journey manifest compilation and validation toolchain (workflow/journey orchestration domain)' domain.

**Modules in this context:**

- `spikes/HUB-003/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. It exercises positive compilation across example manifests (`test_compilation.py`), schema validation of all example manifests (`test_validation.py`), negative-case error detection like duplicate step IDs and invalid references (`test_negative_cases.py`), and offers a CLI utility for ad-hoc manifest validation and compilation (`test_manifest.py`). The module is marked isolated in the dependency graph, so it stands alone as the verification harness for the sibling `compiler` package (invoking `compiler.compiler` and `compiler.validator`) without being consumed by other modules.

## `uncategorised`

Modules grouped by inferred domain hint.

**Modules in this context:**

- `skills/subskills`
- `src/reinvention_ai_integration_hub/models`

**Capabilities (2):**

- **models** — Central Pydantic data-model layer for the Reinvention AI Integration Hub, defining schemas for multi-tenant configuration, chat completions with agentic/MCP tool support, agent registration under the A2A Protocol v1.0, agent-to-agent messaging and discovery, workflow planning lifecycle (from creation through validation, approval, and execution), evaluation results, and context-builder retrieval configurations. The package `__init__` re-exports the primary models (`TenantConfig`, `ChatMessage`, `ChatCompletionRequest`/`Response`, `AgentDefinition`, `AgentRegistry`, `A2AMessage`, `A2AProtocol`) to provide a unified import surface for consumers across the hub. The graph block marks this module as isolated with no recorded fan-in/fan-out, indicating it is a pure schema module intended to be depended on by service, API, and orchestration layers elsewhere in the codebase.
- **subskills** — Defines the catalog of domain-specific subskills that can be dynamically loaded and composed on top of a base Ask Mode skill. Each markdown file specifies a discrete capability (document readers, writers, analyzers, advisors, researchers, planners, communicators, transformers, and integrators) with its own system prompt, expected inputs/outputs, and internal dependencies on other subskills. The `_classifier_prompt.md` and `_config.json` files provide the runtime infrastructure — a classifier LLM prompt template and configuration knobs (confidence thresholds, fast-path triggers, composition templates, allow/deny lists) — used to select the single best-matching subskill from a user prompt and splice its body into the composed system prompt. As an isolated module in the graph, the subskills directory functions as a self-contained plug-in library consumed by an upstream Ask Mode orchestrator.

## `workflow / journey orchestration manifest validation`

Modules participating in the 'workflow / journey orchestration manifest validation' domain.

**Modules in this context:**

- `spikes/HUB-003/schemas`

**Capabilities (1):**

- **schemas** — Provides JSON Schema definitions for validating journey manifest files across multiple journey topologies. A single base schema (`journey.base.schema.json`) establishes shared step and manifest structure, and four specialized schemas extend it to enforce topology-specific constraints: linear (task-only, no conditions/loops), branching (requires `entry`, disallows `loop`), looping (requires `entry`, permits loop configs), and human-in-the-loop (adds a `human` step kind with required human config). This module is isolated in the dependency graph and functions as a self-contained schema contract layer for journey manifest validation.

## `workflow execution / journey orchestration`

Modules participating in the 'workflow execution / journey orchestration' domain.

**Modules in this context:**

- `src/execution_service/services`

**Capabilities (1):**

- **services** — Provides the service layer for journey lifecycle management within the execution service, exposing operations for creating, updating, cancelling, and retrieving journey state. Delegates persistence and orchestration to a Temporal workflow-based backend via `execution_service.core.temporal_client`. Currently isolated in the module dependency graph with no recorded fan-in or fan-out.

## `workflow orchestration / ai workflow context retrieval (ask mode support)`

Modules participating in the 'workflow orchestration / ai workflow context retrieval (ask mode support)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/workflow_context_source`

**Capabilities (1):**

- **workflow_context_source** — Defines an abstraction for fetching workflow execution context (status, steps completed, total steps, etc.) to support Workflow Ask Mode. Exposes an abstract `WorkflowContextSource` base class, a concrete `TemporalWorkflowContextSource` that pulls journey context from an execution service client, and a `get_workflow_context_source` factory that selects an implementation by source type. The module is currently isolated in the dependency graph (no listed fan-in/fan-out), so its consumers are not resolved through the graph.

## `workflow orchestration / distributed data processing (temporal-based plan execution with multi-tenancy)`

Modules participating in the 'workflow orchestration / distributed data processing (temporal-based plan execution with multi-tenancy)' domain.

**Modules in this context:**

- `spikes/HUB-001/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-001 spike, validating Temporal workflow behavior including end-to-end plan execution from templates, workflow recovery after Docker container/pod failures, and multi-tenant isolation across task queues. This module is isolated in the dependency graph and serves as the test harness for the spike's Temporal-based orchestration components.

## `workflow orchestration / integration platform (hub spike)`

Modules participating in the 'workflow orchestration / integration platform (hub spike)' domain.

**Modules in this context:**

- `spikes/HUB-006/hub`

**Capabilities (1):**

- **hub** — This module provides the core integration hub orchestration layer, exposing the `IntegrationHub` class which manages workflow runs by generating unique run identifiers, tracking execution state, coordinating connector step execution through a gateway, and emitting audit events during workflow lifecycle. The package's `__init__.py` re-exports the hub API from `integration_hub`. The module appears to be isolated in the dependency graph (likely a spike/prototype), though its implementation references `audit` and `gateway` collaborators for cross-cutting concerns.

## `workflow orchestration / journey execution api testing`

Modules participating in the 'workflow orchestration / journey execution api testing' domain.

**Modules in this context:**

- `bruno-collection/Execution Service`

**Capabilities (1):**

- **Execution Service** — This module is a Bruno API test/documentation collection for the Execution Service, providing HTTP request specifications for managing journey workflow executions. It covers the full lifecycle of journey operations including creation, updating, cancellation, retrieval of state and payloads, step-level result inspection, human-in-the-loop approvals and input signals, and multiple streaming execution modes (full journey, single phase, single step) via Server-Sent Events. The collection is isolated with no dependencies on or from other modules in the graph, serving as a standalone API client/testing artifact for the external Execution Service.

## `workflow orchestration / journey execution engine (spike hub-003)`

Modules participating in the 'workflow orchestration / journey execution engine (spike hub-003)' domain.

**Modules in this context:**

- `spikes/HUB-003/temporal_executor`

**Capabilities (1):**

- **temporal_executor** — This module implements a Temporal-based workflow executor that runs compiled journey manifests as durable workflows. It defines the `JourneyWorkflow` orchestrator, activity implementations (tool execution, human-in-the-loop approval, error handling), a client/worker lifecycle wrapper, and a CLI entry point. It is a self-contained spike (isolated in the dependency graph) that consumes compiled manifests (referenced via `compiler.compiler` in the example script) and turns them into executable Temporal workflows supporting sequential steps, loops, conditional branches, and HITL approvals.

## `workflow orchestration / plan execution and event tracing`

Modules participating in the 'workflow orchestration / plan execution and event tracing' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/schemas`

**Capabilities (1):**

- **schemas** — Defines and centralizes Pydantic schema models for the backend application, providing validated data structures for execution plans (`Plan`, `Step`, `PlanMetadata`) used in Kafka messaging and API interactions, as well as event tracking schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) for distributed tracing of journey and step lifecycle events. The package `__init__.py` aggregates these exports for centralized import access.

## `workflow orchestration / temporal infrastructure`

Modules participating in the 'workflow orchestration / temporal infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/temporal_service`

**Capabilities (1):**

- **temporal_service** — Provides shared Temporal workflow infrastructure for the application, including a Docker Compose stack (PostgreSQL, Temporal server, Web UI) for running Temporal locally, a base `TemporalClientWrapper` that manages SDK connection lifecycle, and singleton accessors (`set_temporal_client`, `set_temporal_worker`) that register global instances of the client and a `PlanningTemporalWorker` for use across services. Also supplies `.env.example` documenting connection settings, task queues, concurrency, retries, timeouts, and HITL configuration. Currently isolated in the dependency graph — no other modules import from it in the analyzed graph, though it is designed as foundational infrastructure to be consumed by workflow/activity implementations elsewhere.

## `workflow orchestration and customer journey automation platform (temporal-based execution engine with kafka event streaming)`

Modules participating in the 'workflow orchestration and customer journey automation platform (temporal-based execution engine with kafka event streaming)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/services`

**Capabilities (1):**

- **services** — Provides the service layer for the HUB-001 backend spike, implementing Temporal-based workflow orchestration for two distinct use cases: plan execution pipelines (via `PlanExecutionWorkflow` with step-by-step activities like initialize/load/transform/validate/save) and customer journey execution (via `JourneyWorkflow` supporting task, human approval, loop, and conditional routing steps). It also includes mock MCP clients (ART, GenWizard, SynOps) for simulating external service integrations, Temporal client/worker infrastructure for connecting to and processing tasks from a Temporal server, and a Kafka-backed manifest event emitter with lazy loading and logging fallback for distributed event tracking with correlation IDs. This module appears to be isolated in the dependency graph, suggesting it is a self-contained spike prototype.

## `workflow orchestration for ai agent journey/plan execution with human-in-the-loop approvals`

Modules participating in the 'workflow orchestration for ai agent journey/plan execution with human-in-the-loop approvals' domain.

**Modules in this context:**

- `src/execution_service/executor/temporal`

**Capabilities (1):**

- **temporal** — Implements the Temporal-backed execution backend for the execution service, providing durable, distributed workflow orchestration for journey plan execution and planning lifecycles. This module composes a full Temporal integration: workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) that manage step execution with concurrency limits, DAG-based dependency resolution, HITL gates, and approval flows; activities (`resolve_and_execute_step`) that bridge Temporal to the executor's step logic and tenant/agent resolution; a tenant-isolated client (`ExecutorTemporalClient`) for starting workflows and sending signals; an embedded worker (`EmbeddedTemporalWorker`) running in-process with per-tenant task queues; a streaming helper (`TemporalExecutionStreamHelper`) that bridges Temporal events to SSE; and supporting utilities for DAG analysis, error classification, HITL handling, and tool execution orchestration.

## `workflow/journey event tracking and observability (event-driven pipeline instrumentation)`

Modules participating in the 'workflow/journey event tracking and observability (event-driven pipeline instrumentation)' domain.

**Modules in this context:**

- `spikes/HUB-004/schemas`

**Capabilities (1):**

- **schemas** — Defines Avro schemas for event contracts used in a workflow/journey tracking system. Provides three record types: `JourneyEvent` for journey-level events, `StepEvent` for step-level execution events with tracing metadata, and `ManifestEvent` as a unified schema encompassing both journey and step event fields. These schemas serve as the wire-format contracts for event serialization and distributed observability. The module is isolated in the dependency graph, suggesting it functions as a standalone schema definition artifact consumed by external producers/consumers (likely via Avro tooling or a schema registry) rather than being imported by other code in this spike.

## `workflow/journey execution orchestration api (agentic ai or human-in-the-loop task automation)`

Modules participating in the 'workflow/journey execution orchestration api (agentic ai or human-in-the-loop task automation)' domain.

**Modules in this context:**

- `src/execution_service/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP/SSE API layer for the Execution Service, exposing REST endpoints for the full journey execution lifecycle: journey CRUD (`journeys.py`), plan attachment and approval workflow (`planning.py`), step result retrieval and updates (`steps.py`), human-in-the-loop input/approval/control signals (`input.py`), workflow context aggregation for LLM Q&A (`context.py`), health checks (`health.py`), and two SSE streaming endpoints — one that initiates execution via a Temporal client and streams events (`execute.py`), and one read-only observer stream (`stream.py`). Routers validate requests, delegate to the `journey_store` service and Temporal execution client, inject user context into steps, and format workflow events for real-time client consumption.

## `workflow/journey execution orchestration service (temporal-based)`

Modules participating in the 'workflow/journey execution orchestration service (temporal-based)' domain.

**Modules in this context:**

- `src/execution_service`

**Capabilities (1):**

- **execution_service** — Bootstraps and exposes the execution service application, wiring together FastAPI routers (context, execute, health, input, journeys, planning, steps, stream) with Temporal SDK clients/workers and the journey store. Manages the lifecycle of the service by initializing shared Temporal clients, starting workers, and coordinating startup/shutdown of workflow and journey storage connections. Serves as the composition root that external hosts invoke to run the execution service.

## `workflow/journey execution service api contracts`

Modules participating in the 'workflow/journey execution service api contracts' domain.

**Modules in this context:**

- `src/execution_service/models`

**Capabilities (1):**

- **models** — Defines Pydantic request and response models for the execution service's REST API, providing the schema layer for journey lifecycle operations (create, update, execute, cancel), state and payload queries, step result retrieval, and input signal submission. This module is isolated in the dependency graph, serving as a standalone data contract definition consumed by API handlers.

## `workflow/journey execution service — api testing environment configuration`

Modules participating in the 'workflow/journey execution service — api testing environment configuration' domain.

**Modules in this context:**

- `bruno-collection/Execution Service/environments`

**Capabilities (1):**

- **environments** — Provides Bruno API client environment configuration for local development of the Execution Service, defining the base URL and identifier variables (tenant, workflow, step, journey, auth token) used when invoking Execution Service endpoints from Bruno request collections. This module is isolated with no inter-module dependencies.

## `workflow/journey orchestration manifest compilation (hub-003 spike)`

Modules participating in the 'workflow/journey orchestration manifest compilation (hub-003 spike)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiler`

**Capabilities (1):**

- **This module implements a self-contained journey manifest compiler toolchain** — This module implements a self-contained journey manifest compiler toolchain. It loads JSON journey manifests from disk (`loader.py`), validates them against JSON Schemas and Pydantic models (`validator.py`, `models.py`), and compiles them into normalized `CompiledJourney` graph representations after checking structural invariants like unique step IDs, valid references, reachability, and loop/human-step rules (`compiler.py`). A CLI entry point (`cli.py`) exposes validation and compilation as command-line operations emitting JSON. The graph indicates this module is isolated, so it operates as a standalone spike/prototype with no other in-repo consumers or dependencies.

## `workflow/journey orchestration manifests (spike prototype)`

Modules participating in the 'workflow/journey orchestration manifests (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-003/manifests`

**Capabilities (1):**

- **manifests** — Provides example journey manifest JSON configurations for the HUB-003 spike, illustrating different workflow orchestration patterns: linear sequential steps (`linear_example.json`), conditional branching on step results (`branching_example.json`), retry/looping logic for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These serve as reference fixtures or sample inputs for a journey/workflow engine prototype and are not imported by other modules in the graph.

## `workflow/journey orchestration test fixtures`

Modules participating in the 'workflow/journey orchestration test fixtures' domain.

**Modules in this context:**

- `tests/data`

**Capabilities (1):**

- **data** — Holds static JSON test fixtures used by the test suite to validate workflow, journey, and payload processing logic. Fixtures cover a range of scenarios including journey creation, collect-to-cash phases, proposal workflows, medical device development lifecycles, mainframe migration steps, and agent-matching payloads. This module is isolated in the dependency graph and functions purely as test data.

## `workflow/plan orchestration templating`

Modules participating in the 'workflow/plan orchestration templating' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/templates`

**Capabilities (1):**

- **templates** — Provides predefined plan template generators that produce standardized plan structures with sequential steps for common workflows such as data processing. Each template includes proper schema fields (IDs, metadata, timestamps) ready to be consumed by plan execution or orchestration logic. Currently isolated in the dependency graph, indicating it is either a utility awaiting integration or invoked dynamically.
