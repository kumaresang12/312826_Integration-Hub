# Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution Documentation

_Source: `https://github.com/Accenture-NEU/312826_Integration-Hub.git`
 @ `0fddd9bd52c2`
_

## Overview
**Purpose.** The Reinvention AI Integration Hub is a multi-tenant, FastAPI-based platform that exposes OpenAI-compatible chat completion endpoints and orchestrates AI-driven 'journeys' — multi-step, agentic workflows that combine LLM reasoning, MCP tool invocation, agent-to-agent (A2A) delegation, and human-in-the-loop approvals. Its runtime is composed of two main deployables rooted in `src/reinvention_ai_integration_hub` (the API/hub composition root wiring routers, services, agent matching, auth, and LiteLLM gateway) and `src/execution_service` (a Temporal-backed durable workflow engine with `JourneyStoreWorkflow`, `JourneyExecutionWorkflow`, and `PlanningWorkflow` executing plans over per-tenant task queues). Around this core sits a rich ecosystem of infrastructure and R&D artifacts: Alembic migrations plus per-tenant JSON seed data, Kubernetes/Kustomize and Docker Compose deployments, a reusable Kafka event-publishing library (`event-library`), a `skills` prompt catalog, Bruno API collections, and a large body of spikes (HUB-001 Temporal cluster, HUB-002 MCP server, HUB-003 journey manifest compiler, HUB-004 Kafka backbone, HUB-006 connector security shim, SHARED-001 multi-region residency, SHARED-002 local dev stack). The dependency graph is extremely sparse (109 nodes, 9 edges, acyclic) — the only recurring hub is `config` (fan-in 6), which supplies tenant/model/marketplace configuration to spike modules and LiteLLM tests, and `tests` (fan-in 3), which provides fixtures reused by HUB-003, HUB-006, and SHARED-001 spikes. Almost every application and spike module is graph-isolated, indicating they are wired via runtime composition, dynamic imports, or deployed as independent services rather than through static Python imports.

**Architecture style.** modular monolith of independently-deployable services surrounded by a large exploratory spike portfolio — the two production services (`reinvention_ai_integration_hub` API and `execution_service` Temporal orchestrator) communicate over HTTP/Temporal rather than in-process, while `spikes/*` and infrastructure modules (k8s, migrations, event-library) form loosely-coupled satellites; shape is best described as a service-oriented platform with a spike/prototype sandbox
**Primary domain.** Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution

**Key capabilities:**
- OpenAI-compatible chat completion API with streaming, semantic Redis caching, and multi-tenant model routing via a LiteLLM gateway
- Agentic journey building: LLM-driven planning, agent matching (hybrid and single-shot), and MCP tool-chain execution
- Durable workflow execution on Temporal with per-tenant task queues, DAG-based step orchestration, and human-in-the-loop approval gates
- Agent registry and A2A protocol support for discovering, registering, and delegating tasks to remote agents
- Multi-tenant configuration and data residency (LiteLLM proxies, MCP servers, model allowlists, regional routing)
- Kafka-based control-team event emission and observability with trace/JWT context propagation
- Marketplace connector integration with OAuth/JWT auth, policy enforcement, PII filtering, and audit trails
- Infrastructure automation: Alembic migrations with per-tenant seed data, Docker Compose local stack, Kubernetes/Kustomize deployment, and GitHub Actions CI/CD

> _Evidence_: `.env.example:1`, `.github/instructions/coding.instructions.md:1`, `.github/workflows/integrationhub.yml:1` (confidence 0.80)

## Business Capabilities
### Context: `agent registry / ai agent orchestration platform seed data`
- **demo02** — Provides static seed data (JSON) for initializing agent records in the demo02 demo/test environment. Each entry describes an agent's identity, capabilities, runtime configuration, skills, supported I/O modes, integration endpoints, and lifecycle metadata used to bootstrap or reset the system state. This module is isolated with no code-level dependencies and is presumably consumed by a migration or seeding script at runtime rather than through code imports.

### Context: `agent registry / configuration management for an ai agent execution platform`
- **repositories** — Provides a repository layer for agent registry persistence within the execution service, exposing CRUD operations and queries over agent configurations. Supports a dual-mode backend that switches between PostgreSQL (via `tenantconfig.database`) and a JSON file-based mock store depending on environment configuration. Currently isolated in the module graph, so it is not yet wired into other modules but is intended to be consumed by execution-service components needing agent registry access.

### Context: `agent-to-agent (a2a) protocol integration and multi-agent task delegation/discovery`
- **a2a** — This module implements the Agent-to-Agent (A2A) protocol infrastructure for discovering, matching, and delegating tasks to remote agents. It exposes a `DiscoveryService` (via `AgentCardService`) for publishing A2A-compliant agent cards and matching agents by skills/capabilities, an `A2AClientAgent` for delegating tasks and tracking their lifecycle over HTTP, and an `A2ASDKAdapter` for bidirectional conversion between the project's custom `a2a_protocol` models and the official `a2a-sdk` types. The graph indicates it is currently isolated (no fan-in/fan-out), suggesting it is a self-contained integration surface intended to be consumed by higher-level orchestration layers or exposed via FastAPI endpoints.
  - Routes: `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills`

### Context: `agentic ai orchestration / llm tool-use integration hub (mcp + a2a protocols)`
- **Implements the core agentic orchestration engine of the AI integration hub** — Implements the core agentic orchestration engine of the AI integration hub. Runs multi-turn LLM conversation loops (`AgenticOrchestrator`) that discover tools, sanitize messages, and route chat completions through an MCP (Model Context Protocol) backend via `MCPConnector`, execute tool calls through `MCPExecutor` and `ToolCallHandler` (including approval gating), and load prompt/skill content through `SkillsLoader`. Also provides adjacent capabilities for agent-to-agent JSON-RPC calls (`A2ACaller`), plan validation (`PlanValidator`), workflow state transitions (`WorkflowStateMachine`), and SSE-based planning lifecycle events (`AgentActivityEmitter`). The module is currently isolated in the dependency graph (no fan-in/fan-out recorded), but internally its submodules compose together to form the runtime backbone that higher-level API/service layers would consume.

### Context: `ai agent orchestration / streaming llm integration and journey execution infrastructure`
- **helpers** — Provides shared helper utilities for the reinvention AI integration hub, including SSE stream response formatting and enrichment (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), fluent metadata construction (`MetadataBuilder`), Claude Agent Skill loading with front-matter parsing and hot-reload (`ClaudeSkillLoader`), stateless journey context extraction from conversation history (`JourneyContextTracker`), and a standalone script for populating marketplace metadata for agents in the database (`MarketplaceInfoPopulator`). These helpers form the reusable formatting, metadata, event, and skill-loading substrate consumed across the hub's streaming and journey execution flows.

### Context: `ai agent orchestration / workflow (journey) building and execution`
- **jounery builder service** — Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definitions for interacting with the service's REST endpoints. The collection covers agent lifecycle management (register, get, list, update status, delete), AI-powered workflow generation via streaming and non-streaming chat completions, workflow execution streaming, model listing, and health checks. This module is isolated in the dependency graph, serving as a standalone developer/QA tooling artifact for manually testing and documenting the Journey Builder service API.

### Context: `ai agent orchestration and workflow-to-agent assignment`
- **agent_matching** — Provides agent matching capabilities that assign the most suitable agents to workflow steps. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and offers two matching strategies: a two-stage `HybridAgentMatcher` that combines LLM-based skill inference with A2A capability matching, and a `SingleShotAgentMatcher` that sends the full agent catalogue and all steps to an LLM in a single call for simultaneous skill inference and ranking with fallback and dependency resolution. Depends on the A2A client, MCP connector, agent registry models/services, tenant configuration, and prompt templates for skill inference and agent ranking.

### Context: `ai agent workflow orchestration / journey execution`
- **executor** — This module implements the Journey Executor, a sequential execution engine responsible for running agent-matched journey plans in the execution service. It normalizes agent-matching payloads into ordered executable plans, resolves step dependencies, and executes each step through a three-tier strategy (MCP tool chains, direct agent API calls, or LLM fallback). It manages authentication for agent/marketplace calls (JWT, OAuth2, API keys, token exchange), detects and handles Human-in-the-Loop (HITL) scenarios with checkpoint rehydration for Temporal workflow resumption, matches workflow steps to MCP tools both statically and via LLM-driven semantic matching, and streams real-time execution progress as Server-Sent Events (SSE) to clients. The graph indicates it is isolated (no recorded fan-in/fan-out at the module boundary), suggesting it is accessed via lazy imports from higher-level workflow entry points not captured in the dependency graph.

### Context: `ai integration hub / workflow orchestration platform providing chat completion apis and journey/integration automation`
- **.** — Root module of the Reinvention AI Integration Hub (Journey Builder API) — a Python/FastAPI application providing chat completion and workflow orchestration capabilities backed by Temporal, PostgreSQL, Redis, and AWS services. This directory contains top-level bootstrapping and operational artifacts: entry point scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch Uvicorn servers, container/deployment configuration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), Python packaging (`pyproject.toml`, `requirements.txt`), database migration configuration (`alembic.ini`), API contract (`openapi.yaml`), Nx monorepo integration (`project.json`), environment templating (`.env.example`), a browser-based test harness (`test-chat.html`), and repository governance files (`README.md`, `CODEOWNERS`, `.gitignore`). It composes and launches the runtime for underlying application packages such as `reinvention_ai_integration_hub` and `execution_service`.

### Context: `ai workflow orchestration / mcp tool execution`
- **executor** — Provides tool-matching logic that maps multi-step LLM-generated workflow plans to concrete MCP (Model Context Protocol) tool invocations. Exposes both a hardcoded matcher tailored for market-research demo scenarios and a dynamic LLM-driven matcher for general workflows, serving as the execution-planning layer that bridges high-level plans and callable MCP tools. The module is currently isolated in the dependency graph with no known internal consumers or dependents.

### Context: `ai/llm integration and orchestration platform (multi-tenant ai service hub)`
- **reinvention_ai_integration_hub** — Serves as the top-level package and FastAPI application entry point for the Reinvention AI Integration Hub. It bootstraps the web server (`app.py`), configures CORS middleware, mounts routers for chat, evaluation, health, models, and agents, runs Alembic database migrations at startup, initializes downstream services (execution service, agent registry, Redis LLM cache), and installs global exception handlers. This module is the composition root that wires routers, services, and tenant database configuration together for the integration hub.

### Context: `ai/llm integration platform — multi-tenant api gateway for chat completions, agent registry, and model orchestration`
- **routers** — Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing endpoints for chat completions (standard, streaming, and journey reconnection with Redis-backed semantic caching), agent registry CRUD and status management, model listing (via tenant allowlist or LiteLLM proxy), evaluation result retrieval, and health/service-info checks. Acts as the entry-point web layer that authenticates tenants and delegates to underlying services (agent_registry_service, journey_builder_service, redis_llm_cache_service, evaluation_service, manifest_transformer) and repositories (tenant_config_repository).
  - Routes: `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`

### Context: `ai/llm proxy infrastructure and multi-provider model gateway configuration`
- **Provides the LiteLLM proxy server bootstrap for the integration hub** — Provides the LiteLLM proxy server bootstrap for the integration hub. It manages dependency installation, loads environment variables, and launches a LiteLLM proxy process configured via `config.yaml`, which enumerates model routes and credentials across multiple AI providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The module is currently isolated in the dependency graph — no other modules import from it — indicating it is used as a standalone entrypoint/script rather than a library.

### Context: `api gateway / governance layer for external connector integrations (residency, policy, audit compliance)`
- **gateway** — Implements the connector gateway package for the HUB-006 spike, exposing a `ConnectorGateway` that coordinates connector invocations with governance controls — residency verification, OPA policy enforcement, authentication shim preparation, audit trail emission, and response filtering. The package `__init__` re-exports the gateway module as the public entry point. Per the graph block, this module is currently isolated (no tracked fan-in or fan-out), suggesting it is a standalone spike prototype not yet wired into the broader system.

### Context: `authorization / access control policy configuration`
- **opa** — Provides the Open Policy Agent (OPA) authorization policy configuration for a local development environment. The `policy.rego` file defines an `allow` rule that unconditionally permits all requests, serving as a permissive baseline policy for spike/development scenarios where real authorization enforcement is not required. This module is isolated with no inter-module dependencies.

### Context: `authorization / policy enforcement for multi-tenant systems`
- **policy** — Provides an authorization policy engine module implementing deny-by-default access control via an OPA (Open Policy Agent) style evaluator. It exposes policy decision primitives for validating tenant operations against connector access, operations, regions, and data classifications. The module is currently isolated in the dependency graph with no internal consumers or dependencies.

### Context: `backend application configuration for an integration hub (mcp/kafka-based service)`
- **core** — Provides core application configuration infrastructure for the HUB-001 backend spike, exposing a `Settings` class that loads environment-driven parameters such as backend URLs, MCP endpoints, and Kafka connection details. Marked as isolated in the dependency graph, this module currently has no internal collaborators, but is structured to serve as a shared configuration source for other backend components.

### Context: `backend application package (spike prototype)`
- **Marks the `app` directory as a Python package for the HUB-001 backend spike** — Marks the `app` directory as a Python package for the HUB-001 backend spike. Currently empty with no initialization logic or exports; serves purely as a namespace anchor for submodules within the backend application.

### Context: `connector configuration management (integration hub / api connectors)`
- **config** — Provides centralized configuration management for connector settings within the HUB-006 spike, loading connector-specific configuration (authentication strategies, filtering rules, rate limits, JWKS settings) from JSON files and exposing a queryable interface via `ConfigManager`. The package `__init__` re-exports `config_manager` as the module's public entry point. This module is isolated in the current dependency graph with no known internal collaborators.

### Context: `control tower / event-driven manifest processing (logistics or supply-chain hub messaging)`
- **tests** — Provides integration tests for the HUB-004 spike's Kafka messaging layer, exercising the `kafka_producer` and `control_tower_consumer` components to verify end-to-end event production and consumption, correlation ID propagation, and latency requirements for manifest events. This module is isolated (no fan-in/fan-out in the graph) and functions as a standalone test suite for the spike.

### Context: `customer journey / event-driven messaging configuration fixtures`
- **configs** — Holds sample configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file that models a journey request payload (tenant identifier, action type, and message/timestamp fields) usable for manual testing or as a reference request shape. The module is isolated in the dependency graph, indicating it is consumed externally (e.g., via CLI invocation or manual loading) rather than imported by other Python modules.

### Context: `database migration / environment seed data for a multi-tenant ai agent platform`
- **uat01** — Provides environment-specific seed data (JSON fixtures) for the UAT01 deployment, used by database migrations to bootstrap tenant configurations and agent registrations. Contains `agents.json` defining agent metadata, capabilities, runtime settings, and status, alongside `tenant_configs.json` specifying tenant-level LiteLLM proxy settings, caching, MCP integration, agent orchestration flags, and allowed models. This module is isolated (no code dependencies) and serves as static input data consumed by migration scripts.

### Context: `database migration tooling / devops`
- **scripts** — Provides operational/maintenance scripts for the project, currently a standalone utility that verifies whether the database's Alembic migration state matches the latest head revision. It is isolated from the rest of the codebase (no fan-in or fan-out) and is intended to be run directly as a CLI check, likely in CI or deployment pipelines.

### Context: `database provisioning / infrastructure setup for a multi-tenant integration hub`
- **db_configration** — Provides the database initialization layer for the Integration Hub, defining the PostgreSQL schema (tenant configurations and agent registry) and a standalone setup utility that bootstraps the database from a DATABASE_URL, applies schema.sql, and optionally seeds sample data from JSON. Operates as an isolated module with no in-repo dependencies, intended to be run as a one-time provisioning step.

### Context: `database schema migration / devops tooling`
- **migrations** — Provides the Alembic database migration infrastructure for the project, including the environment configuration (`env.py`) that supports both offline SQL generation and online migration application, a Mako template for scaffolding new migration scripts, and documentation for migration workflows. It bootstraps Alembic against the application's database configuration to manage schema changes and seed data across environments. This module is isolated in the dependency graph and operates as a standalone tooling layer invoked via the Alembic CLI.

### Context: `database schema migrations and seed data management for a multi-tenant integration hub (tenant configuration and agent registry)`
- **versions** — Contains Alembic database migration scripts for the Integration Hub, defining the schema evolution and data seeding for core tables `ih_tenant_configs` and `agent_registry`. The baseline migration (`0001`) creates the foundational tables, followed by data seeding (`0002`) from JSON seed files with environment variable resolution, and subsequent revision scripts that incrementally update tenant configuration values (Redis URLs, semantic rerank/embedding models, semantic cache tuning parameters like `distance_threshold`, `debug_top_k`, `rerank_top_k`) and agent registry entries (input/output schemas for `codebuilder-009`, `deployer-010`, and the reverse engineering agent, along with HTTP timeout and enabled status). Each migration provides both `upgrade` and `downgrade` paths. The module is isolated in the dependency graph, invoked externally by the Alembic CLI rather than imported by application code.

### Context: `database seeding / demo environment provisioning for a multi-agent system`
- **demo01** — Provides static seed data for bootstrapping the demo01 demonstration environment, specifically defining two preconfigured agent records — an orchestrator agent (`orchestrator-001`) and an architect agent (`architect-002`) — along with their runtime settings, capabilities, and skills. This module is isolated in the dependency graph and functions as a data fixture consumed by the migration/seeding infrastructure at initialization time.

### Context: `developer tooling / ai assistant configuration`
- **instructions** — Provides AI assistant coding instructions for the repository, specifying behavioral guidelines such as avoiding unsolicited documentation generation and requiring clarification over assumption when requirements are ambiguous. This module is isolated with no code-level dependencies and serves as configuration/guidance metadata consumed by AI tooling (e.g., GitHub Copilot).

### Context: `developer tooling / local development infrastructure`
- **SHARED-002** — Provides a self-contained local development environment spike (SHARED-002/SHARED-004) that stands up the full application stack via Docker Compose, including the `hub` and `memory` application services alongside supporting infrastructure (`postgres`, `redis`, `kafka`, `temporal`, `temporal-ui`, `vector-store`, `opa`, `keycloak`). Documented via README to enable developers to run the entire system locally with hot reload. This is an isolated module with no code-level dependencies on or from other modules in the graph.

### Context: `developer tooling / local environment bootstrap`
- **scripts** — Provides cross-platform convenience scripts (PowerShell and Bash variants) to launch the local development environment for the SHARED-002 spike by invoking `docker compose` from the project root. This module is an isolated tooling helper with no code-level dependencies on other modules in the repository.

### Context: `developer/qa documentation for the integration hub platform`
- **docs** — Houses human-readable and diagrammatic documentation for the Integration Hub system, covering overall architecture (tech stack, data flow, sequence diagrams), the Marketplace agent authentication/authorization flow (OAuth OBO with Keycloak and secret retrieval from the Marketplace GraphQL API), QA handover notes for the Reverse Engineering flow feature, and a DrawIO diagram visualizing frontend, orchestration, and processing components. This module is isolated in the dependency graph — it contains no code and is not imported by other modules; it exists purely as reference material for developers and QA.

### Context: `devops / ci-cd pipeline automation`
- **workflows** — Defines the GitHub Actions CI/CD pipeline for the Integration Hub application, orchestrating Docker image builds, tests, AWS ECR image pushes, and EKS deployments by delegating to a reusable `py-k8s-build-deploy.yml` workflow hosted in the `Accenture-NEU/312826_ci-cd` repository. This module is isolated within the code dependency graph (it is configuration, not code) and serves as the operational entry point that ties the repository's build/deploy lifecycle to shared organizational CI infrastructure and AWS cloud targets.

### Context: `devops / kubernetes deployment infrastructure for an ai integration hub service`
- **k8s** — Provides the Kubernetes deployment manifests for the integration-hub application, assembled via Kustomize. It defines the full runtime topology: an isolated `integration-hub` Namespace, a `ServiceAccount` for pod identity, a `ConfigMap` (`integration-hub-config`) holding non-sensitive environment settings (Python, skills, models, auth, document API, Keycloak, executor, agentic mode, Redis, LiteLLM), a `Secret` (`integration-hub-secrets`) for DB connection strings, auth secrets, and API keys, a 4-replica `Deployment` running `reinvention-ai/integration-hub:latest` with resource limits and scheduling rules, a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, and an NGINX `Ingress` routing `/riai/integration-hub` to the service. The `kustomization.yml` stitches these together with common labels. This module is isolated in the code graph — it is infrastructure configuration consumed by the Kubernetes cluster / CI-CD pipeline rather than by other source modules.

### Context: `devops agent registry / seed data for a multi-tenant agent orchestration platform`
- **devops11** — Provides seed data for the devops11 environment, specifically a JSON fixture describing agent configurations (identity, provider, protocol, skills, runtime, and lifecycle status) used to bootstrap agent records for a tenant. This module is isolated in the dependency graph and functions purely as a static data source consumed by migration/seeding tooling.

### Context: `durable workflow orchestration for journey execution (temporal-based)`
- **core** — Provides the core Temporal integration layer for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey lifecycle state (planning, execution, step results, HITL), a `ExecutionServiceTemporalClient` wrapper that orchestrates journey and execution workflows (create/update/cancel, signals, queries, plan approval, state sync), and an `ExecutionServiceWorker` that spawns and manages Temporal workers on journey-store and per-tenant execution task queues. The package uses lazy `__getattr__` imports to keep the Temporal workflow sandbox import footprint minimal and deterministic. It appears isolated in the current graph but internally composes `execution_service.executor` components (normalizer, workflow, caller_token_store) and the shared `services.temporal_service.client`.

### Context: `enterprise ai assistant prompt engineering for transformation journey planning, itsm automation, and knowledge-base q&a`
- **skills** — This module is a catalog of markdown-based system prompts and skill definitions that configure the behavior of various AI assistant modes and journey builders. It contains prompt specifications for distinct operational modes — ASK MODE for constrained Q&A over enterprise knowledge bases (`ask_mode.md`), ITSM engineering workflows for ServiceNow ticket resolution (`itsm_engineering.md`), and multiple journey builder variants (`journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`) for enterprise transformation planning. It also provides skill catalogs and rulebooks (`skills.md`, `nond_skills.md`, `ump_skills.md`) defining phase naming conventions, tool execution patterns, and the shared `EXECUTION_PAYLOAD` JSON contract, plus a `planning_orchestrator.md` documenting SSE event protocols for agent activity lifecycle. As an isolated module in the dependency graph, these files are consumed externally (likely loaded at runtime as prompts) rather than importing or being imported by other code modules.

### Context: `enterprise ai workflow automation and orchestration (agentic journey building with rag, planning, and execution)`
- **services** — This module is the service layer of the reinvention AI integration hub, orchestrating business logic for AI-driven workflow journey building, planning, and execution. It provides services for agent registry management with caching, RAG-based document retrieval and context building from Enterprise Memory, LLM-based conversation intent detection, summarization, and subskill classification, workflow plan parsing with agent matching, journey lifecycle orchestration via state machines, HTTP communication with the Execution Service, evaluation of journey faithfulness via LLM-as-judge, Redis-backed exact and semantic LLM response caching, transformation of marketplace manifests into internal agent registry entries, and extraction of structured form metadata from LLM outputs. The `JourneyBuilderService` acts as the central orchestrator, composing the other services with core (orchestrators, state machines, MCP connectors), repositories, models, and helpers to drive end-to-end workflow creation and streaming execution.

### Context: `enterprise saas integration / connector hub (crm, itsm, customer support)`
- **connectors** — Provides mock enterprise SaaS connector implementations (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, simulating third-party API operations such as CRM queries, ITSM incident/change management, and support ticket handling. Each connector performs token-based authentication and emits audit events via a shared `audit` module, serving as scaffolding for POC/testing without hitting real external systems. The module is currently isolated in the dependency graph, indicating it stands alone as a spike prototype.

### Context: `enterprise security / integration hub testing (identity federation, policy-driven data governance, and saas connectors like salesforce, servicenow, zendesk)`
- **tests** — Provides the integration and unit test suite for the HUB-006 security spike, validating end-to-end behavior across the hub, gateway, vault, policy, audit, and shim components. Tests cover token exchange, policy enforcement, response/PII filtering, audit trail emission, data residency, threat validation (SQL injection, XSS, path traversal, rate limiting), and connector-specific flows for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, indicating it is a leaf test package that exercises the spike's runtime modules without being imported by them.

### Context: `event streaming / kafka messaging infrastructure`
- **event-library** — Packages a reusable Kafka producer library (`reinvention-ai-kafka`) intended to be consumed by other Reinvention AI modules. This directory contains only packaging metadata (`pyproject.toml` using hatchling) and documentation (`README.md`) describing installation, usage, environment configuration, and package structure. It is isolated in the current dependency graph, indicating it is distributed as a standalone package rather than imported directly from sibling modules in this repository.

### Context: `event streaming / manifest event publishing (journey and step lifecycle events)`
- **producer** — Provides a Kafka producer for publishing manifest events (journey and step events) to a Kafka topic with Avro serialization backed by a schema registry. Handles schema loading, tenant/journey/step-based partitioning, and payload normalization. This module appears to be an isolated spike (no fan-in/fan-out in the graph), likely serving as a proof-of-concept for HUB-004.

### Context: `event streaming / messaging infrastructure spike for manifest event backbone`
- **HUB-004** — Isolated spike (HUB-004) that validates Apache Kafka as the event backbone for the manifest event system. It provides a self-contained local development environment via `docker-compose-kafka.yaml` (Zookeeper, Kafka broker, Schema Registry, Kafka UI), centralized connection settings in `KafkaConfig`, topic design documentation establishing `skyhigh.manifest.events.v1` as the single active topic, and experiments around correlation ID propagation and Avro schema registry integration for event versioning.

### Context: `event-driven messaging / kafka consumer for a control tower manifest event pipeline (spike prototype)`
- **consumer** — Provides a Kafka-based Control Tower consumer for the HUB-004 spike that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), functioning as a standalone spike artifact.

### Context: `event-driven messaging / kafka event publishing infrastructure`
- **event_library** — Provides a self-contained event publishing library that abstracts Kafka producer interactions behind a CloudEvents-compliant envelope. It offers a high-level `send_event` helper that validates payloads, constructs event envelopes (enriching them with JWT-derived context and OpenTelemetry trace propagation), and asynchronously publishes messages to Kafka topics derived from event type names. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone reusable library intended for consumption by external services.

### Context: `event-driven messaging / observability testing`
- **tests** — Provides unit tests for the event-library's event publishing functionality, verifying `send_event` behavior including JWT enrichment, trace ID propagation, event context management, and validation of required event fields. This is an isolated test module with no inter-module dependencies in the project graph.

### Context: `execution service — cross-cutting request validation and observability (tracing/caller headers)`
- **utils** — Provides shared utility helpers for the execution service, primarily HTTP header validation for tracing and caller identification. Exposes validators that enforce UUID formats for `trace_id`/`transaction_id` and alphanumeric format for `product_caller`, raising `HTTPException` on invalid input. Currently isolated in the module dependency graph (no fan-in or fan-out), suggesting it is either unused or consumed dynamically.
  - Routes: `GET /example`

### Context: `identity and access management (authentication/authorization) for an ai integration hub`
- **auth** — Provides authentication and authorization infrastructure for the integration hub, centered on Keycloak-based JWT validation. It exposes a FastAPI dependency (`get_token_claims`) that validates Bearer tokens, extracts verified claims into a `TokenClaims` dataclass, and seeds request-scoped event context, with an optional bypass when Keycloak is disabled. The `keycloak` submodule handles low-level concerns: JWT signature verification against JWKS, OAuth 2.0 Token Exchange (RFC 8693) for acting on behalf of users, and permission checks via role inspection or Keycloak's Decision API. This module is currently isolated in the dependency graph but is designed to be consumed by FastAPI route handlers throughout the hub.

### Context: `infrastructure / workflow orchestration deployment (temporal on kubernetes)`
- **helm** — Provides Helm chart configuration values for deploying a Temporal server with Cassandra persistence in a local development spike environment (HUB-001), including UI, schema setup jobs, and multi-tenant namespace configuration. This module is an isolated deployment/infrastructure artifact with no code-level dependencies on other modules in the repository.

### Context: `integration hub / connector platform for third-party saas systems (salesforce, servicenow, zendesk)`
- **HUB-006** — Provides the top-level scaffolding and deployment configuration for the HUB-006 Integration Hub spike, including Docker containerization (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`), version control hygiene (`.gitignore`), architectural documentation (`sequencediagram.md`, `shim.drawio`), and a consolidated test runner (`run_tests.py`) that orchestrates connector test suites for Salesforce, ServiceNow, and Zendesk by composing test cases from the `tests` module and exporting audit events.

### Context: `journey manifest schema definition and compilation (workflow/journey orchestration tooling)`
- **HUB-003** — Spike/POC directory for HUB-003 that prototypes a Journey Manifest Schema & Compilation system, including JSON schema validation and manifest compilation logic. Provides a top-level test runner (`run_tests.py`) that aggregates validation, compilation, and negative-case test suites from the `tests` module, along with documentation and dependency specifications for the proof-of-concept.

### Context: `journey orchestration / api performance benchmarking spike`
- **rest-api** — Implements a standalone spike REST API server (HUB-002) built with FastAPI for compiling and executing journey definitions, exposing endpoints for journey compilation, asynchronous execution with status tracking, and health checks. Its purpose is to benchmark REST API latency against an MCP server implementation for comparison. The module is isolated with no intra-project dependencies, relying only on external libraries (FastAPI, Uvicorn, Pydantic) and local `schemas`/`session_manager` helpers.
  - Routes: `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run`

### Context: `journey orchestration / workflow execution via mcp (model context protocol) tooling`
- **mcp-server** — Implements a standalone MCP (Model Context Protocol) server spike for journey compilation, execution, and status monitoring. It exposes `journey_compile`, `journey_run`, and `journey_status` tool endpoints via FastMCP, backed by a thread-safe `SessionManager` that tracks journey definitions and run state in-memory, with Pydantic schemas validating journey structures and progress notifications. Packaged with a Dockerfile and requirements.txt for containerized deployment. The graph indicates this module is isolated — it is a self-contained spike (HUB-002) with no in-repo consumers or dependencies.

### Context: `journey orchestration hub in a microservices architecture (shared-002 spike)`
- **hub** — Provides the `hub` microservice — a FastAPI application exposing a POST endpoint that receives `JourneyRequest` payloads and orchestrates journeys by forwarding data via `httpx` to a downstream memory service. Packaged as a container via a `Dockerfile` (Python 3.12-slim, uvicorn on port 8080 with hot reload). The dependency graph shows this module as isolated with no in-repo fan-in or fan-out, so it interacts with peer services only over HTTP at runtime.
  - Routes: `GET /health`, `POST /journey`

### Context: `kafka/event-streaming infrastructure provisioning for a manifest-events pipeline`
- **scripts** — Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike: creating the `skyhigh.manifest.events.v1` topic with the desired partition and retention configuration, and registering the corresponding Avro schema (`manifest_event.avsc`) with the Confluent Schema Registry under the `-value` subject. This module is isolated in the dependency graph and serves as a one-shot setup utility for the spike environment.

### Context: `llm gateway / ai model proxy infrastructure (litellm multi-tenant proxy with mcp server configuration management)`
- **litellm_service** — Self-contained deployment module that packages and configures the LiteLLM proxy server as a multi-tenant LLM gateway. It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) of a LiteLLM proxy backed by PostgreSQL, along with a sidecar service that synchronizes MCP (Model Context Protocol) server definitions from a YAML config into the LiteLLM database using `sync_mcp_servers_to_db`. It also exposes a Python-side `Config` class for other application code to consume LiteLLM SDK and proxy connection settings (API keys, proxy URLs, timeouts), plus operational helpers like `healthcheck.py` and `entrypoint-sync.sh` for container lifecycle. The graph reports this module as isolated, so it currently has no in-repo importers or dependencies — it functions as a standalone deployable service with a configuration surface ready for future integration.

### Context: `llm inference / ai model integration`
- **client** — Provides the client-layer entry point for the LiteLLM service, exposing a unified `LiteLLMClient` that abstracts over SDK and Proxy connection modes (selected via `ConnectorType`) and routes completion, streaming, model listing, and health check operations to the appropriate underlying connector. The package `__init__` re-exports the client for convenient import. This module appears isolated in the dependency graph, suggesting it is a self-contained client facade intended to be consumed by higher-level LiteLLM service orchestration code not yet wired in.

### Context: `llm integration / ai service connectivity`
- **connectors** — Provides connector implementations for interacting with LiteLLM services through two distinct transport mechanisms: `ProxyConnector` for HTTP-based communication with a LiteLLM Proxy Server (handling completion requests, model listing, and health checks with authentication) and `SDKConnector` for direct in-process model inference via the LiteLLM SDK across multiple LLM providers (OpenAI, Anthropic, Cohere, etc.). Both connectors support streaming and non-streaming completion flows. The module is currently isolated in the dependency graph, exposing its connectors at the package level for other components to consume.

### Context: `llm integration test artifacts / qa evidence`
- **output** — Stores historical test output artifacts (JSON files) generated by the litellm_service test suite. These files capture results from various validation runs including SDK-vs-proxy connector performance comparisons, multi-model metric comparisons (bedrock-claude vs groq-llama), tenant-based model access restriction tests, and rate limiting/throttling tests. The directory serves purely as a persistence location for timestamped test evidence and is isolated in the dependency graph (no code imports from or into it).

### Context: `llm integration testing / observability for a multi-tenant ai gateway`
- **test** — Provides a suite of manual/integration test scripts for the LiteLLM service, exercising its client against real proxy and SDK endpoints. Tests cover SDK-vs-proxy performance comparison, multi-model routing across providers (AWS Bedrock, Groq), transcript summarization (streaming and batch), multi-tenant model access restrictions, and rate-limit/throttling enforcement. Each script loads configuration from environment (via `dotenv` and the sibling `config` module) and drives `LiteLLMClient` from the parent `litellm_service` package, emitting JSON reports of metrics like latency, token usage, and success rates.

### Context: `llm prompt templates for an ai agent integration hub`
- **prompts** — This module is intended to be the central registry of prompt templates used by the Reinvention AI Integration Hub, grouping prompts for tasks such as agent ranking, journey synthesis, skill inference, summarization, ask-mode intent detection, and evaluation. The package `__init__.py` re-exports submodules `agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization` for downstream consumption. In its current state, however, the submodules are placeholders with no implementations, and the module is graph-isolated (no fan-in or fan-out), meaning nothing yet imports from it and it depends on nothing.

### Context: `marketplace api testing / secrets retrieval tooling`
- **Marketplace API** — Provides a Bruno/Postman collection definition for the Marketplace API, exposing a GraphQL `fetchSecretDetails` query used to retrieve AWS Secrets Manager credentials (OAuth client configuration and API headers). This is an isolated tooling artifact intended for manual API exploration and testing rather than runtime code integration.

### Context: `mcp (model context protocol) server spike / developer tooling proof-of-concept`
- **HUB-002** — Contains the HUB-002 spike: a proof-of-concept 'Minimal Journey MCP Server' packaged for Docker-based orchestration. Provides build context configuration (`.dockerignore`), multi-container setup (`docker-compose.yml`) wiring together MCP server and client containers with networking, volumes, and environment variables, and documentation (`README.md`) covering validation results, features, setup, API endpoints, and architecture. This module is isolated in the dependency graph — it stands alone as an experimental spike rather than being consumed by or consuming other modules.

### Context: `mcp (model context protocol) tooling / journey orchestration client (spike prototype)`
- **mcp-client** — A standalone command-line MCP (Model Context Protocol) client spike that loads journey manifests from JSON files, compiles them via remote MCP tools using `fastmcp`, and streams real-time execution progress back to the user. Packaged as a Docker container based on Python 3.12, it runs `canvas.py` as its entry point and is isolated with no other modules in the workspace depending on it or depended upon by it.

### Context: `mcp server integration/performance testing for a journey orchestration hub (spike hub-002)`
- **tests** — Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, exercising journey workflow operations (compile, run, status) via a `fastmcp` client. Tests cover end-to-end journey execution, server connectivity checks, session management (persistence, concurrency, isolation, multiple runs), error handling, and latency benchmarking that compares MCP tool-call overhead against equivalent REST API calls using `httpx`. The module is isolated with no internal fan-in/fan-out, functioning as a standalone verification harness for the spike.

### Context: `multi-region data residency and compliance for multi-tenant systems`
- **SHARED-001** — Contains a technical spike (SHARED-001) exploring multi-region data residency patterns to ensure tenant data remains within designated geographic regions for compliance. Provides configuration loading via `config.py`, dependency specification, and a consolidated test runner (`run_all_tests.py`) that orchestrates region routing, data residency, global metadata, and end-to-end test suites from the `tests` module.

### Context: `multi-region tenant data residency and access control (data sovereignty / regional data isolation)`
- **api** — Provides the HTTP entry point for the SHARED-001 spike: a FastAPI application exposing REST endpoints for multi-region tenant data access, metadata lookup, regional tenant listing, and cross-region access testing. It orchestrates request handling by composing regional routing, region-specific data stores, access enforcement, and global metadata services, pulling runtime settings from `config`.
  - Routes: `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access`

### Context: `multi-region tenant data residency and request routing (compliance / geo-isolation)`
- **tests** — This module contains the test suite for the SHARED-001 spike, validating region-based tenant routing and data residency enforcement. It exercises four main areas: global metadata lookup (`test_global_metadata`), region routing of tenant requests (`test_region_routing`), data residency and cross-region access controls (`test_data_residency`), and end-to-end integration flows combining routing, enforcement, and metadata (`test_end_to_end`). The graph indicates this module is isolated in the dependency graph (likely because the tests import sibling spike code via `sys.path` manipulation rather than as a proper package), but at runtime it exercises the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components of the spike.

### Context: `multi-region tenant data storage / data residency`
- **regions** — Provides regional data store implementations for tenant data, with separate mock stores for EU, US, and Asia Pacific regions. Exposes a factory function (`get_region_store`) that maps region identifiers to their corresponding region store instances, enabling region-aware tenant data operations (store, retrieve, existence check, list). This module is currently isolated in the dependency graph.

### Context: `multi-tenant / multi-region metadata management (shared infrastructure)`
- **metadata** — Provides a global metadata store module for tenant configuration management across regions. It exposes centralized access to tenant-to-region mappings and related configuration, sourcing its initialization data from the `config` module's TENANT_REGION_MAPPING.

### Context: `multi-tenant ai agent integration and workflow orchestration persistence`
- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. Supports multiple storage backends including PostgreSQL (via SQLAlchemy and a database adapter factory) and mock JSON file storage for agents. Defines an abstract `WorkflowRepository` protocol with a concrete SQLAlchemy implementation, and exposes CRUD-style methods for querying agents by ID, tenant, type, provider, and tags, managing lifecycle activation, and creating/updating tenant configs. This module is currently isolated in the dependency graph but is designed as the persistence boundary between domain models and storage infrastructure.

### Context: `multi-tenant ai agent platform bootstrap / database seeding for development environments`
- **dev01** — Provides development-environment seed data (JSON fixtures) for the `dev01` tenant, supplying initial database records for agent registrations and tenant-level configuration. The `agents.json` file defines agent entities with their metadata, capabilities, skills, runtime settings, and protocol versions, while `tenant_configs.json` specifies tenant-scoped settings including LiteLLM proxy configuration, LLM caching with reranking, MCP server URLs and allowed tools, fallback/secondary agent behavior, agentic mode limits, and allowed models. This module is isolated in the dependency graph — it is pure static data consumed by migration/bootstrap tooling to initialize a dev environment.

### Context: `multi-tenant ai/llm integration hub configuration`
- **config** — Provides static JSON configuration and sample data used across the Integration Hub, including tenant configurations (LiteLLM proxy, caches, MCP servers, allowed models), sample agent definitions for the agent registry, per-model parameter compatibility rules for various LLM backends, context builder settings for retrieval strategies, and an example marketplace agent specification. These files serve as templates and reference configs consumed by services and spike prototypes such as `services/litellm_service/test`, `spikes/HUB-006/shim`, and the `spikes/SHARED-001` API, enforcement, metadata, and router modules for tenant setup, model routing, and testing.

### Context: `multi-tenant configuration management / tenant onboarding for an ai integration platform`
- **tenantconfig** — Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` interface for CRUD operations on tenant configs and offering multiple implementations: an AWS RDS PostgreSQL adapter (`AWSRDSPostgresAdapter`) backed by SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), and a JSON-file-based `MockConfigAdapter` for testing. A factory function (`get_database_adapter`) selects the appropriate implementation based on the `DATABASE_ADAPTER_TYPE` environment variable, enabling swap-in of storage backends without changing callers. The graph indicates this module is currently isolated (no tracked fan-in/out), suggesting it is consumed dynamically or via runtime configuration rather than static imports.

### Context: `multi-tenant data residency and regional compliance enforcement`
- **enforcement** — Enforces regional data residency and access control policies for tenants, validating that tenant operations occur within their designated region and blocking unauthorized cross-region data access. Composes configuration data from the `config` module and coordinates with region routing logic to apply geographic data boundary rules.

### Context: `multi-tenant memory/state storage microservice`
- **memory** — Provides a minimal containerized FastAPI microservice for storing tenant-scoped memory/action payloads in an in-memory store. Exposes a REST endpoint on port 8081 via uvicorn, packaged as a Docker image for isolated deployment. Currently operates as a standalone module with no inter-module dependencies within the codebase.
  - Routes: `GET /get/{tenant_id}`, `GET /health`, `POST /store`

### Context: `multi-tenant request routing / regional infrastructure`
- **router** — Provides region-based routing logic for multi-tenant requests, mapping tenant IDs to regional endpoints and validating region identifiers. Depends on the `config` module (per the graph's fan_out) to obtain tenant-to-region mappings and regional configuration. Currently has no fan-in consumers within the analyzed graph, suggesting it is an entry-point or standalone spike component.

### Context: `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`
- **k8s** — Provides Kubernetes deployment manifests for tenant-scoped Temporal worker services in the HUB-001 spike. Defines three parallel Deployment resources (`acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker`) that run Temporal workers, each bound to tenant-specific task queues and MCP service endpoints across isolated namespaces. This module is isolated in the dependency graph and consumed at deploy time by cluster tooling rather than by other code modules.

### Context: `observability and tracing utilities for an ai integration/orchestration platform`
- **utils** — Provides cross-cutting utility helpers for the Integration Hub, primarily (1) a Kafka-backed control team event emitter that captures tracing context (trace IDs, JWT bearer tokens, session identifiers) from HTTP requests or event payloads and publishes structured lifecycle events for journeys, streams, and step executions, and (2) HTTP header validation/sanitization for tracing fields like `trace_id`, `transaction_id`, and `product_caller`. Also includes documentation (`CT_Events_README.md`) describing the event bridge schemas. The graph reports this module as isolated, indicating it is likely imported dynamically or intended as a shared utility layer not yet reflected in static import edges.
  - Routes: `GET /example`

### Context: `security / authentication middleware for a connector hub`
- **shim** — Implements a security shim that sits between the hub and external connectors, mediating authentication, request validation, and response sanitization. It generates tokens for multiple auth strategies (OAuth, API keys, JWT), filters PII from responses using configurable patterns, and performs defense-in-depth threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking) with threat scoring. All security boundary crossings emit audit events. It composes configuration from the `config` module while integrating internal helpers for vault access, auditing, and threat validation.

### Context: `security auditing / compliance logging for integration hub`
- **audit** — Provides a centralized audit logging subsystem for the HUB-006 spike, responsible for capturing, storing, and reporting security boundary events across the Integration Hub for regulatory compliance and threat tracking. The package exposes its functionality via `audit_service`, offering event type classification and a service interface to record auditable actions. It is currently isolated in the module graph, indicating it is a self-contained utility not yet wired into other modules.

### Context: `service dependency / build configuration`
- **services** — Declares Python runtime dependencies for the FastAPI-based services in the SHARED-002 spike, pinning versions of `fastapi`, `uvicorn`, `httpx`, and `pydantic` needed to run and develop the service layer. This module is isolated in the dependency graph (no internal fan-in or fan-out) and functions purely as a package manifest.

### Context: `spike experimentation artifacts / compiled workflow outputs (hitl and branching flows)`
- **compiled_outputs** — Stores compiled JSON output artifacts produced by the HUB-003 spike, including a branching flow definition (`branching_compiled.json`), a general compiled output (`compiled.json`), and a Human-In-The-Loop compiled result (`compiled_hitl.json`). This module is isolated with no code dependencies — it serves purely as a data/artifact directory holding serialized results from spike experimentation.

### Context: `temporal workflow orchestration / journey execution backend`
- **backend** — Provides the backend deployment and operational tooling for a Temporal-based workflow execution system. Packages the Temporal worker as a Docker container (`Dockerfile`), and offers CLI utilities to monitor workflow state (`check_workflows.py`) and to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`). This module appears isolated in the dependency graph, functioning as a standalone entry-point layer that connects to a Temporal server and invokes workflows defined elsewhere in the application.

### Context: `temporal workflow orchestration cluster deployment and tenant namespace isolation (infrastructure spike)`
- **HUB-001** — Isolated spike (HUB-001) that validates Temporal's viability as the durable workflow engine for the platform, focusing on cluster deployment and multi-tenancy. It bundles a `docker-compose-temporal.yaml` local stack (Temporal server, admin-tools, UI, PostgreSQL, and three tenant workers), a PowerShell script `register-namespaces.ps1` for provisioning per-tenant namespaces via `tctl`/`kubectl`, and documentation (`README.md`, `IMPLEMENTATION_VERIFICATION.md`) covering deployment, verification steps, and acceptance-criteria evidence. It is a standalone module with no code fan-in/fan-out — its outputs are deployment artifacts and verified patterns to be adopted elsewhere.

### Context: `test fixtures for a data-processing journey/workflow engine spike`
- **inputs** — Provides example journey configuration JSON files used as input fixtures for the HUB-002 spike. Contains a correct multi-step data processing journey (initialize, load, transform, validate, save) and a variant with an intentional failure at step 2 to exercise error-handling paths. The module is isolated in the dependency graph and functions purely as static test/reference data.

### Context: `test fixtures for llm-based transcript analysis (meeting notes, customer service call handling)`
- **data** — Holds static text fixtures (sample meeting and banking call transcripts) used as input data for tests of the LiteLLM service's transcript processing and analysis features. This module is isolated in the dependency graph and contains no code, only test data consumed by sibling test files.

### Context: `testing and qa for an ai agent integration/orchestration hub (chat completions, agent registry, workflow matching, itsm/servicenow integration)`
- **tests** — Provides the automated test suite for the `reinvention_ai_integration_hub` project, covering unit and integration tests across chat completion endpoints (streaming, caching, Bedrock model support), agent registry operations, workflow matching, routing/intent classification, marketplace authentication, ServiceNow client integration, Redis-based LLM caching, control team event emission, and the core integration engine. It also exposes a standalone FastAPI `agent_registry_app` and launcher script used both for manual smoke testing and by spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) that consume test fixtures and harness code from here. The package's `conftest.py` and `__init__.py` mark it as a discoverable pytest package.
  - Routes: `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`

### Context: `testing/quality assurance for a journey manifest compilation and validation toolchain (workflow/journey orchestration domain)`
- **tests** — Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. It exercises positive compilation across example manifests (`test_compilation.py`), schema validation of all example manifests (`test_validation.py`), negative-case error detection like duplicate step IDs and invalid references (`test_negative_cases.py`), and offers a CLI utility for ad-hoc manifest validation and compilation (`test_manifest.py`). The module is marked isolated in the dependency graph, so it stands alone as the verification harness for the sibling `compiler` package (invoking `compiler.compiler` and `compiler.validator`) without being consumed by other modules.

### Context: `uncategorised`
- **models** — Central Pydantic data-model layer for the Reinvention AI Integration Hub, defining schemas for multi-tenant configuration, chat completions with agentic/MCP tool support, agent registration under the A2A Protocol v1.0, agent-to-agent messaging and discovery, workflow planning lifecycle (from creation through validation, approval, and execution), evaluation results, and context-builder retrieval configurations. The package `__init__` re-exports the primary models (`TenantConfig`, `ChatMessage`, `ChatCompletionRequest`/`Response`, `AgentDefinition`, `AgentRegistry`, `A2AMessage`, `A2AProtocol`) to provide a unified import surface for consumers across the hub. The graph block marks this module as isolated with no recorded fan-in/fan-out, indicating it is a pure schema module intended to be depended on by service, API, and orchestration layers elsewhere in the codebase.
- **subskills** — Defines the catalog of domain-specific subskills that can be dynamically loaded and composed on top of a base Ask Mode skill. Each markdown file specifies a discrete capability (document readers, writers, analyzers, advisors, researchers, planners, communicators, transformers, and integrators) with its own system prompt, expected inputs/outputs, and internal dependencies on other subskills. The `_classifier_prompt.md` and `_config.json` files provide the runtime infrastructure — a classifier LLM prompt template and configuration knobs (confidence thresholds, fast-path triggers, composition templates, allow/deny lists) — used to select the single best-matching subskill from a user prompt and splice its body into the composed system prompt. As an isolated module in the graph, the subskills directory functions as a self-contained plug-in library consumed by an upstream Ask Mode orchestrator.

### Context: `workflow / journey orchestration manifest validation`
- **schemas** — Provides JSON Schema definitions for validating journey manifest files across multiple journey topologies. A single base schema (`journey.base.schema.json`) establishes shared step and manifest structure, and four specialized schemas extend it to enforce topology-specific constraints: linear (task-only, no conditions/loops), branching (requires `entry`, disallows `loop`), looping (requires `entry`, permits loop configs), and human-in-the-loop (adds a `human` step kind with required human config). This module is isolated in the dependency graph and functions as a self-contained schema contract layer for journey manifest validation.

### Context: `workflow execution / journey orchestration`
- **services** — Provides the service layer for journey lifecycle management within the execution service, exposing operations for creating, updating, cancelling, and retrieving journey state. Delegates persistence and orchestration to a Temporal workflow-based backend via `execution_service.core.temporal_client`. Currently isolated in the module dependency graph with no recorded fan-in or fan-out.

### Context: `workflow orchestration / ai workflow context retrieval (ask mode support)`
- **workflow_context_source** — Defines an abstraction for fetching workflow execution context (status, steps completed, total steps, etc.) to support Workflow Ask Mode. Exposes an abstract `WorkflowContextSource` base class, a concrete `TemporalWorkflowContextSource` that pulls journey context from an execution service client, and a `get_workflow_context_source` factory that selects an implementation by source type. The module is currently isolated in the dependency graph (no listed fan-in/fan-out), so its consumers are not resolved through the graph.

### Context: `workflow orchestration / distributed data processing (temporal-based plan execution with multi-tenancy)`
- **tests** — Provides integration tests for the HUB-001 spike, validating Temporal workflow behavior including end-to-end plan execution from templates, workflow recovery after Docker container/pod failures, and multi-tenant isolation across task queues. This module is isolated in the dependency graph and serves as the test harness for the spike's Temporal-based orchestration components.

### Context: `workflow orchestration / integration platform (hub spike)`
- **hub** — This module provides the core integration hub orchestration layer, exposing the `IntegrationHub` class which manages workflow runs by generating unique run identifiers, tracking execution state, coordinating connector step execution through a gateway, and emitting audit events during workflow lifecycle. The package's `__init__.py` re-exports the hub API from `integration_hub`. The module appears to be isolated in the dependency graph (likely a spike/prototype), though its implementation references `audit` and `gateway` collaborators for cross-cutting concerns.

### Context: `workflow orchestration / journey execution api testing`
- **Execution Service** — This module is a Bruno API test/documentation collection for the Execution Service, providing HTTP request specifications for managing journey workflow executions. It covers the full lifecycle of journey operations including creation, updating, cancellation, retrieval of state and payloads, step-level result inspection, human-in-the-loop approvals and input signals, and multiple streaming execution modes (full journey, single phase, single step) via Server-Sent Events. The collection is isolated with no dependencies on or from other modules in the graph, serving as a standalone API client/testing artifact for the external Execution Service.

### Context: `workflow orchestration / journey execution engine (spike hub-003)`
- **temporal_executor** — This module implements a Temporal-based workflow executor that runs compiled journey manifests as durable workflows. It defines the `JourneyWorkflow` orchestrator, activity implementations (tool execution, human-in-the-loop approval, error handling), a client/worker lifecycle wrapper, and a CLI entry point. It is a self-contained spike (isolated in the dependency graph) that consumes compiled manifests (referenced via `compiler.compiler` in the example script) and turns them into executable Temporal workflows supporting sequential steps, loops, conditional branches, and HITL approvals.

### Context: `workflow orchestration / plan execution and event tracing`
- **schemas** — Defines and centralizes Pydantic schema models for the backend application, providing validated data structures for execution plans (`Plan`, `Step`, `PlanMetadata`) used in Kafka messaging and API interactions, as well as event tracking schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) for distributed tracing of journey and step lifecycle events. The package `__init__.py` aggregates these exports for centralized import access.

### Context: `workflow orchestration / temporal infrastructure`
- **temporal_service** — Provides shared Temporal workflow infrastructure for the application, including a Docker Compose stack (PostgreSQL, Temporal server, Web UI) for running Temporal locally, a base `TemporalClientWrapper` that manages SDK connection lifecycle, and singleton accessors (`set_temporal_client`, `set_temporal_worker`) that register global instances of the client and a `PlanningTemporalWorker` for use across services. Also supplies `.env.example` documenting connection settings, task queues, concurrency, retries, timeouts, and HITL configuration. Currently isolated in the dependency graph — no other modules import from it in the analyzed graph, though it is designed as foundational infrastructure to be consumed by workflow/activity implementations elsewhere.

### Context: `workflow orchestration and customer journey automation platform (temporal-based execution engine with kafka event streaming)`
- **services** — Provides the service layer for the HUB-001 backend spike, implementing Temporal-based workflow orchestration for two distinct use cases: plan execution pipelines (via `PlanExecutionWorkflow` with step-by-step activities like initialize/load/transform/validate/save) and customer journey execution (via `JourneyWorkflow` supporting task, human approval, loop, and conditional routing steps). It also includes mock MCP clients (ART, GenWizard, SynOps) for simulating external service integrations, Temporal client/worker infrastructure for connecting to and processing tasks from a Temporal server, and a Kafka-backed manifest event emitter with lazy loading and logging fallback for distributed event tracking with correlation IDs. This module appears to be isolated in the dependency graph, suggesting it is a self-contained spike prototype.

### Context: `workflow orchestration for ai agent journey/plan execution with human-in-the-loop approvals`
- **temporal** — Implements the Temporal-backed execution backend for the execution service, providing durable, distributed workflow orchestration for journey plan execution and planning lifecycles. This module composes a full Temporal integration: workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) that manage step execution with concurrency limits, DAG-based dependency resolution, HITL gates, and approval flows; activities (`resolve_and_execute_step`) that bridge Temporal to the executor's step logic and tenant/agent resolution; a tenant-isolated client (`ExecutorTemporalClient`) for starting workflows and sending signals; an embedded worker (`EmbeddedTemporalWorker`) running in-process with per-tenant task queues; a streaming helper (`TemporalExecutionStreamHelper`) that bridges Temporal events to SSE; and supporting utilities for DAG analysis, error classification, HITL handling, and tool execution orchestration.

### Context: `workflow/journey event tracking and observability (event-driven pipeline instrumentation)`
- **schemas** — Defines Avro schemas for event contracts used in a workflow/journey tracking system. Provides three record types: `JourneyEvent` for journey-level events, `StepEvent` for step-level execution events with tracing metadata, and `ManifestEvent` as a unified schema encompassing both journey and step event fields. These schemas serve as the wire-format contracts for event serialization and distributed observability. The module is isolated in the dependency graph, suggesting it functions as a standalone schema definition artifact consumed by external producers/consumers (likely via Avro tooling or a schema registry) rather than being imported by other code in this spike.

### Context: `workflow/journey execution orchestration api (agentic ai or human-in-the-loop task automation)`
- **routers** — Defines the FastAPI HTTP/SSE API layer for the Execution Service, exposing REST endpoints for the full journey execution lifecycle: journey CRUD (`journeys.py`), plan attachment and approval workflow (`planning.py`), step result retrieval and updates (`steps.py`), human-in-the-loop input/approval/control signals (`input.py`), workflow context aggregation for LLM Q&A (`context.py`), health checks (`health.py`), and two SSE streaming endpoints — one that initiates execution via a Temporal client and streams events (`execute.py`), and one read-only observer stream (`stream.py`). Routers validate requests, delegate to the `journey_store` service and Temporal execution client, inject user context into steps, and format workflow events for real-time client consumption.
  - Routes: `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`

### Context: `workflow/journey execution orchestration service (temporal-based)`
- **execution_service** — Bootstraps and exposes the execution service application, wiring together FastAPI routers (context, execute, health, input, journeys, planning, steps, stream) with Temporal SDK clients/workers and the journey store. Manages the lifecycle of the service by initializing shared Temporal clients, starting workers, and coordinating startup/shutdown of workflow and journey storage connections. Serves as the composition root that external hosts invoke to run the execution service.

### Context: `workflow/journey execution service api contracts`
- **models** — Defines Pydantic request and response models for the execution service's REST API, providing the schema layer for journey lifecycle operations (create, update, execute, cancel), state and payload queries, step result retrieval, and input signal submission. This module is isolated in the dependency graph, serving as a standalone data contract definition consumed by API handlers.

### Context: `workflow/journey execution service — api testing environment configuration`
- **environments** — Provides Bruno API client environment configuration for local development of the Execution Service, defining the base URL and identifier variables (tenant, workflow, step, journey, auth token) used when invoking Execution Service endpoints from Bruno request collections. This module is isolated with no inter-module dependencies.

### Context: `workflow/journey orchestration manifest compilation (hub-003 spike)`
- **This module implements a self-contained journey manifest compiler toolchain** — This module implements a self-contained journey manifest compiler toolchain. It loads JSON journey manifests from disk (`loader.py`), validates them against JSON Schemas and Pydantic models (`validator.py`, `models.py`), and compiles them into normalized `CompiledJourney` graph representations after checking structural invariants like unique step IDs, valid references, reachability, and loop/human-step rules (`compiler.py`). A CLI entry point (`cli.py`) exposes validation and compilation as command-line operations emitting JSON. The graph indicates this module is isolated, so it operates as a standalone spike/prototype with no other in-repo consumers or dependencies.

### Context: `workflow/journey orchestration manifests (spike prototype)`
- **manifests** — Provides example journey manifest JSON configurations for the HUB-003 spike, illustrating different workflow orchestration patterns: linear sequential steps (`linear_example.json`), conditional branching on step results (`branching_example.json`), retry/looping logic for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These serve as reference fixtures or sample inputs for a journey/workflow engine prototype and are not imported by other modules in the graph.

### Context: `workflow/journey orchestration test fixtures`
- **data** — Holds static JSON test fixtures used by the test suite to validate workflow, journey, and payload processing logic. Fixtures cover a range of scenarios including journey creation, collect-to-cash phases, proposal workflows, medical device development lifecycles, mainframe migration steps, and agent-matching payloads. This module is isolated in the dependency graph and functions purely as test data.

### Context: `workflow/plan orchestration templating`
- **templates** — Provides predefined plan template generators that produce standardized plan structures with sequential steps for common workflows such as data processing. Each template includes proper schema fields (IDs, metadata, timestamps) ready to be consumed by plan execution or orchestration logic. Currently isolated in the dependency graph, indicating it is either a utility awaiting integration or invoked dynamically.


> _Evidence_: `.env.example:1`, `.gitignore:1`, `CODEOWNERS:1` (confidence 0.70)

> _Evidence_: `.github/instructions/coding.instructions.md:1` (confidence 0.70)

> _Evidence_: `.github/workflows/integrationhub.yml:1` (confidence 0.70)

> _Evidence_: `bruno-collection/Execution Service/Approve Plan.bru:1`, `bruno-collection/Execution Service/Cancel Journey.bru:1`, `bruno-collection/Execution Service/Create Journey.bru:1` (confidence 0.70)

> _Evidence_: `bruno-collection/Execution Service/environments/local.bru:1` (confidence 0.70)

> _Evidence_: `bruno-collection/Marketplace API/Marketplace API.postman_collection.json:1` (confidence 0.70)

> _Evidence_: `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru:1`, `bruno-collection/jounery builder service/Chat Completion (Streaming).bru:1`, `bruno-collection/jounery builder service/Delete Agent.bru:1` (confidence 0.70)

> _Evidence_: `config/README.md:1`, `config/context_builder_config.json:1`, `config/example_marketplace_agents.json:1` (confidence 0.70)

> _Evidence_: `db_configration/schema.sql:1`, `db_configration/setup_database.py:1` (confidence 0.70)

> _Evidence_: `docs/IH_architecture.drawio:1`, `docs/architecture.md:1`, `docs/marketplace_agent_auth.md:1` (confidence 0.70)

> _Evidence_: `event-library/README.md:1`, `event-library/pyproject.toml:1` (confidence 0.70)

> _Evidence_: `event-library/src/event_library/__init__.py:1`, `event-library/src/event_library/config.py:1`, `event-library/src/event_library/event_service.py:1` (confidence 0.70)

> _Evidence_: `event-library/tests/test_send_event.py:1` (confidence 0.70)

> _Evidence_: `k8s/configmap.yml:1`, `k8s/deployment.yml:1`, `k8s/ingress.yml:1` (confidence 0.70)

> _Evidence_: `migrations/README.md:1`, `migrations/env.py:1`, `migrations/script.py.mako:1` (confidence 0.70)

> _Evidence_: `migrations/seed_data/demo01/agents.json:1` (confidence 0.70)

> _Evidence_: `migrations/seed_data/uat01/agents.json:1`, `migrations/seed_data/uat01/tenant_configs.json:1`, `migrations/seed_data/uat01/tenant_configs.json:1` (confidence 0.70)

> _Evidence_: `migrations/seed_data/demo02/agents.json:1` (confidence 0.70)

> _Evidence_: `migrations/seed_data/dev01/agents.json:1`, `migrations/seed_data/dev01/tenant_configs.json:1` (confidence 0.70)

> _Evidence_: `migrations/seed_data/devops11/agents.json:1` (confidence 0.70)

## Architecture
Modules (11 of 109 shown) connected by 9 of 9 aggregated import edge(s). Most depended-on: `config` (6), `tests` (3). Most depending: `spikes/HUB-003` (1), `spikes/HUB-006` (1), `spikes/HUB-006/shim` (1). The graph stratifies into 2 topological layer(s). The dependency graph is acyclic.

```mermaid
graph LR
  config["config"]
  spikes_HUB_003["spikes/HUB-003"]
  spikes_HUB_006["spikes/HUB-006"]
  spikes_HUB_006_shim["spikes/HUB-006/shim"]
  spikes_SHARED_001["spikes/SHARED-001"]
  spikes_SHARED_001_api["spikes/SHARED-001/api"]
  spikes_SHARED_001_enforcement["spikes/SHARED-001/enforcement"]
  spikes_SHARED_001_metadata["spikes/SHARED-001/metadata"]
  spikes_SHARED_001_router["spikes/SHARED-001/router"]
  src_reinvention_ai_integration_hub_services_litellm_service_test["src/reinvention_ai_integration_hub/services/litellm_service/test"]
  tests["tests"]
  src_reinvention_ai_integration_hub_services_litellm_service_test -->|3| config
  spikes_HUB_003 --> tests
  spikes_HUB_006 --> tests
  spikes_HUB_006_shim --> config
  spikes_SHARED_001 --> tests
  spikes_SHARED_001_api --> config
  spikes_SHARED_001_enforcement --> config
  spikes_SHARED_001_metadata --> config
  spikes_SHARED_001_router --> config
```

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/testcomparisonsdkandproxy.py:23`, `spikes/HUB-003/run_tests.py:41`, `spikes/HUB-006/run_tests.py:10` (confidence 0.90)

## Module: `.`
Root module of the Reinvention AI Integration Hub (Journey Builder API) — a Python/FastAPI application providing chat completion and workflow orchestration capabilities backed by Temporal, PostgreSQL, Redis, and AWS services. This directory contains top-level bootstrapping and operational artifacts: entry point scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch Uvicorn servers, container/deployment configuration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), Python packaging (`pyproject.toml`, `requirements.txt`), database migration configuration (`alembic.ini`), API contract (`openapi.yaml`), Nx monorepo integration (`project.json`), environment templating (`.env.example`), a browser-based test harness (`test-chat.html`), and repository governance files (`README.md`, `CODEOWNERS`, `.gitignore`). It composes and launches the runtime for underlying application packages such as `reinvention_ai_integration_hub` and `execution_service`.

**Public surface:**
- `start_server.py`
- `start_execution_service.py`
- `check_temporal`
- `entrypoint.sh`
- `Dockerfile`
- `docker-compose.yml`
- `/v1/chat/completions`

**Collaborators:**
- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic`
- `uvicorn`
- `Temporal`
- `PostgreSQL`

> _Evidence_: `.env.example:1`, `.gitignore:1`, `CODEOWNERS:1` (confidence 0.80)

## Module: `.github/instructions`
Provides AI assistant coding instructions for the repository, specifying behavioral guidelines such as avoiding unsolicited documentation generation and requiring clarification over assumption when requirements are ambiguous. This module is isolated with no code-level dependencies and serves as configuration/guidance metadata consumed by AI tooling (e.g., GitHub Copilot).

> _Evidence_: `.github/instructions/coding.instructions.md:1` (confidence 0.80)

## Module: `.github/workflows`
Defines the GitHub Actions CI/CD pipeline for the Integration Hub application, orchestrating Docker image builds, tests, AWS ECR image pushes, and EKS deployments by delegating to a reusable `py-k8s-build-deploy.yml` workflow hosted in the `Accenture-NEU/312826_ci-cd` repository. This module is isolated within the code dependency graph (it is configuration, not code) and serves as the operational entry point that ties the repository's build/deploy lifecycle to shared organizational CI infrastructure and AWS cloud targets.

**Public surface:**
- `integrationhub.yml`

**Collaborators:**
- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml`
- `AWS ECR`
- `AWS EKS`

> _Evidence_: `.github/workflows/integrationhub.yml:1` (confidence 0.80)

## Module: `bruno-collection/Execution Service`
This module is a Bruno API test/documentation collection for the Execution Service, providing HTTP request specifications for managing journey workflow executions. It covers the full lifecycle of journey operations including creation, updating, cancellation, retrieval of state and payloads, step-level result inspection, human-in-the-loop approvals and input signals, and multiple streaming execution modes (full journey, single phase, single step) via Server-Sent Events. The collection is isolated with no dependencies on or from other modules in the graph, serving as a standalone API client/testing artifact for the external Execution Service.

**Public surface:**
- `Create Journey`
- `Update Journey`
- `Cancel Journey`
- `Approve Plan`
- `Get Journey State`
- `Get Journey Payload`
- `Get Step Result`
- `Send Journey Input`
- `Stream Journey Events`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Health Check`

**Collaborators:**
- `Execution Service (external HTTP API)`

> _Evidence_: `bruno-collection/Execution Service/Approve Plan.bru:1`, `bruno-collection/Execution Service/Cancel Journey.bru:1`, `bruno-collection/Execution Service/Create Journey.bru:1` (confidence 0.80)

## Module: `bruno-collection/Execution Service/environments`
Provides Bruno API client environment configuration for local development of the Execution Service, defining the base URL and identifier variables (tenant, workflow, step, journey, auth token) used when invoking Execution Service endpoints from Bruno request collections. This module is isolated with no inter-module dependencies.

**Public surface:**
- `BASE_URL`
- `tenant_id`
- `workflow_id`
- `step_id`
- `token`
- `journey_id`

> _Evidence_: `bruno-collection/Execution Service/environments/local.bru:1` (confidence 0.80)

## Module: `bruno-collection/Marketplace API`
Provides a Bruno/Postman collection definition for the Marketplace API, exposing a GraphQL `fetchSecretDetails` query used to retrieve AWS Secrets Manager credentials (OAuth client configuration and API headers). This is an isolated tooling artifact intended for manual API exploration and testing rather than runtime code integration.

**Public surface:**
- `Marketplace API collection`
- `fetchSecretDetails`

**Collaborators:**
- `AWS Secrets Manager`
- `GraphQL endpoint`

> _Evidence_: `bruno-collection/Marketplace API/Marketplace API.postman_collection.json:1` (confidence 0.80)

## Module: `bruno-collection/jounery builder service`
Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definitions for interacting with the service's REST endpoints. The collection covers agent lifecycle management (register, get, list, update status, delete), AI-powered workflow generation via streaming and non-streaming chat completions, workflow execution streaming, model listing, and health checks. This module is isolated in the dependency graph, serving as a standalone developer/QA tooling artifact for manually testing and documenting the Journey Builder service API.

**Public surface:**
- `Journey Builder API`
- `Health Check`
- `List Models`
- `Register Agent (Standard)`
- `Register Agent (Marketplace)`
- `List Agents`
- `Get Agent`
- `Update Agent Status`
- `Delete Agent`
- `Chat Completion (Streaming)`
- `Chat Completion (Non-Streaming)`
- `Execute Stream`

**Collaborators:**
- `journey builder service (external HTTP API under test)`

> _Evidence_: `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru:1`, `bruno-collection/jounery builder service/Chat Completion (Streaming).bru:1`, `bruno-collection/jounery builder service/Delete Agent.bru:1` (confidence 0.80)

## Module: `config`
Provides static JSON configuration and sample data used across the Integration Hub, including tenant configurations (LiteLLM proxy, caches, MCP servers, allowed models), sample agent definitions for the agent registry, per-model parameter compatibility rules for various LLM backends, context builder settings for retrieval strategies, and an example marketplace agent specification. These files serve as templates and reference configs consumed by services and spike prototypes such as `services/litellm_service/test`, `spikes/HUB-006/shim`, and the `spikes/SHARED-001` API, enforcement, metadata, and router modules for tenant setup, model routing, and testing.

**Public surface:**
- `sample_tenant_configs.json`
- `sample_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`

**Collaborators:**
- `src/reinvention_ai_integration_hub/services/litellm_service/test`
- `spikes/HUB-006/shim`
- `spikes/SHARED-001/api`
- `spikes/SHARED-001/enforcement`
- `spikes/SHARED-001/metadata`
- `spikes/SHARED-001/router`

> _Evidence_: `config/README.md:1`, `config/context_builder_config.json:1`, `config/example_marketplace_agents.json:1` (confidence 0.80)

## Module: `db_configration`
Provides the database initialization layer for the Integration Hub, defining the PostgreSQL schema (tenant configurations and agent registry) and a standalone setup utility that bootstraps the database from a DATABASE_URL, applies schema.sql, and optionally seeds sample data from JSON. Operates as an isolated module with no in-repo dependencies, intended to be run as a one-time provisioning step.

**Public surface:**
- `ih_tenant_configs`
- `agent_registry`
- `load_env_file`
- `get_db_config`
- `check_dependencies`
- `test_connection`
- `create_database_if_not_exists`
- `run_schema`
- `load_sample_data`
- `main`

> _Evidence_: `db_configration/schema.sql:1`, `db_configration/setup_database.py:1` (confidence 0.80)

## Module: `docs`
Houses human-readable and diagrammatic documentation for the Integration Hub system, covering overall architecture (tech stack, data flow, sequence diagrams), the Marketplace agent authentication/authorization flow (OAuth OBO with Keycloak and secret retrieval from the Marketplace GraphQL API), QA handover notes for the Reverse Engineering flow feature, and a DrawIO diagram visualizing frontend, orchestration, and processing components. This module is isolated in the dependency graph — it contains no code and is not imported by other modules; it exists purely as reference material for developers and QA.

**Public surface:**
- `architecture.md`
- `marketplace_agent_auth.md`
- `reverse_eng_qa_handover.md`
- `IH_architecture.drawio`

> _Evidence_: `docs/IH_architecture.drawio:1`, `docs/architecture.md:1`, `docs/marketplace_agent_auth.md:1` (confidence 0.80)

## Module: `event-library`
Packages a reusable Kafka producer library (`reinvention-ai-kafka`) intended to be consumed by other Reinvention AI modules. This directory contains only packaging metadata (`pyproject.toml` using hatchling) and documentation (`README.md`) describing installation, usage, environment configuration, and package structure. It is isolated in the current dependency graph, indicating it is distributed as a standalone package rather than imported directly from sibling modules in this repository.

**Public surface:**
- `reinvention-ai-kafka`

> _Evidence_: `event-library/README.md:1`, `event-library/pyproject.toml:1` (confidence 0.80)

## Module: `event-library/src/event_library`
Provides a self-contained event publishing library that abstracts Kafka producer interactions behind a CloudEvents-compliant envelope. It offers a high-level `send_event` helper that validates payloads, constructs event envelopes (enriching them with JWT-derived context and OpenTelemetry trace propagation), and asynchronously publishes messages to Kafka topics derived from event type names. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone reusable library intended for consumption by external services.

**Public surface:**
- `send_event`
- `Settings`
- `EventContext`
- `KafkaEvent`
- `KafkaEventService`
- `event_context_from_jwt`
- `KafkaPublishService`

**Collaborators:**
- `kafka`
- `opentelemetry`
- `pydantic_settings`
- `pydantic`

> _Evidence_: `event-library/src/event_library/__init__.py:1`, `event-library/src/event_library/config.py:1`, `event-library/src/event_library/event_service.py:1` (confidence 0.80)

## Module: `event-library/tests`
Provides unit tests for the event-library's event publishing functionality, verifying `send_event` behavior including JWT enrichment, trace ID propagation, event context management, and validation of required event fields. This is an isolated test module with no inter-module dependencies in the project graph.

**Collaborators:**
- `event_library`

> _Evidence_: `event-library/tests/test_send_event.py:1` (confidence 0.80)

## Module: `k8s`
Provides the Kubernetes deployment manifests for the integration-hub application, assembled via Kustomize. It defines the full runtime topology: an isolated `integration-hub` Namespace, a `ServiceAccount` for pod identity, a `ConfigMap` (`integration-hub-config`) holding non-sensitive environment settings (Python, skills, models, auth, document API, Keycloak, executor, agentic mode, Redis, LiteLLM), a `Secret` (`integration-hub-secrets`) for DB connection strings, auth secrets, and API keys, a 4-replica `Deployment` running `reinvention-ai/integration-hub:latest` with resource limits and scheduling rules, a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, and an NGINX `Ingress` routing `/riai/integration-hub` to the service. The `kustomization.yml` stitches these together with common labels. This module is isolated in the code graph — it is infrastructure configuration consumed by the Kubernetes cluster / CI-CD pipeline rather than by other source modules.

**Public surface:**
- `integration-hub Namespace`
- `integration-hub ServiceAccount`
- `integration-hub-config ConfigMap`
- `integration-hub-secrets Secret`
- `integration-hub Deployment`
- `integration-hub Service`
- `integration-hub Ingress`
- `Kustomization`

**Collaborators:**
- `Kubernetes API`
- `NGINX ingress controller`
- `Prometheus`
- `reinvention-ai/integration-hub container image`
- `Kustomize`

> _Evidence_: `k8s/configmap.yml:1`, `k8s/deployment.yml:1`, `k8s/ingress.yml:1` (confidence 0.80)

## Module: `migrations`
Provides the Alembic database migration infrastructure for the project, including the environment configuration (`env.py`) that supports both offline SQL generation and online migration application, a Mako template for scaffolding new migration scripts, and documentation for migration workflows. It bootstraps Alembic against the application's database configuration to manage schema changes and seed data across environments. This module is isolated in the dependency graph and operates as a standalone tooling layer invoked via the Alembic CLI.

**Public surface:**
- `run_migrations_offline`
- `run_migrations_online`
- `script.py.mako`

**Collaborators:**
- `reinvention_ai_integration_hub.tenantconfig.database`

> _Evidence_: `migrations/README.md:1`, `migrations/env.py:1`, `migrations/script.py.mako:1` (confidence 0.80)

## Module: `migrations/seed_data/demo01`
Provides static seed data for bootstrapping the demo01 demonstration environment, specifically defining two preconfigured agent records — an orchestrator agent (`orchestrator-001`) and an architect agent (`architect-002`) — along with their runtime settings, capabilities, and skills. This module is isolated in the dependency graph and functions as a data fixture consumed by the migration/seeding infrastructure at initialization time.

**Public surface:**
- `orchestrator-001`
- `architect-002`

> _Evidence_: `migrations/seed_data/demo01/agents.json:1` (confidence 0.80)

## Module: `migrations/seed_data/demo02`
Provides static seed data (JSON) for initializing agent records in the demo02 demo/test environment. Each entry describes an agent's identity, capabilities, runtime configuration, skills, supported I/O modes, integration endpoints, and lifecycle metadata used to bootstrap or reset the system state. This module is isolated with no code-level dependencies and is presumably consumed by a migration or seeding script at runtime rather than through code imports.

**Public surface:**
- `agents.json`

> _Evidence_: `migrations/seed_data/demo02/agents.json:1` (confidence 0.80)

## Module: `migrations/seed_data/dev01`
Provides development-environment seed data (JSON fixtures) for the `dev01` tenant, supplying initial database records for agent registrations and tenant-level configuration. The `agents.json` file defines agent entities with their metadata, capabilities, skills, runtime settings, and protocol versions, while `tenant_configs.json` specifies tenant-scoped settings including LiteLLM proxy configuration, LLM caching with reranking, MCP server URLs and allowed tools, fallback/secondary agent behavior, agentic mode limits, and allowed models. This module is isolated in the dependency graph — it is pure static data consumed by migration/bootstrap tooling to initialize a dev environment.

**Public surface:**
- `agents.json`
- `tenant_configs.json`

> _Evidence_: `migrations/seed_data/dev01/agents.json:1`, `migrations/seed_data/dev01/tenant_configs.json:1` (confidence 0.80)

## Module: `migrations/seed_data/devops11`
Provides seed data for the devops11 environment, specifically a JSON fixture describing agent configurations (identity, provider, protocol, skills, runtime, and lifecycle status) used to bootstrap agent records for a tenant. This module is isolated in the dependency graph and functions purely as a static data source consumed by migration/seeding tooling.

**Public surface:**
- `agents.json`

> _Evidence_: `migrations/seed_data/devops11/agents.json:1` (confidence 0.80)

## Module: `migrations/seed_data/uat01`
Provides environment-specific seed data (JSON fixtures) for the UAT01 deployment, used by database migrations to bootstrap tenant configurations and agent registrations. Contains `agents.json` defining agent metadata, capabilities, runtime settings, and status, alongside `tenant_configs.json` specifying tenant-level LiteLLM proxy settings, caching, MCP integration, agent orchestration flags, and allowed models. This module is isolated (no code dependencies) and serves as static input data consumed by migration scripts.

**Public surface:**
- `agents.json`
- `tenant_configs.json`

> _Evidence_: `migrations/seed_data/uat01/agents.json:1`, `migrations/seed_data/uat01/tenant_configs.json:1`, `migrations/seed_data/uat01/tenant_configs.json:1` (confidence 0.80)

## Module: `migrations/versions`
Contains Alembic database migration scripts for the Integration Hub, defining the schema evolution and data seeding for core tables `ih_tenant_configs` and `agent_registry`. The baseline migration (`0001`) creates the foundational tables, followed by data seeding (`0002`) from JSON seed files with environment variable resolution, and subsequent revision scripts that incrementally update tenant configuration values (Redis URLs, semantic rerank/embedding models, semantic cache tuning parameters like `distance_threshold`, `debug_top_k`, `rerank_top_k`) and agent registry entries (input/output schemas for `codebuilder-009`, `deployer-010`, and the reverse engineering agent, along with HTTP timeout and enabled status). Each migration provides both `upgrade` and `downgrade` paths. The module is isolated in the dependency graph, invoked externally by the Alembic CLI rather than imported by application code.

**Public surface:**
- `upgrade`
- `downgrade`
- `revision`
- `down_revision`
- `branch_labels`
- `depends_on`

**Collaborators:**
- `alembic`
- `sqlalchemy`
- `seed_data (JSON seed files for tenant configs and agent registry)`

> _Evidence_: `migrations/versions/0001_baseline_schema.py:1`, `migrations/versions/0002_seed_baseline_data.py:1`, `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py:1` (confidence 0.80)

## Module: `scripts`
Provides operational/maintenance scripts for the project, currently a standalone utility that verifies whether the database's Alembic migration state matches the latest head revision. It is isolated from the rest of the codebase (no fan-in or fan-out) and is intended to be run directly as a CLI check, likely in CI or deployment pipelines.

**Public surface:**
- `check_migration_state`

> _Evidence_: `scripts/check_migration_state.py:1` (confidence 0.80)

## Module: `skills`
This module is a catalog of markdown-based system prompts and skill definitions that configure the behavior of various AI assistant modes and journey builders. It contains prompt specifications for distinct operational modes — ASK MODE for constrained Q&A over enterprise knowledge bases (`ask_mode.md`), ITSM engineering workflows for ServiceNow ticket resolution (`itsm_engineering.md`), and multiple journey builder variants (`journey_builder.md`, `nond_journey_builder.md`, `ump_journey_builder.md`) for enterprise transformation planning. It also provides skill catalogs and rulebooks (`skills.md`, `nond_skills.md`, `ump_skills.md`) defining phase naming conventions, tool execution patterns, and the shared `EXECUTION_PAYLOAD` JSON contract, plus a `planning_orchestrator.md` documenting SSE event protocols for agent activity lifecycle. As an isolated module in the dependency graph, these files are consumed externally (likely loaded at runtime as prompts) rather than importing or being imported by other code modules.

**Public surface:**
- `ASK MODE system prompt`
- `ITSM Engineering Journey skill prompt`
- `Journey AI Assistant system prompt`
- `Reinvention AI Assistant`
- `Journey Builder AI system prompt`
- `EXECUTION_PAYLOAD`
- `journey_plan_with_phases`
- `step_assignments`
- `MCP_tool_chains`
- `agent_activity_SSE_events`
- `Method_One_workflow`

> _Evidence_: `skills/ask_mode.md:1`, `skills/itsm_engineering.md:1`, `skills/journey_builder.md:1` (confidence 0.80)

## Module: `skills/subskills`
Defines the catalog of domain-specific subskills that can be dynamically loaded and composed on top of a base Ask Mode skill. Each markdown file specifies a discrete capability (document readers, writers, analyzers, advisors, researchers, planners, communicators, transformers, and integrators) with its own system prompt, expected inputs/outputs, and internal dependencies on other subskills. The `_classifier_prompt.md` and `_config.json` files provide the runtime infrastructure — a classifier LLM prompt template and configuration knobs (confidence thresholds, fast-path triggers, composition templates, allow/deny lists) — used to select the single best-matching subskill from a user prompt and splice its body into the composed system prompt. As an isolated module in the graph, the subskills directory functions as a self-contained plug-in library consumed by an upstream Ask Mode orchestrator.

**Public surface:**
- `_classifier_prompt.md`
- `_config.json`
- `pdf_reader`
- `docx_reader`
- `xlsx_reader`
- `pptx_reader`
- `email_reader`
- `webpage_reader`
- `image_reader`
- `audio_reader`
- `video_reader`
- `summary_writer`
- `memo_writer`
- `report_writer`
- `email_writer`
- `presentation_writer`
- `press_release_writer`
- `proposal_writer`
- `meeting_notes_writer`
- `job_description_writer`

> _Evidence_: `skills/subskills/README.md:1`, `skills/subskills/_classifier_prompt.md:1`, `skills/subskills/_config.json:1` (confidence 0.80)

## Module: `spikes/HUB-001`
Isolated spike (HUB-001) that validates Temporal's viability as the durable workflow engine for the platform, focusing on cluster deployment and multi-tenancy. It bundles a `docker-compose-temporal.yaml` local stack (Temporal server, admin-tools, UI, PostgreSQL, and three tenant workers), a PowerShell script `register-namespaces.ps1` for provisioning per-tenant namespaces via `tctl`/`kubectl`, and documentation (`README.md`, `IMPLEMENTATION_VERIFICATION.md`) covering deployment, verification steps, and acceptance-criteria evidence. It is a standalone module with no code fan-in/fan-out — its outputs are deployment artifacts and verified patterns to be adopted elsewhere.

**Public surface:**
- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

**Collaborators:**
- `temporalio/auto-setup`
- `temporalio/admin-tools`
- `temporalio/ui`
- `postgres`
- `kubectl`
- `tctl`

> _Evidence_: `spikes/HUB-001/.gitignore:1`, `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md:1`, `spikes/HUB-001/README.md:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend`
Provides the backend deployment and operational tooling for a Temporal-based workflow execution system. Packages the Temporal worker as a Docker container (`Dockerfile`), and offers CLI utilities to monitor workflow state (`check_workflows.py`) and to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`). This module appears isolated in the dependency graph, functioning as a standalone entry-point layer that connects to a Temporal server and invokes workflows defined elsewhere in the application.

**Public surface:**
- `Dockerfile`
- `check_workflows`
- `main`

**Collaborators:**
- `temporalio.client`
- `app.services.journey_workflow`

> _Evidence_: `spikes/HUB-001/backend/Dockerfile:1`, `spikes/HUB-001/backend/check_workflows.py:1`, `spikes/HUB-001/backend/run_journey.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app`
Marks the `app` directory as a Python package for the HUB-001 backend spike. Currently empty with no initialization logic or exports; serves purely as a namespace anchor for submodules within the backend application.

> _Evidence_: `spikes/HUB-001/backend/app/__init__.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/core`
Provides core application configuration infrastructure for the HUB-001 backend spike, exposing a `Settings` class that loads environment-driven parameters such as backend URLs, MCP endpoints, and Kafka connection details. Marked as isolated in the dependency graph, this module currently has no internal collaborators, but is structured to serve as a shared configuration source for other backend components.

**Public surface:**
- `Settings`

> _Evidence_: `spikes/HUB-001/backend/app/core/__init__.py:1`, `spikes/HUB-001/backend/app/core/config.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/schemas`
Defines and centralizes Pydantic schema models for the backend application, providing validated data structures for execution plans (`Plan`, `Step`, `PlanMetadata`) used in Kafka messaging and API interactions, as well as event tracking schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) for distributed tracing of journey and step lifecycle events. The package `__init__.py` aggregates these exports for centralized import access.

**Public surface:**
- `Step`
- `PlanMetadata`
- `Plan`
- `CorrelationIds`
- `BaseEvent`
- `JourneyEvent`
- `StepEvent`

> _Evidence_: `spikes/HUB-001/backend/app/schemas/__init__.py:1`, `spikes/HUB-001/backend/app/schemas/events.py:1`, `spikes/HUB-001/backend/app/schemas/plan_schema.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/services`
Provides the service layer for the HUB-001 backend spike, implementing Temporal-based workflow orchestration for two distinct use cases: plan execution pipelines (via `PlanExecutionWorkflow` with step-by-step activities like initialize/load/transform/validate/save) and customer journey execution (via `JourneyWorkflow` supporting task, human approval, loop, and conditional routing steps). It also includes mock MCP clients (ART, GenWizard, SynOps) for simulating external service integrations, Temporal client/worker infrastructure for connecting to and processing tasks from a Temporal server, and a Kafka-backed manifest event emitter with lazy loading and logging fallback for distributed event tracking with correlation IDs. This module appears to be isolated in the dependency graph, suggesting it is a self-contained spike prototype.

**Public surface:**
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `JourneyWorkflow`
- `emit_manifest_event`
- `emit`
- `ArtClient`
- `GenWizardClient`
- `SynOpsClient`
- `StepExecutionActivity`
- `ToolActivity`
- `ConnectorActivity`
- `AggregateActivity`
- `TemporalWorkflowClient`
- `TemporalWorker`
- `run_worker`
- `run_journey_worker`
- `PlanExecutionWorkflow`

**Collaborators:**
- `app.templates.plan_templates`
- `app.core.config`
- `app.schemas.events`
- `kafka.producers.manifest_producer`
- `kafka.config`
- `temporalio`

> _Evidence_: `spikes/HUB-001/backend/app/services/__init__.py:1`, `spikes/HUB-001/backend/app/services/journey_activities.py:1`, `spikes/HUB-001/backend/app/services/journey_workflow.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/templates`
Provides predefined plan template generators that produce standardized plan structures with sequential steps for common workflows such as data processing. Each template includes proper schema fields (IDs, metadata, timestamps) ready to be consumed by plan execution or orchestration logic. Currently isolated in the dependency graph, indicating it is either a utility awaiting integration or invoked dynamically.

**Public surface:**
- `get_data_processing_template`

> _Evidence_: `spikes/HUB-001/backend/app/templates/plan_templates.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/helm`
Provides Helm chart configuration values for deploying a Temporal server with Cassandra persistence in a local development spike environment (HUB-001), including UI, schema setup jobs, and multi-tenant namespace configuration. This module is an isolated deployment/infrastructure artifact with no code-level dependencies on other modules in the repository.

**Public surface:**
- `temporal-values.yaml`

**Collaborators:**
- `temporal-helm-chart`
- `cassandra`

> _Evidence_: `spikes/HUB-001/helm/temporal-values.yaml:1` (confidence 0.80)

## Module: `spikes/HUB-001/k8s`
Provides Kubernetes deployment manifests for tenant-scoped Temporal worker services in the HUB-001 spike. Defines three parallel Deployment resources (`acme-temporal-worker`, `contoso-temporal-worker`, `default-temporal-worker`) that run Temporal workers, each bound to tenant-specific task queues and MCP service endpoints across isolated namespaces. This module is isolated in the dependency graph and consumed at deploy time by cluster tooling rather than by other code modules.

**Public surface:**
- `acme-temporal-worker`
- `contoso-temporal-worker`
- `default-temporal-worker`

**Collaborators:**
- `temporal-worker`
- `mcp-service`

> _Evidence_: `spikes/HUB-001/k8s/worker-deployment.yaml:1` (confidence 0.80)

## Module: `spikes/HUB-001/tests`
Provides integration tests for the HUB-001 spike, validating Temporal workflow behavior including end-to-end plan execution from templates, workflow recovery after Docker container/pod failures, and multi-tenant isolation across task queues. This module is isolated in the dependency graph and serves as the test harness for the spike's Temporal-based orchestration components.

**Public surface:**
- `test_plan_execution`
- `test_pod_failure_recovery`
- `test_tenant_isolation`
- `start_test_workflow`
- `get_worker_containers`
- `stop_container`
- `start_container`
- `check_workflow_status`
- `start_tenant_workflows`
- `verify_tenant_isolation`

**Collaborators:**
- `app.services.temporal_client`
- `app.services.temporal_workflow`
- `app.templates.plan_templates`

> _Evidence_: `spikes/HUB-001/tests/test_plan_execution.py:1`, `spikes/HUB-001/tests/test_pod_failure_docker.py:1`, `spikes/HUB-001/tests/test_tenant_isolation_docker.py:1` (confidence 0.80)

## Module: `spikes/HUB-002`
Contains the HUB-002 spike: a proof-of-concept 'Minimal Journey MCP Server' packaged for Docker-based orchestration. Provides build context configuration (`.dockerignore`), multi-container setup (`docker-compose.yml`) wiring together MCP server and client containers with networking, volumes, and environment variables, and documentation (`README.md`) covering validation results, features, setup, API endpoints, and architecture. This module is isolated in the dependency graph — it stands alone as an experimental spike rather than being consumed by or consuming other modules.

**Public surface:**
- `docker-compose.yml`
- `README.md`

> _Evidence_: `spikes/HUB-002/.dockerignore:1`, `spikes/HUB-002/README.md:1`, `spikes/HUB-002/docker-compose.yml:1` (confidence 0.80)

## Module: `spikes/HUB-002/inputs`
Provides example journey configuration JSON files used as input fixtures for the HUB-002 spike. Contains a correct multi-step data processing journey (initialize, load, transform, validate, save) and a variant with an intentional failure at step 2 to exercise error-handling paths. The module is isolated in the dependency graph and functions purely as static test/reference data.

**Public surface:**
- `example_journey_correct.json`
- `example_journey_with_error.json`

> _Evidence_: `spikes/HUB-002/inputs/example_journey_correct.json:1`, `spikes/HUB-002/inputs/example_journey_with_error.json:1` (confidence 0.80)

## Module: `spikes/HUB-002/mcp-client`
A standalone command-line MCP (Model Context Protocol) client spike that loads journey manifests from JSON files, compiles them via remote MCP tools using `fastmcp`, and streams real-time execution progress back to the user. Packaged as a Docker container based on Python 3.12, it runs `canvas.py` as its entry point and is isolated with no other modules in the workspace depending on it or depended upon by it.

**Public surface:**
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `on_progress`
- `execute_journey_from_file`
- `main`

> _Evidence_: `spikes/HUB-002/mcp-client/.gitignore:1`, `spikes/HUB-002/mcp-client/Dockerfile:1`, `spikes/HUB-002/mcp-client/README.md:1` (confidence 0.80)

## Module: `spikes/HUB-002/mcp-server`
Implements a standalone MCP (Model Context Protocol) server spike for journey compilation, execution, and status monitoring. It exposes `journey_compile`, `journey_run`, and `journey_status` tool endpoints via FastMCP, backed by a thread-safe `SessionManager` that tracks journey definitions and run state in-memory, with Pydantic schemas validating journey structures and progress notifications. Packaged with a Dockerfile and requirements.txt for containerized deployment. The graph indicates this module is isolated — it is a self-contained spike (HUB-002) with no in-repo consumers or dependencies.

**Public surface:**
- `journey_compile`
- `journey_run`
- `journey_status`
- `SessionManager`
- `JourneyStep`
- `JourneyDefinition`
- `CompileResponse`
- `RunStatus`
- `RunResponse`
- `StatusResponse`
- `ProgressNotification`

> _Evidence_: `spikes/HUB-002/mcp-server/__init__.py:1`, `spikes/HUB-002/mcp-server/.gitignore:1`, `spikes/HUB-002/mcp-server/Dockerfile:1` (confidence 0.80)

## Module: `spikes/HUB-002/rest-api`
Implements a standalone spike REST API server (HUB-002) built with FastAPI for compiling and executing journey definitions, exposing endpoints for journey compilation, asynchronous execution with status tracking, and health checks. Its purpose is to benchmark REST API latency against an MCP server implementation for comparison. The module is isolated with no intra-project dependencies, relying only on external libraries (FastAPI, Uvicorn, Pydantic) and local `schemas`/`session_manager` helpers.

**Public surface:**
- `RunJourneyRequest`
- `compile_journey`
- `run_journey`
- `get_journey_status`
- `health_check`
- `execute_journey_background`
- `root`

**Collaborators:**
- `schemas`
- `session_manager`

> _Evidence_: `spikes/HUB-002/rest-api/README.md:1`, `spikes/HUB-002/rest-api/requirements.txt:1`, `spikes/HUB-002/rest-api/server.py:1` (confidence 0.80)

## Module: `spikes/HUB-002/tests`
Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, exercising journey workflow operations (compile, run, status) via a `fastmcp` client. Tests cover end-to-end journey execution, server connectivity checks, session management (persistence, concurrency, isolation, multiple runs), error handling, and latency benchmarking that compares MCP tool-call overhead against equivalent REST API calls using `httpx`. The module is isolated with no internal fan-in/fan-out, functioning as a standalone verification harness for the spike.

**Public surface:**
- `test_journey_workflow`
- `test_latency_measurements`
- `test_session_management`
- `test_error_journey`
- `test_server_connection`
- `test_multiple_runs_in_session`
- `test_session_persistence`
- `test_concurrent_sessions`
- `test_session_isolation`
- `compare_compile_latency`
- `compare_run_latency`
- `compare_status_latency`
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `measure_latency`
- `main`

**Collaborators:**
- `fastmcp`
- `httpx`

> _Evidence_: `spikes/HUB-002/tests/test_client.py:1`, `spikes/HUB-002/tests/test_mcp_vs_rest_latency.py:1`, `spikes/HUB-002/tests/test_server_connection.py:1` (confidence 0.80)

## Module: `spikes/HUB-003`
Spike/POC directory for HUB-003 that prototypes a Journey Manifest Schema & Compilation system, including JSON schema validation and manifest compilation logic. Provides a top-level test runner (`run_tests.py`) that aggregates validation, compilation, and negative-case test suites from the `tests` module, along with documentation and dependency specifications for the proof-of-concept.

**Public surface:**
- `main`
- `run_tests.py`
- `README.md`
- `requirements.txt`

**Collaborators:**
- `tests`

> _Evidence_: `spikes/HUB-003/.gitignore:1`, `spikes/HUB-003/README.md:1`, `spikes/HUB-003/requirements.txt:1` (confidence 0.80)

## Module: `spikes/HUB-003/compiled_outputs`
Stores compiled JSON output artifacts produced by the HUB-003 spike, including a branching flow definition (`branching_compiled.json`), a general compiled output (`compiled.json`), and a Human-In-The-Loop compiled result (`compiled_hitl.json`). This module is isolated with no code dependencies — it serves purely as a data/artifact directory holding serialized results from spike experimentation.

**Public surface:**
- `branching_compiled.json`
- `compiled.json`
- `compiled_hitl.json`

> _Evidence_: `spikes/HUB-003/compiled_outputs/branching_compiled.json:1`, `spikes/HUB-003/compiled_outputs/compiled.json:1`, `spikes/HUB-003/compiled_outputs/compiled_hitl.json:1` (confidence 0.80)

## Module: `spikes/HUB-003/compiler`
This module implements a self-contained journey manifest compiler toolchain. It loads JSON journey manifests from disk (`loader.py`), validates them against JSON Schemas and Pydantic models (`validator.py`, `models.py`), and compiles them into normalized `CompiledJourney` graph representations after checking structural invariants like unique step IDs, valid references, reachability, and loop/human-step rules (`compiler.py`). A CLI entry point (`cli.py`) exposes validation and compilation as command-line operations emitting JSON. The graph indicates this module is isolated, so it operates as a standalone spike/prototype with no other in-repo consumers or dependencies.

**Public surface:**
- `main`
- `compile_journey`
- `CompilationError`
- `load_manifest`
- `detect_journey_type`
- `get_schema_path`
- `load_and_parse_manifest`
- `validate_manifest`
- `validate_manifest_strict`
- `ValidationError`
- `JourneyManifest`
- `JourneyStep`
- `CompiledJourney`
- `Edge`
- `StepParams`
- `StepConditions`
- `StepLoop`
- `StepHuman`

> _Evidence_: `spikes/HUB-003/compiler/__init__.py:1`, `spikes/HUB-003/compiler/cli.py:1`, `spikes/HUB-003/compiler/compiler.py:1` (confidence 0.80)

## Module: `spikes/HUB-003/manifests`
Provides example journey manifest JSON configurations for the HUB-003 spike, illustrating different workflow orchestration patterns: linear sequential steps (`linear_example.json`), conditional branching on step results (`branching_example.json`), retry/looping logic for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These serve as reference fixtures or sample inputs for a journey/workflow engine prototype and are not imported by other modules in the graph.

**Public surface:**
- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

> _Evidence_: `spikes/HUB-003/manifests/branching_example.json:1`, `spikes/HUB-003/manifests/hitl_example.json:1`, `spikes/HUB-003/manifests/linear_example.json:1` (confidence 0.80)

## Module: `spikes/HUB-003/schemas`
Provides JSON Schema definitions for validating journey manifest files across multiple journey topologies. A single base schema (`journey.base.schema.json`) establishes shared step and manifest structure, and four specialized schemas extend it to enforce topology-specific constraints: linear (task-only, no conditions/loops), branching (requires `entry`, disallows `loop`), looping (requires `entry`, permits loop configs), and human-in-the-loop (adds a `human` step kind with required human config). This module is isolated in the dependency graph and functions as a self-contained schema contract layer for journey manifest validation.

**Public surface:**
- `journey.base.schema.json`
- `journey.branching.schema.json`
- `journey.hitl.schema.json`
- `journey.linear.schema.json`
- `journey.looping.schema.json`

> _Evidence_: `spikes/HUB-003/schemas/journey.base.schema.json:1`, `spikes/HUB-003/schemas/journey.branching.schema.json:1`, `spikes/HUB-003/schemas/journey.hitl.schema.json:1` (confidence 0.80)

## Module: `spikes/HUB-003/temporal_executor`
This module implements a Temporal-based workflow executor that runs compiled journey manifests as durable workflows. It defines the `JourneyWorkflow` orchestrator, activity implementations (tool execution, human-in-the-loop approval, error handling), a client/worker lifecycle wrapper, and a CLI entry point. It is a self-contained spike (isolated in the dependency graph) that consumes compiled manifests (referenced via `compiler.compiler` in the example script) and turns them into executable Temporal workflows supporting sequential steps, loops, conditional branches, and HITL approvals.

**Public surface:**
- `JourneyWorkflow`
- `JourneyExecutor`
- `run_journey_from_file`
- `start_worker`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `TemporalConfig`
- `main`

**Collaborators:**
- `temporalio (Temporal SDK)`
- `compiler (journey manifest compiler, used by example_usage.py)`

> _Evidence_: `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md:1`, `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md:1`, `spikes/HUB-003/temporal_executor/README.md:1` (confidence 0.80)

## Module: `spikes/HUB-003/tests`
Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. It exercises positive compilation across example manifests (`test_compilation.py`), schema validation of all example manifests (`test_validation.py`), negative-case error detection like duplicate step IDs and invalid references (`test_negative_cases.py`), and offers a CLI utility for ad-hoc manifest validation and compilation (`test_manifest.py`). The module is marked isolated in the dependency graph, so it stands alone as the verification harness for the sibling `compiler` package (invoking `compiler.compiler` and `compiler.validator`) without being consumed by other modules.

**Public surface:**
- `test_compile_all`
- `test_all_manifests`
- `test_duplicate_step_ids`
- `test_invalid_step_reference`
- `test_missing_human_role`
- `test_invalid_loop_max_iterations`
- `test_invalid_entry_step`
- `run_all_negative_tests`
- `create_temp_manifest`
- `print_validation_results`
- `print_compilation_results`
- `save_compiled_output`
- `main`

**Collaborators:**
- `compiler.compiler`
- `compiler.validator`

> _Evidence_: `spikes/HUB-003/tests/__init__.py:1`, `spikes/HUB-003/tests/test_compilation.py:1`, `spikes/HUB-003/tests/test_manifest.py:1` (confidence 0.80)

## Module: `spikes/HUB-004`
Isolated spike (HUB-004) that validates Apache Kafka as the event backbone for the manifest event system. It provides a self-contained local development environment via `docker-compose-kafka.yaml` (Zookeeper, Kafka broker, Schema Registry, Kafka UI), centralized connection settings in `KafkaConfig`, topic design documentation establishing `skyhigh.manifest.events.v1` as the single active topic, and experiments around correlation ID propagation and Avro schema registry integration for event versioning.

**Public surface:**
- `KafkaConfig`
- `skyhigh.manifest.events.v1`

> _Evidence_: `spikes/HUB-004/README.md:1`, `spikes/HUB-004/TOPIC_DESIGN.md:1`, `spikes/HUB-004/config.py:1` (confidence 0.80)

## Module: `spikes/HUB-004/consumer`
Provides a Kafka-based Control Tower consumer for the HUB-004 spike that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), functioning as a standalone spike artifact.

**Public surface:**
- `ControlTowerConsumer`
- `main`

> _Evidence_: `spikes/HUB-004/consumer/__init__.py:1`, `spikes/HUB-004/consumer/control_tower_consumer.py:1` (confidence 0.80)

## Module: `spikes/HUB-004/producer`
Provides a Kafka producer for publishing manifest events (journey and step events) to a Kafka topic with Avro serialization backed by a schema registry. Handles schema loading, tenant/journey/step-based partitioning, and payload normalization. This module appears to be an isolated spike (no fan-in/fan-out in the graph), likely serving as a proof-of-concept for HUB-004.

**Public surface:**
- `KafkaProducer`
- `get_kafka_producer`

**Collaborators:**
- `kafka.config`
- `confluent_kafka`

> _Evidence_: `spikes/HUB-004/producer/__init__.py:1`, `spikes/HUB-004/producer/kafka_producer.py:1` (confidence 0.80)

## Module: `spikes/HUB-004/schemas`
Defines Avro schemas for event contracts used in a workflow/journey tracking system. Provides three record types: `JourneyEvent` for journey-level events, `StepEvent` for step-level execution events with tracing metadata, and `ManifestEvent` as a unified schema encompassing both journey and step event fields. These schemas serve as the wire-format contracts for event serialization and distributed observability. The module is isolated in the dependency graph, suggesting it functions as a standalone schema definition artifact consumed by external producers/consumers (likely via Avro tooling or a schema registry) rather than being imported by other code in this spike.

**Public surface:**
- `JourneyEvent`
- `StepEvent`
- `ManifestEvent`

> _Evidence_: `spikes/HUB-004/schemas/journey_event.avsc:1`, `spikes/HUB-004/schemas/manifest_event.avsc:1`, `spikes/HUB-004/schemas/step_event.avsc:1` (confidence 0.80)

## Module: `spikes/HUB-004/scripts`
Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike: creating the `skyhigh.manifest.events.v1` topic with the desired partition and retention configuration, and registering the corresponding Avro schema (`manifest_event.avsc`) with the Confluent Schema Registry under the `-value` subject. This module is isolated in the dependency graph and serves as a one-shot setup utility for the spike environment.

**Public surface:**
- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`
- `skyhigh.manifest.events.v1`

**Collaborators:**
- `Kafka broker (kafka-topics CLI)`
- `Schema Registry REST API`
- `manifest_event.avsc`

> _Evidence_: `spikes/HUB-004/scripts/create_topics.sh:1`, `spikes/HUB-004/scripts/register_schemas.sh:1` (confidence 0.80)

## Module: `spikes/HUB-004/tests`
Provides integration tests for the HUB-004 spike's Kafka messaging layer, exercising the `kafka_producer` and `control_tower_consumer` components to verify end-to-end event production and consumption, correlation ID propagation, and latency requirements for manifest events. This module is isolated (no fan-in/fan-out in the graph) and functions as a standalone test suite for the spike.

**Collaborators:**
- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

> _Evidence_: `spikes/HUB-004/tests/test_kafka_integration.py:1` (confidence 0.80)

## Module: `spikes/HUB-006`
Provides the top-level scaffolding and deployment configuration for the HUB-006 Integration Hub spike, including Docker containerization (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`), version control hygiene (`.gitignore`), architectural documentation (`sequencediagram.md`, `shim.drawio`), and a consolidated test runner (`run_tests.py`) that orchestrates connector test suites for Salesforce, ServiceNow, and Zendesk by composing test cases from the `tests` module and exporting audit events.

**Public surface:**
- `print_banner`
- `run_all_tests`
- `run_specific_connector`

**Collaborators:**
- `tests`

> _Evidence_: `spikes/HUB-006/.dockerignore:1`, `spikes/HUB-006/.env.example:1`, `spikes/HUB-006/.gitignore:1` (confidence 0.80)

## Module: `spikes/HUB-006/audit`
Provides a centralized audit logging subsystem for the HUB-006 spike, responsible for capturing, storing, and reporting security boundary events across the Integration Hub for regulatory compliance and threat tracking. The package exposes its functionality via `audit_service`, offering event type classification and a service interface to record auditable actions. It is currently isolated in the module graph, indicating it is a self-contained utility not yet wired into other modules.

**Public surface:**
- `AuditEventType`
- `AuditService`

> _Evidence_: `spikes/HUB-006/audit/__init__.py:1`, `spikes/HUB-006/audit/audit_service.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/config`
Provides centralized configuration management for connector settings within the HUB-006 spike, loading connector-specific configuration (authentication strategies, filtering rules, rate limits, JWKS settings) from JSON files and exposing a queryable interface via `ConfigManager`. The package `__init__` re-exports `config_manager` as the module's public entry point. This module is isolated in the current dependency graph with no known internal collaborators.

**Public surface:**
- `config_manager`
- `ConfigManager`

> _Evidence_: `spikes/HUB-006/config/__init__.py:1`, `spikes/HUB-006/config/config_manager.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/connectors`
Provides mock enterprise SaaS connector implementations (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, simulating third-party API operations such as CRM queries, ITSM incident/change management, and support ticket handling. Each connector performs token-based authentication and emits audit events via a shared `audit` module, serving as scaffolding for POC/testing without hitting real external systems. The module is currently isolated in the dependency graph, indicating it stands alone as a spike prototype.

**Public surface:**
- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`

**Collaborators:**
- `audit`

> _Evidence_: `spikes/HUB-006/connectors/__init__.py:1`, `spikes/HUB-006/connectors/salesforce_connector.py:1`, `spikes/HUB-006/connectors/servicenow_connector.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/gateway`
Implements the connector gateway package for the HUB-006 spike, exposing a `ConnectorGateway` that coordinates connector invocations with governance controls — residency verification, OPA policy enforcement, authentication shim preparation, audit trail emission, and response filtering. The package `__init__` re-exports the gateway module as the public entry point. Per the graph block, this module is currently isolated (no tracked fan-in or fan-out), suggesting it is a standalone spike prototype not yet wired into the broader system.

**Public surface:**
- `connector_gateway`
- `ConnectorGateway`

**Collaborators:**
- `audit`
- `policy`
- `shim`
- `connectors`

> _Evidence_: `spikes/HUB-006/gateway/__init__.py:1`, `spikes/HUB-006/gateway/connector_gateway.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/hub`
This module provides the core integration hub orchestration layer, exposing the `IntegrationHub` class which manages workflow runs by generating unique run identifiers, tracking execution state, coordinating connector step execution through a gateway, and emitting audit events during workflow lifecycle. The package's `__init__.py` re-exports the hub API from `integration_hub`. The module appears to be isolated in the dependency graph (likely a spike/prototype), though its implementation references `audit` and `gateway` collaborators for cross-cutting concerns.

**Public surface:**
- `IntegrationHub`

**Collaborators:**
- `audit`
- `gateway`

> _Evidence_: `spikes/HUB-006/hub/__init__.py:1`, `spikes/HUB-006/hub/integration_hub.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/policy`
Provides an authorization policy engine module implementing deny-by-default access control via an OPA (Open Policy Agent) style evaluator. It exposes policy decision primitives for validating tenant operations against connector access, operations, regions, and data classifications. The module is currently isolated in the dependency graph with no internal consumers or dependencies.

**Public surface:**
- `opa_engine`
- `PolicyDecision`
- `OPAPolicyEngine`

> _Evidence_: `spikes/HUB-006/policy/__init__.py:1`, `spikes/HUB-006/policy/opa_engine.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/shim`
Implements a security shim that sits between the hub and external connectors, mediating authentication, request validation, and response sanitization. It generates tokens for multiple auth strategies (OAuth, API keys, JWT), filters PII from responses using configurable patterns, and performs defense-in-depth threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking) with threat scoring. All security boundary crossings emit audit events. It composes configuration from the `config` module while integrating internal helpers for vault access, auditing, and threat validation.

**Public surface:**
- `ConfigurableResponseFilter`
- `AuthStrategyHandler`
- `AuthShim`
- `ThreatLevel`
- `ThreatValidator`

**Collaborators:**
- `config`

> _Evidence_: `spikes/HUB-006/shim/__init__.py:1`, `spikes/HUB-006/shim/auth_shim.py:1`, `spikes/HUB-006/shim/threat_validator.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/tests`
Provides the integration and unit test suite for the HUB-006 security spike, validating end-to-end behavior across the hub, gateway, vault, policy, audit, and shim components. Tests cover token exchange, policy enforcement, response/PII filtering, audit trail emission, data residency, threat validation (SQL injection, XSS, path traversal, rate limiting), and connector-specific flows for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, indicating it is a leaf test package that exercises the spike's runtime modules without being imported by them.

**Public surface:**
- `TestTokenExchange`
- `TestPolicyEnforcement`
- `TestResponseFiltering`
- `TestAuditTrail`
- `TestResidency`
- `TestSalesforceOAuthPassword`
- `TestSalesforceAuditTrail`
- `TestSalesforceQueryOperations`
- `TestServiceNowAPIKey`
- `TestServiceNowPIIFiltering`
- `TestServiceNowAuditTrail`
- `TestServiceNowConfiguration`
- `TestThreatValidation`
- `TestZendeskOAuthJWT`
- `TestZendeskPIIFiltering`
- `TestZendeskAuditTrail`
- `TestZendeskJWTConfiguration`
- `run_tests`
- `run_salesforce_tests`
- `run_servicenow_tests`

**Collaborators:**
- `hub`
- `gateway`
- `vault`
- `policy`
- `audit`
- `shim`

> _Evidence_: `spikes/HUB-006/tests/__init__.py:1`, `spikes/HUB-006/tests/test_hub_006.py:1`, `spikes/HUB-006/tests/test_salesforce.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001`
Contains a technical spike (SHARED-001) exploring multi-region data residency patterns to ensure tenant data remains within designated geographic regions for compliance. Provides configuration loading via `config.py`, dependency specification, and a consolidated test runner (`run_all_tests.py`) that orchestrates region routing, data residency, global metadata, and end-to-end test suites from the `tests` module.

**Public surface:**
- `run_all_tests`

**Collaborators:**
- `tests`

> _Evidence_: `spikes/SHARED-001/.gitignore:1`, `spikes/SHARED-001/README.md:1`, `spikes/SHARED-001/config.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/api`
Provides the HTTP entry point for the SHARED-001 spike: a FastAPI application exposing REST endpoints for multi-region tenant data access, metadata lookup, regional tenant listing, and cross-region access testing. It orchestrates request handling by composing regional routing, region-specific data stores, access enforcement, and global metadata services, pulling runtime settings from `config`.

**Public surface:**
- `app`
- `TenantDataRequest`
- `TenantDataResponse`
- `root`
- `get_tenant_data`
- `get_tenant_metadata`
- `get_tenants_in_region`
- `test_cross_region_access`

**Collaborators:**
- `config`
- `router.region_router`
- `regions.region_factory`
- `enforcement.region_enforcement`
- `metadata.global_metadata`

> _Evidence_: `spikes/SHARED-001/api/__init__.py:1`, `spikes/SHARED-001/api/main.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/enforcement`
Enforces regional data residency and access control policies for tenants, validating that tenant operations occur within their designated region and blocking unauthorized cross-region data access. Composes configuration data from the `config` module and coordinates with region routing logic to apply geographic data boundary rules.

**Public surface:**
- `validate_tenant_region`
- `can_access_tenant_data`
- `block_cross_region_access`

**Collaborators:**
- `config`
- `router.region_router`

> _Evidence_: `spikes/SHARED-001/enforcement/__init__.py:1`, `spikes/SHARED-001/enforcement/region_enforcement.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/metadata`
Provides a global metadata store module for tenant configuration management across regions. It exposes centralized access to tenant-to-region mappings and related configuration, sourcing its initialization data from the `config` module's TENANT_REGION_MAPPING.

**Public surface:**
- `GlobalMetadataStore`

**Collaborators:**
- `config`

> _Evidence_: `spikes/SHARED-001/metadata/__init__.py:1`, `spikes/SHARED-001/metadata/global_metadata.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/regions`
Provides regional data store implementations for tenant data, with separate mock stores for EU, US, and Asia Pacific regions. Exposes a factory function (`get_region_store`) that maps region identifiers to their corresponding region store instances, enabling region-aware tenant data operations (store, retrieve, existence check, list). This module is currently isolated in the dependency graph.

**Public surface:**
- `APRegion`
- `EURegion`
- `USRegion`
- `get_region_store`

> _Evidence_: `spikes/SHARED-001/regions/__init__.py:1`, `spikes/SHARED-001/regions/ap_region.py:1`, `spikes/SHARED-001/regions/eu_region.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/router`
Provides region-based routing logic for multi-tenant requests, mapping tenant IDs to regional endpoints and validating region identifiers. Depends on the `config` module (per the graph's fan_out) to obtain tenant-to-region mappings and regional configuration. Currently has no fan-in consumers within the analyzed graph, suggesting it is an entry-point or standalone spike component.

**Public surface:**
- `get_region_for_tenant`
- `route_request`
- `is_valid_region`
- `get_all_tenants_for_region`

**Collaborators:**
- `config`

> _Evidence_: `spikes/SHARED-001/router/__init__.py:1`, `spikes/SHARED-001/router/region_router.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/tests`
This module contains the test suite for the SHARED-001 spike, validating region-based tenant routing and data residency enforcement. It exercises four main areas: global metadata lookup (`test_global_metadata`), region routing of tenant requests (`test_region_routing`), data residency and cross-region access controls (`test_data_residency`), and end-to-end integration flows combining routing, enforcement, and metadata (`test_end_to_end`). The graph indicates this module is isolated in the dependency graph (likely because the tests import sibling spike code via `sys.path` manipulation rather than as a proper package), but at runtime it exercises the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components of the spike.

**Public surface:**
- `test_data_residency`
- `test_end_to_end`
- `test_global_metadata`
- `test_region_routing`

**Collaborators:**
- `router.region_router`
- `regions.region_factory`
- `enforcement.region_enforcement`
- `metadata.global_metadata`

> _Evidence_: `spikes/SHARED-001/tests/__init__.py:1`, `spikes/SHARED-001/tests/test_data_residency.py:1`, `spikes/SHARED-001/tests/test_end_to_end.py:1` (confidence 0.80)

## Module: `spikes/SHARED-002`
Provides a self-contained local development environment spike (SHARED-002/SHARED-004) that stands up the full application stack via Docker Compose, including the `hub` and `memory` application services alongside supporting infrastructure (`postgres`, `redis`, `kafka`, `temporal`, `temporal-ui`, `vector-store`, `opa`, `keycloak`). Documented via README to enable developers to run the entire system locally with hot reload. This is an isolated module with no code-level dependencies on or from other modules in the graph.

**Public surface:**
- `docker-compose.yml`
- `hub`
- `memory`
- `postgres`
- `redis`
- `kafka`
- `temporal`
- `temporal-ui`
- `vector-store`
- `opa`
- `keycloak`

> _Evidence_: `spikes/SHARED-002/README.md:1`, `spikes/SHARED-002/docker-compose.yml:1` (confidence 0.80)

## Module: `spikes/SHARED-002/configs`
Holds sample configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file that models a journey request payload (tenant identifier, action type, and message/timestamp fields) usable for manual testing or as a reference request shape. The module is isolated in the dependency graph, indicating it is consumed externally (e.g., via CLI invocation or manual loading) rather than imported by other Python modules.

**Public surface:**
- `sample_journey.json`

> _Evidence_: `spikes/SHARED-002/configs/sample_journey.json:1` (confidence 0.80)

## Module: `spikes/SHARED-002/configs/opa`
Provides the Open Policy Agent (OPA) authorization policy configuration for a local development environment. The `policy.rego` file defines an `allow` rule that unconditionally permits all requests, serving as a permissive baseline policy for spike/development scenarios where real authorization enforcement is not required. This module is isolated with no inter-module dependencies.

**Public surface:**
- `allow`

> _Evidence_: `spikes/SHARED-002/configs/opa/policy.rego:1` (confidence 0.80)

## Module: `spikes/SHARED-002/scripts`
Provides cross-platform convenience scripts (PowerShell and Bash variants) to launch the local development environment for the SHARED-002 spike by invoking `docker compose` from the project root. This module is an isolated tooling helper with no code-level dependencies on other modules in the repository.

**Public surface:**
- `run_local.ps1`
- `run_local.sh`

**Collaborators:**
- `docker`
- `docker-compose`

> _Evidence_: `spikes/SHARED-002/scripts/run_local.ps1:1`, `spikes/SHARED-002/scripts/run_local.sh:1` (confidence 0.80)

## Module: `spikes/SHARED-002/services`
Declares Python runtime dependencies for the FastAPI-based services in the SHARED-002 spike, pinning versions of `fastapi`, `uvicorn`, `httpx`, and `pydantic` needed to run and develop the service layer. This module is isolated in the dependency graph (no internal fan-in or fan-out) and functions purely as a package manifest.

**Public surface:**
- `requirements.txt`

> _Evidence_: `spikes/SHARED-002/services/requirements.txt:1` (confidence 0.80)

## Module: `spikes/SHARED-002/services/hub`
Provides the `hub` microservice — a FastAPI application exposing a POST endpoint that receives `JourneyRequest` payloads and orchestrates journeys by forwarding data via `httpx` to a downstream memory service. Packaged as a container via a `Dockerfile` (Python 3.12-slim, uvicorn on port 8080 with hot reload). The dependency graph shows this module as isolated with no in-repo fan-in or fan-out, so it interacts with peer services only over HTTP at runtime.

**Public surface:**
- `app`
- `JourneyRequest`
- `run_journey`

> _Evidence_: `spikes/SHARED-002/services/hub/Dockerfile:1`, `spikes/SHARED-002/services/hub/main.py:1` (confidence 0.80)

## Module: `spikes/SHARED-002/services/memory`
Provides a minimal containerized FastAPI microservice for storing tenant-scoped memory/action payloads in an in-memory store. Exposes a REST endpoint on port 8081 via uvicorn, packaged as a Docker image for isolated deployment. Currently operates as a standalone module with no inter-module dependencies within the codebase.

**Public surface:**
- `app`
- `store_memory`
- `StoreRequest`

> _Evidence_: `spikes/SHARED-002/services/memory/Dockerfile:1`, `spikes/SHARED-002/services/memory/main.py:1` (confidence 0.80)

## Module: `src/execution_service`
Bootstraps and exposes the execution service application, wiring together FastAPI routers (context, execute, health, input, journeys, planning, steps, stream) with Temporal SDK clients/workers and the journey store. Manages the lifecycle of the service by initializing shared Temporal clients, starting workers, and coordinating startup/shutdown of workflow and journey storage connections. Serves as the composition root that external hosts invoke to run the execution service.

**Public surface:**
- `get_shared_temporal_sdk_client`
- `get_all_routers`
- `bootstrap_execution_service`
- `shutdown_execution_service`

**Collaborators:**
- `execution_service.routers.context`
- `execution_service.routers.execute`
- `execution_service.routers.health`
- `execution_service.routers.input`
- `execution_service.routers.journeys`
- `execution_service.routers.planning`
- `execution_service.routers.steps`
- `execution_service.routers.stream`
- `execution_service.core.temporal_client`
- `execution_service.core.worker`

> _Evidence_: `src/execution_service/__init__.py:1`, `src/execution_service/app.py:1` (confidence 0.80)

## Module: `src/execution_service/core`
Provides the core Temporal integration layer for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey lifecycle state (planning, execution, step results, HITL), a `ExecutionServiceTemporalClient` wrapper that orchestrates journey and execution workflows (create/update/cancel, signals, queries, plan approval, state sync), and an `ExecutionServiceWorker` that spawns and manages Temporal workers on journey-store and per-tenant execution task queues. The package uses lazy `__getattr__` imports to keep the Temporal workflow sandbox import footprint minimal and deterministic. It appears isolated in the current graph but internally composes `execution_service.executor` components (normalizer, workflow, caller_token_store) and the shared `services.temporal_service.client`.

**Public surface:**
- `JourneyStoreWorkflow`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`

**Collaborators:**
- `execution_service.executor.normalizer`
- `execution_service.executor.temporal.workflow`
- `execution_service.executor.caller_token_store`
- `services.temporal_service.client`
- `temporalio`

> _Evidence_: `src/execution_service/core/__init__.py:1`, `src/execution_service/core/journey_store_workflow.py:1`, `src/execution_service/core/temporal_client.py:1` (confidence 0.80)

## Module: `src/execution_service/executor`
This module implements the Journey Executor, a sequential execution engine responsible for running agent-matched journey plans in the execution service. It normalizes agent-matching payloads into ordered executable plans, resolves step dependencies, and executes each step through a three-tier strategy (MCP tool chains, direct agent API calls, or LLM fallback). It manages authentication for agent/marketplace calls (JWT, OAuth2, API keys, token exchange), detects and handles Human-in-the-Loop (HITL) scenarios with checkpoint rehydration for Temporal workflow resumption, matches workflow steps to MCP tools both statically and via LLM-driven semantic matching, and streams real-time execution progress as Server-Sent Events (SSE) to clients. The graph indicates it is isolated (no recorded fan-in/fan-out at the module boundary), suggesting it is accessed via lazy imports from higher-level workflow entry points not captured in the dependency graph.

**Public surface:**
- `NormalizedStep`
- `NormalizedPlan`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `ExecutionResult`
- `ExecutionStatus`
- `StepEventType`
- `HITLToolResponse`
- `PlanNormalizer`
- `Activity`
- `ExecuteStepActivity`
- `StepExecutor`
- `ExecutionOrchestrator`
- `HITLDetector`
- `HITLScenario`

**Collaborators:**
- `core.mcp_connector`
- `core.mcp_executor`
- `core.a2a_caller`
- `models.chat_completion`
- `models.tenant_config`
- `models.agent_registry`
- `services.agent_registry_service`
- `helpers.event_builder`
- `utils.control_team_event_emitter`

> _Evidence_: `src/execution_service/executor/__init__.py:1`, `src/execution_service/executor/README.md:1`, `src/execution_service/executor/activity.py:1` (confidence 0.80)

## Module: `src/execution_service/executor/temporal`
Implements the Temporal-backed execution backend for the execution service, providing durable, distributed workflow orchestration for journey plan execution and planning lifecycles. This module composes a full Temporal integration: workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) that manage step execution with concurrency limits, DAG-based dependency resolution, HITL gates, and approval flows; activities (`resolve_and_execute_step`) that bridge Temporal to the executor's step logic and tenant/agent resolution; a tenant-isolated client (`ExecutorTemporalClient`) for starting workflows and sending signals; an embedded worker (`EmbeddedTemporalWorker`) running in-process with per-tenant task queues; a streaming helper (`TemporalExecutionStreamHelper`) that bridges Temporal events to SSE; and supporting utilities for DAG analysis, error classification, HITL handling, and tool execution orchestration.

**Public surface:**
- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `resolve_and_execute_step`
- `ExecutorTemporalClient`
- `TemporalExecutionStreamHelper`
- `EmbeddedTemporalWorker`
- `HITLHandler`
- `ToolExecutionHandler`
- `ensure_sequential_deps`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `classify_step_failure`

**Collaborators:**
- `execution_service.executor.activity`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.executor.presigned_url_fetcher`
- `execution_service.repositories.agent_registry_repository`
- `execution_service.repositories.tenant_config_repository`
- `execution_service.app`
- `services.temporal_service`
- `helpers.event_builder`

> _Evidence_: `src/execution_service/executor/temporal/__init__.py:1`, `src/execution_service/executor/temporal/README.md:1`, `src/execution_service/executor/temporal/activities.py:1` (confidence 0.80)

## Module: `src/execution_service/models`
Defines Pydantic request and response models for the execution service's REST API, providing the schema layer for journey lifecycle operations (create, update, execute, cancel), state and payload queries, step result retrieval, and input signal submission. This module is isolated in the dependency graph, serving as a standalone data contract definition consumed by API handlers.

**Public surface:**
- `CreateJourneyRequest`
- `UpdateJourneyRequest`
- `ExecuteJourneyRequest`
- `SendJourneyInputRequest`
- `UpdateStepOutputRequest`
- `CreateJourneyResponse`
- `UpdateJourneyResponse`
- `JourneyStateResponse`
- `JourneyPayloadResponse`
- `StepResultResponse`
- `CancelJourneyResponse`
- `SendInputResponse`

> _Evidence_: `src/execution_service/models/requests.py:1`, `src/execution_service/models/responses.py:1` (confidence 0.80)

## Module: `src/execution_service/repositories`
Provides a repository layer for agent registry persistence within the execution service, exposing CRUD operations and queries over agent configurations. Supports a dual-mode backend that switches between PostgreSQL (via `tenantconfig.database`) and a JSON file-based mock store depending on environment configuration. Currently isolated in the module graph, so it is not yet wired into other modules but is intended to be consumed by execution-service components needing agent registry access.

**Public surface:**
- `AgentRegistryRepository`
- `_record_to_agent`

**Collaborators:**
- `models.agent_registry`
- `tenantconfig.database`

> _Evidence_: `src/execution_service/repositories/agent_registry_repository.py:1` (confidence 0.80)

## Module: `src/execution_service/routers`
Defines the FastAPI HTTP/SSE API layer for the Execution Service, exposing REST endpoints for the full journey execution lifecycle: journey CRUD (`journeys.py`), plan attachment and approval workflow (`planning.py`), step result retrieval and updates (`steps.py`), human-in-the-loop input/approval/control signals (`input.py`), workflow context aggregation for LLM Q&A (`context.py`), health checks (`health.py`), and two SSE streaming endpoints — one that initiates execution via a Temporal client and streams events (`execute.py`), and one read-only observer stream (`stream.py`). Routers validate requests, delegate to the `journey_store` service and Temporal execution client, inject user context into steps, and format workflow events for real-time client consumption.

**Public surface:**
- `router`
- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `execute_journey_stream`
- `stream_journey_events`
- `send_journey_input`
- `get_workflow_context`
- `get_step_result`
- `update_step_output`
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `health_check`

**Collaborators:**
- `execution_service.services.journey_store`
- `execution_service.core.temporal_client`
- `execution_service.models.requests`
- `execution_service.models.responses`
- `execution_service.utils.validation`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `utils.control_team_event_emitter`
- `auth`

> _Evidence_: `src/execution_service/routers/context.py:1`, `src/execution_service/routers/execute.py:1`, `src/execution_service/routers/health.py:1` (confidence 0.80)

## Module: `src/execution_service/services`
Provides the service layer for journey lifecycle management within the execution service, exposing operations for creating, updating, cancelling, and retrieving journey state. Delegates persistence and orchestration to a Temporal workflow-based backend via `execution_service.core.temporal_client`. Currently isolated in the module dependency graph with no recorded fan-in or fan-out.

**Public surface:**
- `JourneyStoreService`

**Collaborators:**
- `execution_service.core.temporal_client`

> _Evidence_: `src/execution_service/services/journey_store.py:1` (confidence 0.80)

## Module: `src/execution_service/utils`
Provides shared utility helpers for the execution service, primarily HTTP header validation for tracing and caller identification. Exposes validators that enforce UUID formats for `trace_id`/`transaction_id` and alphanumeric format for `product_caller`, raising `HTTPException` on invalid input. Currently isolated in the module dependency graph (no fan-in or fan-out), suggesting it is either unused or consumed dynamically.

**Public surface:**
- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

> _Evidence_: `src/execution_service/utils/__init__.py:1`, `src/execution_service/utils/__init__.py:1`, `src/execution_service/utils/__init__.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub`
Serves as the top-level package and FastAPI application entry point for the Reinvention AI Integration Hub. It bootstraps the web server (`app.py`), configures CORS middleware, mounts routers for chat, evaluation, health, models, and agents, runs Alembic database migrations at startup, initializes downstream services (execution service, agent registry, Redis LLM cache), and installs global exception handlers. This module is the composition root that wires routers, services, and tenant database configuration together for the integration hub.

**Public surface:**
- `app`

**Collaborators:**
- `routers.chat`
- `routers.evaluation`
- `routers.health`
- `routers.models`
- `routers.agents`
- `execution_service.app`
- `services.execution_service_client`
- `services.agent_registry_service`
- `services.redis_llm_cache_service`
- `utils.control_team_event_emitter`

> _Evidence_: `src/reinvention_ai_integration_hub/__init__.py:1`, `src/reinvention_ai_integration_hub/app.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/agent_matching`
Provides agent matching capabilities that assign the most suitable agents to workflow steps. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and offers two matching strategies: a two-stage `HybridAgentMatcher` that combines LLM-based skill inference with A2A capability matching, and a `SingleShotAgentMatcher` that sends the full agent catalogue and all steps to an LLM in a single call for simultaneous skill inference and ranking with fallback and dependency resolution. Depends on the A2A client, MCP connector, agent registry models/services, tenant configuration, and prompt templates for skill inference and agent ranking.

**Public surface:**
- `WorkflowStep`
- `RankedAgent`
- `StepAgentMatch`
- `HybridAgentMatcherError`
- `HybridAgentMatcherResult`
- `HybridAgentMatcher`
- `AgentMatch`
- `SingleShotAgentMatcher`
- `SingleShotAgentMatcherError`

**Collaborators:**
- `agent_matching.a2a.a2a_client_agent`
- `core.mcp_connector`
- `models.agent_registry`
- `models.chat_completion`
- `repositories.tenant_config_repository`
- `services.agent_registry_service`
- `prompts.skill_inference`
- `prompts.agent_ranking`

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:1`, `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py:1`, `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/agent_matching/a2a`
This module implements the Agent-to-Agent (A2A) protocol infrastructure for discovering, matching, and delegating tasks to remote agents. It exposes a `DiscoveryService` (via `AgentCardService`) for publishing A2A-compliant agent cards and matching agents by skills/capabilities, an `A2AClientAgent` for delegating tasks and tracking their lifecycle over HTTP, and an `A2ASDKAdapter` for bidirectional conversion between the project's custom `a2a_protocol` models and the official `a2a-sdk` types. The graph indicates it is currently isolated (no fan-in/fan-out), suggesting it is a self-contained integration surface intended to be consumed by higher-level orchestration layers or exposed via FastAPI endpoints.

**Public surface:**
- `DiscoveryService`
- `A2AClientAgent`
- `A2ASDKAdapter`
- `AgentCardService`
- `SkillMatchRequest`
- `SkillMatchResult`
- `TaskPriority`
- `TaskRequirements`
- `AgentMatch`
- `DelegatedTask`
- `A2AClientAgentError`
- `TaskDelegationError`
- `get_a2a_client_agent`
- `get_sdk_adapter`
- `get_agent_card_service`
- `get_well_known_agent_card`
- `get_agent_card_litellm`
- `discover_agents`
- `get_agent_card_by_id`
- `get_agent_skills`

**Collaborators:**
- `models.a2a_protocol`
- `models.agent_registry`
- `services.agent_registry_service`
- `a2a.client (a2a-sdk)`
- `a2a.types (a2a-sdk)`
- `agent_matching.single_shot_agent_matcher`

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py:1`, `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:1`, `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/auth`
Provides authentication and authorization infrastructure for the integration hub, centered on Keycloak-based JWT validation. It exposes a FastAPI dependency (`get_token_claims`) that validates Bearer tokens, extracts verified claims into a `TokenClaims` dataclass, and seeds request-scoped event context, with an optional bypass when Keycloak is disabled. The `keycloak` submodule handles low-level concerns: JWT signature verification against JWKS, OAuth 2.0 Token Exchange (RFC 8693) for acting on behalf of users, and permission checks via role inspection or Keycloak's Decision API. This module is currently isolated in the dependency graph but is designed to be consumed by FastAPI route handlers throughout the hub.

**Public surface:**
- `TokenClaims`
- `get_token_claims`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

**Collaborators:**
- `fastapi`
- `fastapi.security`
- `PyJWT`
- `requests`
- `utils.control_team_event_emitter`

> _Evidence_: `src/reinvention_ai_integration_hub/auth/__init__.py:1`, `src/reinvention_ai_integration_hub/auth/dependency.py:1`, `src/reinvention_ai_integration_hub/auth/keycloak.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/core`
Implements the core agentic orchestration engine of the AI integration hub. Runs multi-turn LLM conversation loops (`AgenticOrchestrator`) that discover tools, sanitize messages, and route chat completions through an MCP (Model Context Protocol) backend via `MCPConnector`, execute tool calls through `MCPExecutor` and `ToolCallHandler` (including approval gating), and load prompt/skill content through `SkillsLoader`. Also provides adjacent capabilities for agent-to-agent JSON-RPC calls (`A2ACaller`), plan validation (`PlanValidator`), workflow state transitions (`WorkflowStateMachine`), and SSE-based planning lifecycle events (`AgentActivityEmitter`). The module is currently isolated in the dependency graph (no fan-in/fan-out recorded), but internally its submodules compose together to form the runtime backbone that higher-level API/service layers would consume.

**Public surface:**
- `AgenticOrchestrator`
- `MCPConnector`
- `get_tool_server_map`
- `MCPExecutor`
- `ToolCallHandler`
- `generate_tool_description`
- `A2ACaller`
- `fetch_agent_card`
- `call_a2a_jsonrpc`
- `build_message_params`
- `build_task_params`
- `A2ACallerError`
- `A2ACardResolutionError`
- `A2ASkillNotFoundError`
- `A2AJsonRpcError`
- `SkillsLoader`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `get_all_skills_combined`

**Collaborators:**
- `models.chat_completion`
- `models.tenant_config`
- `models.planning`
- `services.agent_registry_service`
- `helpers.claude_skill_loader`

> _Evidence_: `src/reinvention_ai_integration_hub/core/__init__.py:1`, `src/reinvention_ai_integration_hub/core/a2a_caller.py:1`, `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/executor`
Provides tool-matching logic that maps multi-step LLM-generated workflow plans to concrete MCP (Model Context Protocol) tool invocations. Exposes both a hardcoded matcher tailored for market-research demo scenarios and a dynamic LLM-driven matcher for general workflows, serving as the execution-planning layer that bridges high-level plans and callable MCP tools. The module is currently isolated in the dependency graph with no known internal consumers or dependents.

**Public surface:**
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

**Collaborators:**
- `core.mcp_connector`
- `models.chat_completion`

> _Evidence_: `src/reinvention_ai_integration_hub/executor/__init__.py:1`, `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/helpers`
Provides shared helper utilities for the reinvention AI integration hub, including SSE stream response formatting and enrichment (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), fluent metadata construction (`MetadataBuilder`), Claude Agent Skill loading with front-matter parsing and hot-reload (`ClaudeSkillLoader`), stateless journey context extraction from conversation history (`JourneyContextTracker`), and a standalone script for populating marketplace metadata for agents in the database (`MarketplaceInfoPopulator`). These helpers form the reusable formatting, metadata, event, and skill-loading substrate consumed across the hub's streaming and journey execution flows.

**Public surface:**
- `StreamResponseBuilder`
- `ResponseFormat`
- `StreamContext`
- `summarize_thinking`
- `EventBuilder`
- `EventMapper`
- `JourneyEventType`
- `StepEventType`
- `TaskType`
- `TaskResponse`
- `create_step_event`
- `MetadataBuilder`
- `MetadataContext`
- `build_metadata`
- `ClaudeSkillLoader`
- `parse_front_matter`
- `get_skill_set`
- `load_journey_builder_skill`
- `load_ask_mode_skill`
- `JourneyContextTracker`

**Collaborators:**
- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

> _Evidence_: `src/reinvention_ai_integration_hub/helpers/__init__.py:1`, `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:1`, `src/reinvention_ai_integration_hub/helpers/event_builder.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/models`
Central Pydantic data-model layer for the Reinvention AI Integration Hub, defining schemas for multi-tenant configuration, chat completions with agentic/MCP tool support, agent registration under the A2A Protocol v1.0, agent-to-agent messaging and discovery, workflow planning lifecycle (from creation through validation, approval, and execution), evaluation results, and context-builder retrieval configurations. The package `__init__` re-exports the primary models (`TenantConfig`, `ChatMessage`, `ChatCompletionRequest`/`Response`, `AgentDefinition`, `AgentRegistry`, `A2AMessage`, `A2AProtocol`) to provide a unified import surface for consumers across the hub. The graph block marks this module as isolated with no recorded fan-in/fan-out, indicating it is a pure schema module intended to be depended on by service, API, and orchestration layers elsewhere in the codebase.

**Public surface:**
- `TenantConfig`
- `AskModeConfig`
- `WorkflowAskModeConfig`
- `LlmCacheConfig`
- `ChatMessage`
- `ChatCompletionRequest`
- `ChatCompletionResponse`
- `ChatCompletionChoice`
- `ChatCompletionUsage`
- `AgenticState`
- `ToolOption`
- `AgenticMetadata`
- `ToolCall`
- `MCPToolCallResult`
- `MCPProviderFields`
- `DocumentReference`
- `ConversationSummary`
- `ConversationSummaryPrompt`
- `AgentRegistry`
- `AgentRegistryCreate`

> _Evidence_: `src/reinvention_ai_integration_hub/models/__init__.py:1`, `src/reinvention_ai_integration_hub/models/a2a_protocol.py:1`, `src/reinvention_ai_integration_hub/models/agent_registry.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/prompts`
This module is intended to be the central registry of prompt templates used by the Reinvention AI Integration Hub, grouping prompts for tasks such as agent ranking, journey synthesis, skill inference, summarization, ask-mode intent detection, and evaluation. The package `__init__.py` re-exports submodules `agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization` for downstream consumption. In its current state, however, the submodules are placeholders with no implementations, and the module is graph-isolated (no fan-in or fan-out), meaning nothing yet imports from it and it depends on nothing.

**Public surface:**
- `agent_ranking`
- `journey_synthesizer`
- `skill_inference`
- `summarization`

> _Evidence_: `src/reinvention_ai_integration_hub/prompts/__init__.py:1`, `src/reinvention_ai_integration_hub/prompts/agent_ranking.py:1`, `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/repositories`
Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. Supports multiple storage backends including PostgreSQL (via SQLAlchemy and a database adapter factory) and mock JSON file storage for agents. Defines an abstract `WorkflowRepository` protocol with a concrete SQLAlchemy implementation, and exposes CRUD-style methods for querying agents by ID, tenant, type, provider, and tags, managing lifecycle activation, and creating/updating tenant configs. This module is currently isolated in the dependency graph but is designed as the persistence boundary between domain models and storage infrastructure.

**Public surface:**
- `AgentRegistryRepository`
- `TenantConfigRepository`
- `WorkflowRepository`
- `SQLAlchemyWorkflowRepository`
- `WorkflowORM`

**Collaborators:**
- `models.agent_registry`
- `models.tenant_config`
- `models.planning`
- `tenantconfig.database`
- `tenantconfig.factory`

> _Evidence_: `src/reinvention_ai_integration_hub/repositories/__init__.py:1`, `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:1`, `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/routers`
Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing endpoints for chat completions (standard, streaming, and journey reconnection with Redis-backed semantic caching), agent registry CRUD and status management, model listing (via tenant allowlist or LiteLLM proxy), evaluation result retrieval, and health/service-info checks. Acts as the entry-point web layer that authenticates tenants and delegates to underlying services (agent_registry_service, journey_builder_service, redis_llm_cache_service, evaluation_service, manifest_transformer) and repositories (tenant_config_repository).

**Public surface:**
- `router`
- `chat_completions`
- `chat_completions_stream`
- `reconnect_journey_stream`
- `invalidate_chat_cache`
- `list_agents`
- `get_agent`
- `create_agent`
- `delete_agent`
- `update_agent_status`
- `AgentStatusUpdate`
- `list_models`
- `root`
- `health_check`

**Collaborators:**
- `auth`
- `services.agent_registry_service`
- `services.manifest_transformer`
- `services.journey_builder_service`
- `services.redis_llm_cache_service`
- `services.evaluation_service`
- `repositories.tenant_config_repository`
- `models.agent_registry`
- `models.chat_completion`
- `models.evaluation`

> _Evidence_: `src/reinvention_ai_integration_hub/routers/__init__.py:1`, `src/reinvention_ai_integration_hub/routers/agents.py:1`, `src/reinvention_ai_integration_hub/routers/chat.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services`
This module is the service layer of the reinvention AI integration hub, orchestrating business logic for AI-driven workflow journey building, planning, and execution. It provides services for agent registry management with caching, RAG-based document retrieval and context building from Enterprise Memory, LLM-based conversation intent detection, summarization, and subskill classification, workflow plan parsing with agent matching, journey lifecycle orchestration via state machines, HTTP communication with the Execution Service, evaluation of journey faithfulness via LLM-as-judge, Redis-backed exact and semantic LLM response caching, transformation of marketplace manifests into internal agent registry entries, and extraction of structured form metadata from LLM outputs. The `JourneyBuilderService` acts as the central orchestrator, composing the other services with core (orchestrators, state machines, MCP connectors), repositories, models, and helpers to drive end-to-end workflow creation and streaming execution.

**Public surface:**
- `AgentRegistryService`
- `get_agent_registry_service`
- `ContextBuilderService`
- `get_context_builder_service`
- `detect_journey_phase`
- `ConversationBuilderService`
- `ConversationIntentDetector`
- `UnifiedIntentResult`
- `UnifiedRoutingResult`
- `ExecutionIntentResult`
- `ConversationSummarizer`
- `DocumentProcessor`
- `detect_skill_for_request`
- `DocumentRetrievalService`
- `DocumentContent`
- `get_document_retrieval_service`
- `EvaluationService`
- `ExecutionServiceClient`
- `get_execution_service_client`
- `FormMetadataExtractor`

**Collaborators:**
- `reinvention_ai_integration_hub.core`
- `reinvention_ai_integration_hub.repositories`
- `reinvention_ai_integration_hub.models`
- `reinvention_ai_integration_hub.helpers`
- `reinvention_ai_integration_hub.agent_matching`
- `reinvention_ai_integration_hub.executor`
- `reinvention_ai_integration_hub.auth`
- `reinvention_ai_integration_hub.prompts`
- `reinvention_ai_integration_hub.utils`

> _Evidence_: `src/reinvention_ai_integration_hub/services/__init__.py:1`, `src/reinvention_ai_integration_hub/services/agent_registry_service.py:1`, `src/reinvention_ai_integration_hub/services/context_builder_service.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service`
Self-contained deployment module that packages and configures the LiteLLM proxy server as a multi-tenant LLM gateway. It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) of a LiteLLM proxy backed by PostgreSQL, along with a sidecar service that synchronizes MCP (Model Context Protocol) server definitions from a YAML config into the LiteLLM database using `sync_mcp_servers_to_db`. It also exposes a Python-side `Config` class for other application code to consume LiteLLM SDK and proxy connection settings (API keys, proxy URLs, timeouts), plus operational helpers like `healthcheck.py` and `entrypoint-sync.sh` for container lifecycle. The graph reports this module as isolated, so it currently has no in-repo importers or dependencies — it functions as a standalone deployable service with a configuration surface ready for future integration.

**Public surface:**
- `Config`
- `sync_mcp_servers_to_db`
- `docker-compose.yml`
- `Dockerfile.sync`
- `entrypoint-sync.sh`
- `healthcheck.py`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore:1`, `src/reinvention_ai_integration_hub/services/litellm_service/.env.example:1`, `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/client`
Provides the client-layer entry point for the LiteLLM service, exposing a unified `LiteLLMClient` that abstracts over SDK and Proxy connection modes (selected via `ConnectorType`) and routes completion, streaming, model listing, and health check operations to the appropriate underlying connector. The package `__init__` re-exports the client for convenient import. This module appears isolated in the dependency graph, suggesting it is a self-contained client facade intended to be consumed by higher-level LiteLLM service orchestration code not yet wired in.

**Public surface:**
- `LiteLLMClient`
- `ConnectorType`

**Collaborators:**
- `connectors.sdk_connector`
- `connectors.proxy_connector`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/connectors`
Provides connector implementations for interacting with LiteLLM services through two distinct transport mechanisms: `ProxyConnector` for HTTP-based communication with a LiteLLM Proxy Server (handling completion requests, model listing, and health checks with authentication) and `SDKConnector` for direct in-process model inference via the LiteLLM SDK across multiple LLM providers (OpenAI, Anthropic, Cohere, etc.). Both connectors support streaming and non-streaming completion flows. The module is currently isolated in the dependency graph, exposing its connectors at the package level for other components to consume.

**Public surface:**
- `ProxyConnector`
- `SDKConnector`
- `sdk_connector`
- `proxy_connector`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/server`
Provides the LiteLLM proxy server bootstrap for the integration hub. It manages dependency installation, loads environment variables, and launches a LiteLLM proxy process configured via `config.yaml`, which enumerates model routes and credentials across multiple AI providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The module is currently isolated in the dependency graph — no other modules import from it — indicating it is used as a standalone entrypoint/script rather than a library.

**Public surface:**
- `check_and_install_dependencies`
- `load_environment`
- `start_server`
- `main`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/server/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/server/config.yaml:1`, `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/test`
Provides a suite of manual/integration test scripts for the LiteLLM service, exercising its client against real proxy and SDK endpoints. Tests cover SDK-vs-proxy performance comparison, multi-model routing across providers (AWS Bedrock, Groq), transcript summarization (streaming and batch), multi-tenant model access restrictions, and rate-limit/throttling enforcement. Each script loads configuration from environment (via `dotenv` and the sibling `config` module) and drives `LiteLLMClient` from the parent `litellm_service` package, emitting JSON reports of metrics like latency, token usage, and success rates.

**Public surface:**
- `PerformanceComparison`
- `MultiModelProxyTester`
- `TranscriptSummarizer`
- `TenantRestrictionTester`
- `main`

**Collaborators:**
- `config`
- `client.client.LiteLLMClient`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/testcomparisonsdkandproxy.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/testdifferentmodelusingproxy.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/test/data`
Holds static text fixtures (sample meeting and banking call transcripts) used as input data for tests of the LiteLLM service's transcript processing and analysis features. This module is isolated in the dependency graph and contains no code, only test data consumed by sibling test files.

**Public surface:**
- `sample_transcript.txt`
- `testdata1.txt`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/data/sample_transcript.txt:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/data/testdata1.txt:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/test/output`
Stores historical test output artifacts (JSON files) generated by the litellm_service test suite. These files capture results from various validation runs including SDK-vs-proxy connector performance comparisons, multi-model metric comparisons (bedrock-claude vs groq-llama), tenant-based model access restriction tests, and rate limiting/throttling tests. The directory serves purely as a persistence location for timestamped test evidence and is isolated in the dependency graph (no code imports from or into it).

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/output/comparison_sdk_proxy_20260112_130045.json:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/output/comparison_sdk_proxy_20260112_140633.json:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/output/multimodel_metrics_20260112_140456.json:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/temporal_service`
Provides shared Temporal workflow infrastructure for the application, including a Docker Compose stack (PostgreSQL, Temporal server, Web UI) for running Temporal locally, a base `TemporalClientWrapper` that manages SDK connection lifecycle, and singleton accessors (`set_temporal_client`, `set_temporal_worker`) that register global instances of the client and a `PlanningTemporalWorker` for use across services. Also supplies `.env.example` documenting connection settings, task queues, concurrency, retries, timeouts, and HITL configuration. Currently isolated in the dependency graph — no other modules import from it in the analyzed graph, though it is designed as foundational infrastructure to be consumed by workflow/activity implementations elsewhere.

**Public surface:**
- `TemporalClientWrapper`
- `PlanningTemporalWorker`
- `set_temporal_client`
- `set_temporal_worker`

**Collaborators:**
- `temporalio.client`
- `services.temporal_planning.worker`

> _Evidence_: `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py:1`, `src/reinvention_ai_integration_hub/services/temporal_service/.env.example:1`, `src/reinvention_ai_integration_hub/services/temporal_service/README.md:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/workflow_context_source`
Defines an abstraction for fetching workflow execution context (status, steps completed, total steps, etc.) to support Workflow Ask Mode. Exposes an abstract `WorkflowContextSource` base class, a concrete `TemporalWorkflowContextSource` that pulls journey context from an execution service client, and a `get_workflow_context_source` factory that selects an implementation by source type. The module is currently isolated in the dependency graph (no listed fan-in/fan-out), so its consumers are not resolved through the graph.

**Public surface:**
- `WorkflowContextSource`
- `TemporalWorkflowContextSource`
- `get_workflow_context_source`

**Collaborators:**
- `services.execution_service_client`

> _Evidence_: `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py:1`, `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py:1`, `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/tenantconfig`
Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` interface for CRUD operations on tenant configs and offering multiple implementations: an AWS RDS PostgreSQL adapter (`AWSRDSPostgresAdapter`) backed by SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), and a JSON-file-based `MockConfigAdapter` for testing. A factory function (`get_database_adapter`) selects the appropriate implementation based on the `DATABASE_ADAPTER_TYPE` environment variable, enabling swap-in of storage backends without changing callers. The graph indicates this module is currently isolated (no tracked fan-in/out), suggesting it is consumed dynamically or via runtime configuration rather than static imports.

**Public surface:**
- `DatabaseAdapter`
- `AWSRDSPostgresAdapter`
- `MockConfigAdapter`
- `get_database_adapter`
- `TenantConfigTable`
- `AgentRegistryTable`
- `get_db`
- `init_db`
- `Base`
- `SessionLocal`
- `engine`

**Collaborators:**
- `models.tenant_config`

> _Evidence_: `src/reinvention_ai_integration_hub/tenantconfig/__init__.py:1`, `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:1`, `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/utils`
Provides cross-cutting utility helpers for the Integration Hub, primarily (1) a Kafka-backed control team event emitter that captures tracing context (trace IDs, JWT bearer tokens, session identifiers) from HTTP requests or event payloads and publishes structured lifecycle events for journeys, streams, and step executions, and (2) HTTP header validation/sanitization for tracing fields like `trace_id`, `transaction_id`, and `product_caller`. Also includes documentation (`CT_Events_README.md`) describing the event bridge schemas. The graph reports this module as isolated, indicating it is likely imported dynamically or intended as a shared utility layer not yet reflected in static import edges.

**Public surface:**
- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
- `build_event_context`
- `emit_event`
- `emit_http_error_event`
- `emit_internal_error_event`
- `emit_stream_started_event`
- `emit_stream_completed_event`
- `emit_journey_execution_started_event`
- `emit_journey_execution_completed_event`
- `emit_step_execution_started_event`
- `emit_step_execution_completed_event`
- `emit_step_execution_failed_event`
- `emit_step_execution_retry_event`
- `build_control_team_payload`
- `emit_control_team_event`
- `validate_trace_id`
- `validate_transaction_id`

**Collaborators:**
- `event_library`
- `fastapi`

> _Evidence_: `src/reinvention_ai_integration_hub/utils/__init__.py:1`, `src/reinvention_ai_integration_hub/utils/CT_Events_README.md:1`, `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py:1` (confidence 0.80)

## Module: `tests`
Provides the automated test suite for the `reinvention_ai_integration_hub` project, covering unit and integration tests across chat completion endpoints (streaming, caching, Bedrock model support), agent registry operations, workflow matching, routing/intent classification, marketplace authentication, ServiceNow client integration, Redis-based LLM caching, control team event emission, and the core integration engine. It also exposes a standalone FastAPI `agent_registry_app` and launcher script used both for manual smoke testing and by spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) that consume test fixtures and harness code from here. The package's `conftest.py` and `__init__.py` mark it as a discoverable pytest package.

**Public surface:**
- `agent_registry_app`
- `start_agent_registry_server`
- `test_agent_registry`
- `test_chat_completions_supported_models`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `extract_matching_payload`
- `TestMidJourneyIntentClassifier`
- `TestRoutingDecisionTree`
- `TestConversationFlowDetection`
- `TestHasWorkflowDetection`
- `test_get_incident`
- `test_get_comments`
- `test_search_knowledge_base`
- `test_list_incidents`

**Collaborators:**
- `spikes/HUB-003`
- `spikes/HUB-006`
- `spikes/SHARED-001`

> _Evidence_: `tests/__init__.py:1`, `tests/agent_registry_app.py:1`, `tests/conftest.py:1` (confidence 0.80)

## Module: `tests/data`
Holds static JSON test fixtures used by the test suite to validate workflow, journey, and payload processing logic. Fixtures cover a range of scenarios including journey creation, collect-to-cash phases, proposal workflows, medical device development lifecycles, mainframe migration steps, and agent-matching payloads. This module is isolated in the dependency graph and functions purely as test data.

**Public surface:**
- `create_journey_payload.json`
- `mock_c2c.json`
- `mock_example_workflow.json`
- `mock_negative_workflow.json`
- `mock_prompt_builder_workflow.json`
- `test_payload.json`

> _Evidence_: `tests/data/create_journey_payload.json:1`, `tests/data/mock_c2c.json:1`, `tests/data/mock_example_workflow.json:1` (confidence 0.80)

## HTTP Endpoints
| Method | Path | Handler | Source |
|---|---|---|---|
| `GET` | `/` | `spikes/HUB-002/rest-api/server.py::root` | `spikes/HUB-002/rest-api/server.py:237` |
| `POST` | `/api/journey/compile` | `spikes/HUB-002/rest-api/server.py::compile_journey` | `spikes/HUB-002/rest-api/server.py:45` |
| `POST` | `/api/journey/run` | `spikes/HUB-002/rest-api/server.py::run_journey` | `spikes/HUB-002/rest-api/server.py:173` |
| `GET` | `/api/journey/status/{runId}` | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `spikes/HUB-002/rest-api/server.py:217` |
| `GET` | `/health` | `spikes/HUB-002/rest-api/server.py::health_check` | `spikes/HUB-002/rest-api/server.py:231` |
| `GET` | `/` | `spikes/SHARED-001/api/main.py::root` | `spikes/SHARED-001/api/main.py:37` |
| `GET` | `/api/region/{region}/tenants` | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/api/main.py:141` |
| `GET` | `/api/tenant/{tenant_id}/data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:47` |
| `GET` | `/api/tenant/{tenant_id}/metadata` | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `spikes/SHARED-001/api/main.py:115` |
| `POST` | `/api/test/cross-region-access` | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/api/main.py:170` |
| `GET` | `/health` | `spikes/SHARED-002/services/hub/main.py::health` | `spikes/SHARED-002/services/hub/main.py:20` |
| `POST` | `/journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py:25` |
| `GET` | `/get/{tenant_id}` | `spikes/SHARED-002/services/memory/main.py::get_memory` | `spikes/SHARED-002/services/memory/main.py:34` |
| `GET` | `/health` | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/memory/main.py:20` |
| `POST` | `/store` | `spikes/SHARED-002/services/memory/main.py::store_memory` | `spikes/SHARED-002/services/memory/main.py:25` |
| `GET` | `/{journey_id}/context` | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py:94` |
| `POST` | `/{journey_id}/execute/stream` | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/execute.py:177` |
| `GET` | `/execution/health` | `src/execution_service/routers/health.py::health_check` | `src/execution_service/routers/health.py:10` |
| `POST` | `/{journey_id}/input` | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/input.py:24` |
| `GET` | `/{journey_id}` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py:100` |
| `PATCH` | `/{journey_id}` | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py:164` |
| `DELETE` | `/{journey_id}` | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py:227` |
| `GET` | `/{journey_id}/payload` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/journeys.py:132` |
| `POST` | `/{journey_id}/plan/approve` | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py:74` |
| `POST` | `/{journey_id}/plan/attach` | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py:31` |
| `POST` | `/{journey_id}/plan/complete` | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py:305` |
| `POST` | `/{journey_id}/plan/indicative-context` | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/planning.py:262` |
| `POST` | `/{journey_id}/plan/reject` | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/planning.py:134` |
| `POST` | `/{journey_id}/plan/replan` | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py:169` |
| `POST` | `/{journey_id}/plan/thinking-state` | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/planning.py:215` |
| `GET` | `/{journey_id}/steps/{step_id}` | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py:20` |
| `PUT` | `/{journey_id}/steps/{step_id}/output` | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py:65` |
| `GET` | `/{journey_id}/stream` | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/stream.py:26` |
| `GET` | `/example` | `src/execution_service/utils/validation.py::validated_optional_headers` | `src/execution_service/utils/validation.py:100` |
| `GET` | `/.well-known/agent-card.json` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| `GET` | `/.well-known/agent.json` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |
| `GET` | `/v1/a2a/agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| `GET` | `/v1/a2a/agents/{agent_id}` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| `GET` | `/v1/a2a/agents/{agent_id}/skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |
| `POST` | `/v1/a2a/match/skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| `GET` | `/{agent_id}` | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| `DELETE` | `/{agent_id}` | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| `PATCH` | `/{agent_id}` | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src/reinvention_ai_integration_hub/routers/agents.py:183` |
| `POST` | `/cache/invalidate` | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `src/reinvention_ai_integration_hub/routers/chat.py:448` |
| `POST` | `/completions` | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| `POST` | `/completions/stream` | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py:282` |
| `GET` | `/journeys/{journey_id}/reconnect/stream` | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/routers/chat.py:415` |
| `GET` | `/{chat_id}` | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| `GET` | `/` | `src/reinvention_ai_integration_hub/routers/health.py::root` | `src/reinvention_ai_integration_hub/routers/health.py:12` |
| `GET` | `/health` | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `src/reinvention_ai_integration_hub/routers/health.py:28` |
| `GET` | `/models` | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `src/reinvention_ai_integration_hub/routers/models.py:22` |
| `GET` | `/example` | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py:103` |
| `GET` | `/` | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py:92` |
| `GET` | `/health` | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py:118` |
| `GET` | `/v1/agents` | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py:133` |
| `POST` | `/v1/agents` | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py:219` |
| `POST` | `/v1/agents/cache/invalidate` | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py:349` |
| `GET` | `/v1/agents/cache/stats` | `tests/agent_registry_app.py::get_cache_stats` | `tests/agent_registry_app.py:335` |
| `GET` | `/v1/agents/type/framework` | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py:202` |
| `GET` | `/v1/agents/type/hyperscalar` | `tests/agent_registry_app.py::get_hyperscalar_agents` | `tests/agent_registry_app.py:185` |
| `GET` | `/v1/agents/{agent_id}` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:162` |
| `PATCH` | `/v1/agents/{agent_id}` | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py:241` |
| `DELETE` | `/v1/agents/{agent_id}` | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py:266` |
| `POST` | `/v1/agents/{agent_id}/activate` | `tests/agent_registry_app.py::activate_agent` | `tests/agent_registry_app.py:312` |
| `POST` | `/v1/agents/{agent_id}/deactivate` | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py:289` |
| `POST` | `/v1/workflows/match` | `tests/agent_registry_app.py::match_workflow` | `tests/agent_registry_app.py:364` |

> _Evidence_: `spikes/HUB-002/rest-api/server.py:45` (confidence 0.90)

> _Evidence_: `spikes/HUB-002/rest-api/server.py:173` (confidence 0.90)

> _Evidence_: `spikes/HUB-002/rest-api/server.py:217` (confidence 0.90)

> _Evidence_: `spikes/HUB-002/rest-api/server.py:231` (confidence 0.90)

> _Evidence_: `spikes/HUB-002/rest-api/server.py:237` (confidence 0.90)

> _Evidence_: `spikes/SHARED-001/api/main.py:37` (confidence 0.90)

> _Evidence_: `spikes/SHARED-001/api/main.py:47` (confidence 0.90)

> _Evidence_: `spikes/SHARED-001/api/main.py:115` (confidence 0.90)

> _Evidence_: `spikes/SHARED-001/api/main.py:141` (confidence 0.90)

> _Evidence_: `spikes/SHARED-001/api/main.py:170` (confidence 0.90)

> _Evidence_: `spikes/SHARED-002/services/hub/main.py:20` (confidence 0.90)

> _Evidence_: `spikes/SHARED-002/services/hub/main.py:25` (confidence 0.90)

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:20` (confidence 0.90)

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:25` (confidence 0.90)

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:34` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/context.py:94` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/execute.py:177` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/health.py:10` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/input.py:24` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/journeys.py:100` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/journeys.py:132` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/journeys.py:164` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/journeys.py:227` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:31` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:74` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:134` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:169` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:215` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:262` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/planning.py:305` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/steps.py:20` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/steps.py:65` (confidence 0.90)

> _Evidence_: `src/execution_service/routers/stream.py:26` (confidence 0.90)

> _Evidence_: `src/execution_service/utils/validation.py:100` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:37` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:151` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:183` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:148` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:282` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:415` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:448` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/evaluation.py:15` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/health.py:12` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/health.py:28` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/models.py:22` (confidence 0.90)

> _Evidence_: `src/reinvention_ai_integration_hub/utils/validation.py:103` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:92` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:118` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:133` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:162` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:185` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:202` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:219` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:241` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:266` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:289` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:312` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:335` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:349` (confidence 0.90)

> _Evidence_: `tests/agent_registry_app.py:364` (confidence 0.90)

## Flow: POST /api/journey/compile
**Trigger:** `POST /api/journey/compile`  
**Entry:** `spikes/HUB-002/rest-api/server.py::compile_journey`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `post` | `spikes/HUB-002/rest-api/server.py:45` |
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-002/rest-api/server.py:46` |
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `definition` | `spikes/HUB-002/rest-api/server.py:54` |
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `src/execution_service/routers/journeys.py::create_journey` | `spikes/HUB-002/rest-api/server.py:55` |
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `spikes/HUB-002/mcp-server/schemas.py::CompileResponse` | `spikes/HUB-002/rest-api/server.py:57` |
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `HTTPException` | `spikes/HUB-002/rest-api/server.py:64` |
| 1 | `spikes/HUB-002/rest-api/server.py::compile_journey` | `HTTPException` | `spikes/HUB-002/rest-api/server.py:66` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py:284` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/validator.py::validate_manifest_strict` | `spikes/HUB-003/compiler/compiler.py:302` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes/HUB-003/compiler/compiler.py:304` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/loader.py::load_and_parse_manifest` | `spikes/HUB-003/compiler/compiler.py:308` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes/HUB-003/compiler/compiler.py:310` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_unique_step_ids` | `spikes/HUB-003/compiler/compiler.py:313` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_step_references` | `spikes/HUB-003/compiler/compiler.py:314` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_entry_step` | `spikes/HUB-003/compiler/compiler.py:315` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_loop_constraints` | `spikes/HUB-003/compiler/compiler.py:316` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_human_step_constraints` | `spikes/HUB-003/compiler/compiler.py:317` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes/HUB-003/compiler/compiler.py:321` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::determine_entry_step` | `spikes/HUB-003/compiler/compiler.py:325` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::CompilationError` | `spikes/HUB-003/compiler/compiler.py:327` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::check_unreachable_steps` | `spikes/HUB-003/compiler/compiler.py:330` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/compiler.py::build_edges` | `spikes/HUB-003/compiler/compiler.py:337` |
| 2 | `spikes/HUB-003/compiler/compiler.py::compile_journey` | `spikes/HUB-003/compiler/models.py::CompiledJourney` | `spikes/HUB-003/compiler/compiler.py:339` |
| 2 | `src/execution_service/routers/journeys.py::create_journey` | `src/execution_service/routers/journeys.py::create_journey` | `src/execution_service/routers/journeys.py:60` |

> _Evidence_: `spikes/HUB-002/rest-api/server.py:45` (confidence 0.60)

## Flow: POST /api/journey/run
**Trigger:** `POST /api/journey/run`  
**Entry:** `spikes/HUB-002/rest-api/server.py::run_journey`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `post` | `spikes/HUB-002/rest-api/server.py:173` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/HUB-002/rest-api/server.py:174` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `BackgroundTasks` | `spikes/HUB-002/rest-api/server.py:176` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `get_journey` | `spikes/HUB-002/rest-api/server.py:190` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `HTTPException` | `spikes/HUB-002/rest-api/server.py:192` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `create_run` | `spikes/HUB-002/rest-api/server.py:198` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `add_task` | `spikes/HUB-002/rest-api/server.py:201` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `spikes/HUB-002/mcp-server/schemas.py::RunResponse` | `spikes/HUB-002/rest-api/server.py:203` |
| 1 | `spikes/HUB-002/rest-api/server.py::run_journey` | `HTTPException` | `spikes/HUB-002/rest-api/server.py:214` |
| 2 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py:26` |
| 2 | `spikes/HUB-002/mcp-server/schemas.py::RunResponse` | `spikes/HUB-002/mcp-server/schemas.py::RunResponse` | `spikes/HUB-002/mcp-server/schemas.py:70` |

> _Evidence_: `spikes/HUB-002/rest-api/server.py:173` (confidence 0.60)

## Flow: GET /api/journey/status/{runId}
**Trigger:** `GET /api/journey/status/{runId}`  
**Entry:** `spikes/HUB-002/rest-api/server.py::get_journey_status`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `get` | `spikes/HUB-002/rest-api/server.py:217` |
| 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `spikes/HUB-002/rest-api/server.py:218` |
| 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `get_status_response` | `spikes/HUB-002/rest-api/server.py:225` |
| 1 | `spikes/HUB-002/rest-api/server.py::get_journey_status` | `HTTPException` | `spikes/HUB-002/rest-api/server.py:227` |
| 2 | `spikes/HUB-002/mcp-server/session_manager.py::SessionManager.get_status_response` | `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` | `spikes/HUB-002/mcp-server/session_manager.py:120` |
| 3 | `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` | `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` | `spikes/HUB-002/mcp-server/schemas.py:79` |

> _Evidence_: `spikes/HUB-002/rest-api/server.py:217` (confidence 0.60)

## Flow: GET /health
**Trigger:** `GET /health`  
**Entry:** `spikes/HUB-002/rest-api/server.py::health_check`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/HUB-002/rest-api/server.py::health_check` | `get` | `spikes/HUB-002/rest-api/server.py:231` |
| 1 | `spikes/HUB-002/rest-api/server.py::health_check` | `tests/agent_registry_app.py::health_check` | `spikes/HUB-002/rest-api/server.py:232` |
| 2 | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py:119` |

> _Evidence_: `spikes/HUB-002/rest-api/server.py:231` (confidence 0.60)

## Flow: GET /
**Trigger:** `GET /`  
**Entry:** `spikes/HUB-002/rest-api/server.py::root`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/HUB-002/rest-api/server.py::root` | `get` | `spikes/HUB-002/rest-api/server.py:237` |
| 1 | `spikes/HUB-002/rest-api/server.py::root` | `tests/agent_registry_app.py::root` | `spikes/HUB-002/rest-api/server.py:238` |
| 2 | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py:93` |

> _Evidence_: `spikes/HUB-002/rest-api/server.py:237` (confidence 0.60)

## Flow: GET /
**Trigger:** `GET /`  
**Entry:** `spikes/SHARED-001/api/main.py::root`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::root` | `get` | `spikes/SHARED-001/api/main.py:37` |
| 1 | `spikes/SHARED-001/api/main.py::root` | `tests/agent_registry_app.py::root` | `spikes/SHARED-001/api/main.py:38` |
| 2 | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py:93` |

> _Evidence_: `spikes/SHARED-001/api/main.py:37` (confidence 0.60)

## Flow: GET /api/tenant/{tenant_id}/data
**Trigger:** `GET /api/tenant/{tenant_id}/data`  
**Entry:** `spikes/SHARED-001/api/main.py::get_tenant_data`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `get` | `spikes/SHARED-001/api/main.py:47` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:48` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `override` | `spikes/SHARED-001/api/main.py:54` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/api/main.py:60` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes/SHARED-001/api/main.py:63` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:73` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes/SHARED-001/api/main.py:75` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py:82` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes/SHARED-001/api/main.py:84` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `region` | `spikes/SHARED-001/api/main.py:89` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:90` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes/SHARED-001/api/main.py:92` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:98` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `HTTPException` | `spikes/SHARED-001/api/main.py:101` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes/SHARED-001/api/main.py:106` |
| 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py:25` |
| 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py:41` |
| 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py:44` |
| 2 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::is_valid_region` | `spikes/SHARED-001/router/region_router.py:53` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:27` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:30` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/enforcement/region_enforcement.py:33` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py:10` |

> _Evidence_: `spikes/SHARED-001/api/main.py:47` (confidence 0.60)

## Flow: GET /api/tenant/{tenant_id}/metadata
**Trigger:** `GET /api/tenant/{tenant_id}/metadata`  
**Entry:** `spikes/SHARED-001/api/main.py::get_tenant_metadata`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `get` | `spikes/SHARED-001/api/main.py:115` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `spikes/SHARED-001/api/main.py:116` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `metadata` | `spikes/SHARED-001/api/main.py:118` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `get_tenant_config` | `spikes/SHARED-001/api/main.py:126` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenant_metadata` | `HTTPException` | `spikes/SHARED-001/api/main.py:129` |
| 2 | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore.get_tenant_config` | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes/SHARED-001/metadata/global_metadata.py:41` |
| 3 | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes/SHARED-001/metadata/global_metadata.py:41` |

> _Evidence_: `spikes/SHARED-001/api/main.py:115` (confidence 0.60)

## Flow: GET /api/region/{region}/tenants
**Trigger:** `GET /api/region/{region}/tenants`  
**Entry:** `spikes/SHARED-001/api/main.py::get_tenants_in_region`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `get` | `spikes/SHARED-001/api/main.py:141` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/api/main.py:142` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py:152` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `HTTPException` | `spikes/SHARED-001/api/main.py:155` |
| 1 | `spikes/SHARED-001/api/main.py::get_tenants_in_region` | `get_all_tenants` | `spikes/SHARED-001/api/main.py:160` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py:10` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py:21` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py:22` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:48` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/api/main.py:60` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:73` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py:82` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:90` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:98` |
| 3 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes/SHARED-001/api/main.py:106` |
| 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py:25` |
| 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py:41` |
| 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py:44` |
| 4 | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/router/region_router.py::is_valid_region` | `spikes/SHARED-001/router/region_router.py:53` |
| 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |
| 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:27` |
| 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:30` |
| 4 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/enforcement/region_enforcement.py:33` |
| 4 | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes/SHARED-001/api/main.py:28` |

> _Evidence_: `spikes/SHARED-001/api/main.py:141` (confidence 0.60)

## Flow: POST /api/test/cross-region-access
**Trigger:** `POST /api/test/cross-region-access`  
**Entry:** `spikes/SHARED-001/api/main.py::test_cross_region_access`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `post` | `spikes/SHARED-001/api/main.py:170` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/api/main.py:171` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `access` | `spikes/SHARED-001/api/main.py:173` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `HTTPException` | `spikes/SHARED-001/api/main.py:185` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:191` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py:203` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `HTTPException` | `spikes/SHARED-001/api/main.py:205` |
| 1 | `spikes/SHARED-001/api/main.py::test_cross_region_access` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:210` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:9` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:27` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/enforcement/region_enforcement.py:30` |
| 2 | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/enforcement/region_enforcement.py:33` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py:10` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/regions/region_factory.py:21` |
| 2 | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py:22` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:48` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/router/region_router.py::route_request` | `spikes/SHARED-001/api/main.py:60` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:73` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/regions/region_factory.py::get_region_store` | `spikes/SHARED-001/api/main.py:82` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/enforcement/region_enforcement.py::validate_tenant_region` | `spikes/SHARED-001/api/main.py:90` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py:98` |
| 2 | `spikes/SHARED-001/api/main.py::get_tenant_data` | `spikes/SHARED-001/api/main.py::TenantDataResponse` | `spikes/SHARED-001/api/main.py:106` |
| 3 | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py:8` |
| 3 | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py::get_region_for_tenant` | `spikes/SHARED-001/router/region_router.py:19` |

> _Evidence_: `spikes/SHARED-001/api/main.py:170` (confidence 0.60)

## Flow: GET /health
**Trigger:** `GET /health`  
**Entry:** `spikes/SHARED-002/services/hub/main.py::health`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-002/services/hub/main.py::health` | `get` | `spikes/SHARED-002/services/hub/main.py:20` |
| 1 | `spikes/SHARED-002/services/hub/main.py::health` | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/hub/main.py:21` |
| 2 | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/memory/main.py:21` |

> _Evidence_: `spikes/SHARED-002/services/hub/main.py:20` (confidence 0.60)

## Flow: POST /journey
**Trigger:** `POST /journey`  
**Entry:** `spikes/SHARED-002/services/hub/main.py::run_journey`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `post` | `spikes/SHARED-002/services/hub/main.py:25` |
| 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py::run_journey` | `spikes/SHARED-002/services/hub/main.py:26` |
| 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `AsyncClient` | `spikes/SHARED-002/services/hub/main.py:32` |
| 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `post` | `spikes/SHARED-002/services/hub/main.py:33` |
| 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `raise_for_status` | `spikes/SHARED-002/services/hub/main.py:41` |
| 1 | `spikes/SHARED-002/services/hub/main.py::run_journey` | `HTTPException` | `spikes/SHARED-002/services/hub/main.py:43` |

> _Evidence_: `spikes/SHARED-002/services/hub/main.py:25` (confidence 0.60)

## Flow: GET /health
**Trigger:** `GET /health`  
**Entry:** `spikes/SHARED-002/services/memory/main.py::health`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-002/services/memory/main.py::health` | `get` | `spikes/SHARED-002/services/memory/main.py:20` |
| 1 | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/memory/main.py:21` |

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:20` (confidence 0.60)

## Flow: POST /store
**Trigger:** `POST /store`  
**Entry:** `spikes/SHARED-002/services/memory/main.py::store_memory`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-002/services/memory/main.py::store_memory` | `post` | `spikes/SHARED-002/services/memory/main.py:25` |
| 1 | `spikes/SHARED-002/services/memory/main.py::store_memory` | `spikes/SHARED-002/services/memory/main.py::store_memory` | `spikes/SHARED-002/services/memory/main.py:26` |

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:25` (confidence 0.60)

## Flow: GET /get/{tenant_id}
**Trigger:** `GET /get/{tenant_id}`  
**Entry:** `spikes/SHARED-002/services/memory/main.py::get_memory`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `spikes/SHARED-002/services/memory/main.py::get_memory` | `get` | `spikes/SHARED-002/services/memory/main.py:34` |
| 1 | `spikes/SHARED-002/services/memory/main.py::get_memory` | `spikes/SHARED-002/services/memory/main.py::get_memory` | `spikes/SHARED-002/services/memory/main.py:35` |
| 1 | `spikes/SHARED-002/services/memory/main.py::get_memory` | `get` | `spikes/SHARED-002/services/memory/main.py:36` |

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:34` (confidence 0.60)

## Flow: GET /{journey_id}/context
**Trigger:** `GET /{journey_id}/context`  
**Entry:** `src/execution_service/routers/context.py::get_workflow_context`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `get` | `src/execution_service/routers/context.py:94` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py:95` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Depends` | `src/execution_service/routers/context.py:97` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src/execution_service/routers/context.py:98` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src/execution_service/routers/context.py:99` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src/execution_service/routers/context.py:100` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `Header` | `src/execution_service/routers/context.py:101` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/context.py:109` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/context.py:110` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/context.py:111` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `info` | `src/execution_service/routers/context.py:113` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/context.py:117` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/context.py:120` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `warning` | `src/execution_service/routers/context.py:122` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `HTTPException` | `src/execution_service/routers/context.py:123` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/context.py:126` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `warning` | `src/execution_service/routers/context.py:128` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `get` | `src/execution_service/routers/context.py:131` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `isinstance` | `src/execution_service/routers/context.py:131` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `get` | `src/execution_service/routers/context.py:132` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `isinstance` | `src/execution_service/routers/context.py:132` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::_derive_plan_from_context_payload` | `src/execution_service/routers/context.py:133` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::_count_plan_steps` | `src/execution_service/routers/context.py:134` |
| 1 | `src/execution_service/routers/context.py::get_workflow_context` | `src/execution_service/routers/context.py::_count_plan_steps` | `src/execution_service/routers/context.py:135` |

> _Evidence_: `src/execution_service/routers/context.py:94` (confidence 0.60)

## Flow: POST /{journey_id}/execute/stream
**Trigger:** `POST /{journey_id}/execute/stream`  
**Entry:** `src/execution_service/routers/execute.py::execute_journey_stream`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `post` | `src/execution_service/routers/execute.py:177` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/execute.py:178` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Body` | `src/execution_service/routers/execute.py:180` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Depends` | `src/execution_service/routers/execute.py:181` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src/execution_service/routers/execute.py:182` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src/execution_service/routers/execute.py:183` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src/execution_service/routers/execute.py:184` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `Header` | `src/execution_service/routers/execute.py:185` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `execution` | `src/execution_service/routers/execute.py:191` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `filtered` | `src/execution_service/routers/execute.py:192` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `filtered` | `src/execution_service/routers/execute.py:193` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/execute.py:195` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/execute.py:196` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/execute.py:197` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `info` | `src/execution_service/routers/execute.py:199` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/execute.py:203` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:204` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/execute.py:209` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `get` | `src/execution_service/routers/execute.py:210` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `rerun_journey` | `src/execution_service/routers/execute.py:215` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `HTTPException` | `src/execution_service/routers/execute.py:222` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `in` | `src/execution_service/routers/execute.py:226` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `HTTPException` | `src/execution_service/routers/execute.py:227` |
| 1 | `src/execution_service/routers/execute.py::execute_journey_stream` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/execute.py:239` |

> _Evidence_: `src/execution_service/routers/execute.py:177` (confidence 0.60)

## Flow: GET /execution/health
**Trigger:** `GET /execution/health`  
**Entry:** `src/execution_service/routers/health.py::health_check`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/health.py::health_check` | `get` | `src/execution_service/routers/health.py:10` |
| 1 | `src/execution_service/routers/health.py::health_check` | `tests/agent_registry_app.py::health_check` | `src/execution_service/routers/health.py:11` |
| 1 | `src/execution_service/routers/health.py::health_check` | `Depends` | `src/execution_service/routers/health.py:11` |
| 2 | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py:119` |

> _Evidence_: `src/execution_service/routers/health.py:10` (confidence 0.60)

## Flow: POST /{journey_id}/input
**Trigger:** `POST /{journey_id}/input`  
**Entry:** `src/execution_service/routers/input.py::send_journey_input`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `post` | `src/execution_service/routers/input.py:24` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/input.py:25` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `Depends` | `src/execution_service/routers/input.py:28` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src/execution_service/routers/input.py:29` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src/execution_service/routers/input.py:30` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src/execution_service/routers/input.py:31` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `Header` | `src/execution_service/routers/input.py:32` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/input.py:41` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/input.py:42` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/input.py:43` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `info` | `src/execution_service/routers/input.py:45` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/input.py:49` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/input.py:50` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/input.py:54` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `HTTPException` | `src/execution_service/routers/input.py:59` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `get` | `src/execution_service/routers/input.py:61` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `HTTPException` | `src/execution_service/routers/input.py:63` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `get` | `src/execution_service/routers/input.py:69` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `send_manual_resume` | `src/execution_service/routers/input.py:74` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `and` | `src/execution_service/routers/input.py:81` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `get` | `src/execution_service/routers/input.py:83` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `in` | `src/execution_service/routers/input.py:83` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `send_hitl_tool_response` | `src/execution_service/routers/input.py:102` |
| 1 | `src/execution_service/routers/input.py::send_journey_input` | `send_step_approval` | `src/execution_service/routers/input.py:108` |

> _Evidence_: `src/execution_service/routers/input.py:24` (confidence 0.60)

## Flow: GET /{journey_id}
**Trigger:** `GET /{journey_id}`  
**Entry:** `src/execution_service/routers/journeys.py::get_journey_state`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `get` | `src/execution_service/routers/journeys.py:100` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py:101` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Depends` | `src/execution_service/routers/journeys.py:103` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src/execution_service/routers/journeys.py:104` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src/execution_service/routers/journeys.py:105` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src/execution_service/routers/journeys.py:106` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `Header` | `src/execution_service/routers/journeys.py:107` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/journeys.py:110` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/journeys.py:111` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/journeys.py:112` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `info` | `src/execution_service/routers/journeys.py:114` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:118` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py:120` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/models/responses.py::JourneyStateResponse` | `src/execution_service/routers/journeys.py:123` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `warning` | `src/execution_service/routers/journeys.py:125` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_state` | `HTTPException` | `src/execution_service/routers/journeys.py:126` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:37` |
| 2 | `src/execution_service/models/responses.py::JourneyStateResponse` | `src/execution_service/models/responses.py::JourneyStateResponse` | `src/execution_service/models/responses.py:26` |
| 3 | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:51` |

> _Evidence_: `src/execution_service/routers/journeys.py:100` (confidence 0.60)

## Flow: GET /{journey_id}/payload
**Trigger:** `GET /{journey_id}/payload`  
**Entry:** `src/execution_service/routers/journeys.py::get_journey_payload`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `get` | `src/execution_service/routers/journeys.py:132` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/journeys.py:133` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `Depends` | `src/execution_service/routers/journeys.py:135` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `Header` | `src/execution_service/routers/journeys.py:136` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `Header` | `src/execution_service/routers/journeys.py:137` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `Header` | `src/execution_service/routers/journeys.py:138` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `Header` | `src/execution_service/routers/journeys.py:139` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/journeys.py:142` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/journeys.py:143` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/journeys.py:144` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `info` | `src/execution_service/routers/journeys.py:146` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:150` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/routers/journeys.py:152` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `src/execution_service/models/responses.py::JourneyPayloadResponse` | `src/execution_service/routers/journeys.py:155` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `warning` | `src/execution_service/routers/journeys.py:157` |
| 1 | `src/execution_service/routers/journeys.py::get_journey_payload` | `HTTPException` | `src/execution_service/routers/journeys.py:158` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:37` |
| 2 | `src/execution_service/models/responses.py::JourneyPayloadResponse` | `src/execution_service/models/responses.py::JourneyPayloadResponse` | `src/execution_service/models/responses.py:41` |
| 3 | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:51` |

> _Evidence_: `src/execution_service/routers/journeys.py:132` (confidence 0.60)

## Flow: PATCH /{journey_id}
**Trigger:** `PATCH /{journey_id}`  
**Entry:** `src/execution_service/routers/journeys.py::update_journey`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `patch` | `src/execution_service/routers/journeys.py:164` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py:165` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `Depends` | `src/execution_service/routers/journeys.py:168` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src/execution_service/routers/journeys.py:169` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src/execution_service/routers/journeys.py:170` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src/execution_service/routers/journeys.py:171` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `Header` | `src/execution_service/routers/journeys.py:172` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/journeys.py:175` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/journeys.py:176` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/journeys.py:177` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `info` | `src/execution_service/routers/journeys.py:179` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:183` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py:187` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `get` | `src/execution_service/routers/journeys.py:188` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `HTTPException` | `src/execution_service/routers/journeys.py:190` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `HTTPException` | `src/execution_service/routers/journeys.py:195` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `update` | `src/execution_service/routers/journeys.py:208` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/routers/journeys.py:213` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `src/execution_service/models/responses.py::UpdateJourneyResponse` | `src/execution_service/routers/journeys.py:218` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `warning` | `src/execution_service/routers/journeys.py:220` |
| 1 | `src/execution_service/routers/journeys.py::update_journey` | `HTTPException` | `src/execution_service/routers/journeys.py:221` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

> _Evidence_: `src/execution_service/routers/journeys.py:164` (confidence 0.60)

## Flow: DELETE /{journey_id}
**Trigger:** `DELETE /{journey_id}`  
**Entry:** `src/execution_service/routers/journeys.py::cancel_journey`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `delete` | `src/execution_service/routers/journeys.py:227` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py:228` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Depends` | `src/execution_service/routers/journeys.py:230` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src/execution_service/routers/journeys.py:231` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src/execution_service/routers/journeys.py:232` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src/execution_service/routers/journeys.py:233` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `Header` | `src/execution_service/routers/journeys.py:234` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/journeys.py:237` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/journeys.py:238` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/journeys.py:239` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `info` | `src/execution_service/routers/journeys.py:241` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:245` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/routers/journeys.py:247` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `src/execution_service/models/responses.py::CancelJourneyResponse` | `src/execution_service/routers/journeys.py:248` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `warning` | `src/execution_service/routers/journeys.py:250` |
| 1 | `src/execution_service/routers/journeys.py::cancel_journey` | `HTTPException` | `src/execution_service/routers/journeys.py:251` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:37` |
| 2 | `src/execution_service/models/responses.py::CancelJourneyResponse` | `src/execution_service/models/responses.py::CancelJourneyResponse` | `src/execution_service/models/responses.py:64` |
| 3 | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:51` |

> _Evidence_: `src/execution_service/routers/journeys.py:227` (confidence 0.60)

## Flow: POST /{journey_id}/plan/attach
**Trigger:** `POST /{journey_id}/plan/attach`  
**Entry:** `src/execution_service/routers/planning.py::attach_plan`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `post` | `src/execution_service/routers/planning.py:31` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py:32` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `Depends` | `src/execution_service/routers/planning.py:35` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src/execution_service/routers/planning.py:36` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src/execution_service/routers/planning.py:37` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src/execution_service/routers/planning.py:38` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `Header` | `src/execution_service/routers/planning.py:39` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `payload` | `src/execution_service/routers/planning.py:46` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:48` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:49` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:50` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `info` | `src/execution_service/routers/planning.py:52` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:56` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:57` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:61` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `HTTPException` | `src/execution_service/routers/planning.py:63` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py::attach_plan` | `src/execution_service/routers/planning.py:66` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `error` | `src/execution_service/routers/planning.py:68` |
| 1 | `src/execution_service/routers/planning.py::attach_plan` | `HTTPException` | `src/execution_service/routers/planning.py:69` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:41` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |

> _Evidence_: `src/execution_service/routers/planning.py:31` (confidence 0.60)

## Flow: POST /{journey_id}/plan/approve
**Trigger:** `POST /{journey_id}/plan/approve`  
**Entry:** `src/execution_service/routers/planning.py::approve_plan`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `post` | `src/execution_service/routers/planning.py:74` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py:75` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `Depends` | `src/execution_service/routers/planning.py:77` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src/execution_service/routers/planning.py:78` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src/execution_service/routers/planning.py:79` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src/execution_service/routers/planning.py:80` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `Header` | `src/execution_service/routers/planning.py:81` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:84` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:85` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:86` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `info` | `src/execution_service/routers/planning.py:88` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:92` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:93` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:96` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src/execution_service/routers/planning.py:100` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `get` | `src/execution_service/routers/planning.py:102` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `in` | `src/execution_service/routers/planning.py:103` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src/execution_service/routers/planning.py:104` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/planning.py:113` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `error` | `src/execution_service/routers/planning.py:115` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src/execution_service/routers/planning.py:116` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:119` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `get` | `src/execution_service/routers/planning.py:122` |
| 1 | `src/execution_service/routers/planning.py::approve_plan` | `HTTPException` | `src/execution_service/routers/planning.py:123` |

> _Evidence_: `src/execution_service/routers/planning.py:74` (confidence 0.60)

## Flow: POST /{journey_id}/plan/reject
**Trigger:** `POST /{journey_id}/plan/reject`  
**Entry:** `src/execution_service/routers/planning.py::reject_plan`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `post` | `src/execution_service/routers/planning.py:134` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/planning.py:135` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `Depends` | `src/execution_service/routers/planning.py:137` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `Header` | `src/execution_service/routers/planning.py:138` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `Header` | `src/execution_service/routers/planning.py:139` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `Header` | `src/execution_service/routers/planning.py:140` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `Header` | `src/execution_service/routers/planning.py:141` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:144` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:145` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:146` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `info` | `src/execution_service/routers/planning.py:148` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:152` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:153` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:156` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `HTTPException` | `src/execution_service/routers/planning.py:158` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/planning.py::reject_plan` | `src/execution_service/routers/planning.py:161` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `error` | `src/execution_service/routers/planning.py:163` |
| 1 | `src/execution_service/routers/planning.py::reject_plan` | `HTTPException` | `src/execution_service/routers/planning.py:164` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:41` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:37` |

> _Evidence_: `src/execution_service/routers/planning.py:134` (confidence 0.60)

## Flow: POST /{journey_id}/plan/replan
**Trigger:** `POST /{journey_id}/plan/replan`  
**Entry:** `src/execution_service/routers/planning.py::reject_for_replan`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `post` | `src/execution_service/routers/planning.py:169` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py:170` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Depends` | `src/execution_service/routers/planning.py:173` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src/execution_service/routers/planning.py:174` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src/execution_service/routers/planning.py:175` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src/execution_service/routers/planning.py:176` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Header` | `src/execution_service/routers/planning.py:177` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `Body` | `src/execution_service/routers/planning.py:182` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:188` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:189` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:190` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `info` | `src/execution_service/routers/planning.py:192` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:196` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:197` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:200` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `HTTPException` | `src/execution_service/routers/planning.py:202` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py::reject_for_replan` | `src/execution_service/routers/planning.py:205` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `error` | `src/execution_service/routers/planning.py:209` |
| 1 | `src/execution_service/routers/planning.py::reject_for_replan` | `HTTPException` | `src/execution_service/routers/planning.py:210` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:41` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |

> _Evidence_: `src/execution_service/routers/planning.py:169` (confidence 0.60)

## Flow: POST /{journey_id}/plan/thinking-state
**Trigger:** `POST /{journey_id}/plan/thinking-state`  
**Entry:** `src/execution_service/routers/planning.py::update_thinking_state`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `post` | `src/execution_service/routers/planning.py:215` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/planning.py:216` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `Depends` | `src/execution_service/routers/planning.py:219` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `Header` | `src/execution_service/routers/planning.py:220` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `Header` | `src/execution_service/routers/planning.py:221` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `Header` | `src/execution_service/routers/planning.py:222` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `Header` | `src/execution_service/routers/planning.py:223` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `Body` | `src/execution_service/routers/planning.py:228` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:233` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:234` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:235` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `info` | `src/execution_service/routers/planning.py:237` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:241` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:242` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:245` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `HTTPException` | `src/execution_service/routers/planning.py:247` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/planning.py::update_thinking_state` | `src/execution_service/routers/planning.py:250` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `error` | `src/execution_service/routers/planning.py:254` |
| 1 | `src/execution_service/routers/planning.py::update_thinking_state` | `HTTPException` | `src/execution_service/routers/planning.py:257` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:41` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |

> _Evidence_: `src/execution_service/routers/planning.py:215` (confidence 0.60)

## Flow: POST /{journey_id}/plan/indicative-context
**Trigger:** `POST /{journey_id}/plan/indicative-context`  
**Entry:** `src/execution_service/routers/planning.py::set_indicative_context`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `post` | `src/execution_service/routers/planning.py:262` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/planning.py:263` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `Depends` | `src/execution_service/routers/planning.py:266` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `Header` | `src/execution_service/routers/planning.py:267` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `Header` | `src/execution_service/routers/planning.py:268` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `Header` | `src/execution_service/routers/planning.py:269` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `Header` | `src/execution_service/routers/planning.py:270` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:273` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:274` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:275` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `HTTPException` | `src/execution_service/routers/planning.py:278` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `info` | `src/execution_service/routers/planning.py:280` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:284` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:285` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:288` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `HTTPException` | `src/execution_service/routers/planning.py:290` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/planning.py::set_indicative_context` | `src/execution_service/routers/planning.py:293` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `error` | `src/execution_service/routers/planning.py:297` |
| 1 | `src/execution_service/routers/planning.py::set_indicative_context` | `HTTPException` | `src/execution_service/routers/planning.py:300` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:41` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |

> _Evidence_: `src/execution_service/routers/planning.py:262` (confidence 0.60)

## Flow: POST /{journey_id}/plan/complete
**Trigger:** `POST /{journey_id}/plan/complete`  
**Entry:** `src/execution_service/routers/planning.py::complete_planning`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `post` | `src/execution_service/routers/planning.py:305` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py:306` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `Depends` | `src/execution_service/routers/planning.py:308` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src/execution_service/routers/planning.py:309` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src/execution_service/routers/planning.py:310` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src/execution_service/routers/planning.py:311` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `Header` | `src/execution_service/routers/planning.py:312` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/planning.py:315` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/planning.py:316` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/planning.py:317` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `info` | `src/execution_service/routers/planning.py:319` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/planning.py:323` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/planning.py:324` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/planning.py:327` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `HTTPException` | `src/execution_service/routers/planning.py:329` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py::complete_planning` | `src/execution_service/routers/planning.py:332` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `error` | `src/execution_service/routers/planning.py:334` |
| 1 | `src/execution_service/routers/planning.py::complete_planning` | `HTTPException` | `src/execution_service/routers/planning.py:335` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/execute.py:41` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:37` |

> _Evidence_: `src/execution_service/routers/planning.py:305` (confidence 0.60)

## Flow: GET /{journey_id}/steps/{step_id}
**Trigger:** `GET /{journey_id}/steps/{step_id}`  
**Entry:** `src/execution_service/routers/steps.py::get_step_result`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `get` | `src/execution_service/routers/steps.py:20` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py:24` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `Depends` | `src/execution_service/routers/steps.py:27` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `Header` | `src/execution_service/routers/steps.py:28` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `Header` | `src/execution_service/routers/steps.py:29` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `Header` | `src/execution_service/routers/steps.py:30` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `Header` | `src/execution_service/routers/steps.py:31` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/steps.py:34` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/steps.py:35` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/steps.py:36` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `info` | `src/execution_service/routers/steps.py:38` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/steps.py:42` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py:44` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `HTTPException` | `src/execution_service/routers/steps.py:50` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/models/responses.py::StepResultResponse` | `src/execution_service/routers/steps.py:54` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `warning` | `src/execution_service/routers/steps.py:58` |
| 1 | `src/execution_service/routers/steps.py::get_step_result` | `HTTPException` | `src/execution_service/routers/steps.py:59` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py:34` |
| 2 | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:37` |
| 2 | `src/execution_service/models/responses.py::StepResultResponse` | `src/execution_service/models/responses.py::StepResultResponse` | `src/execution_service/models/responses.py:50` |
| 3 | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py::set_journey_store_service` | `src/execution_service/routers/journeys.py:51` |

> _Evidence_: `src/execution_service/routers/steps.py:20` (confidence 0.60)

## Flow: PUT /{journey_id}/steps/{step_id}/output
**Trigger:** `PUT /{journey_id}/steps/{step_id}/output`  
**Entry:** `src/execution_service/routers/steps.py::update_step_output`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `put` | `src/execution_service/routers/steps.py:65` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py:69` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `Depends` | `src/execution_service/routers/steps.py:73` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src/execution_service/routers/steps.py:74` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src/execution_service/routers/steps.py:75` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src/execution_service/routers/steps.py:76` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `Header` | `src/execution_service/routers/steps.py:77` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/steps.py:84` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/steps.py:85` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/steps.py:86` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `info` | `src/execution_service/routers/steps.py:88` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/steps.py:92` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py:96` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `HTTPException` | `src/execution_service/routers/steps.py:102` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `warning` | `src/execution_service/routers/steps.py:109` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `HTTPException` | `src/execution_service/routers/steps.py:110` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py:117` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `error` | `src/execution_service/routers/steps.py:124` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `HTTPException` | `src/execution_service/routers/steps.py:125` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/routers/steps.py::get_step_result` | `src/execution_service/routers/steps.py:131` |
| 1 | `src/execution_service/routers/steps.py::update_step_output` | `src/execution_service/models/responses.py::StepResultResponse` | `src/execution_service/routers/steps.py:136` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

> _Evidence_: `src/execution_service/routers/steps.py:65` (confidence 0.60)

## Flow: GET /{journey_id}/stream
**Trigger:** `GET /{journey_id}/stream`  
**Entry:** `src/execution_service/routers/stream.py::stream_journey_events`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src/execution_service/routers/stream.py:26` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/stream.py:27` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Depends` | `src/execution_service/routers/stream.py:29` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src/execution_service/routers/stream.py:30` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src/execution_service/routers/stream.py:31` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src/execution_service/routers/stream.py:32` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `Header` | `src/execution_service/routers/stream.py:33` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `stream` | `src/execution_service/routers/stream.py:36` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/routers/stream.py:41` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/routers/stream.py:42` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/routers/stream.py:43` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `info` | `src/execution_service/routers/stream.py:45` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/journeys.py::_get_journey_store` | `src/execution_service/routers/stream.py:49` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/execute.py::_get_execution_client` | `src/execution_service/routers/stream.py:50` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/stream.py:54` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `HTTPException` | `src/execution_service/routers/stream.py:59` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src/execution_service/routers/stream.py:61` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `HTTPException` | `src/execution_service/routers/stream.py:63` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `src/execution_service/routers/stream.py::event_stream` | `src/execution_service/routers/stream.py:68` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `dumps` | `src/execution_service/routers/stream.py:84` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `sleep` | `src/execution_service/routers/stream.py:89` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `query_execution_events` | `src/execution_service/routers/stream.py:91` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src/execution_service/routers/stream.py:95` |
| 1 | `src/execution_service/routers/stream.py::stream_journey_events` | `get` | `src/execution_service/routers/stream.py:96` |

> _Evidence_: `src/execution_service/routers/stream.py:26` (confidence 0.60)

## Flow: GET /example
**Trigger:** `GET /example`  
**Entry:** `src/execution_service/utils/validation.py::validated_optional_headers`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/execution_service/utils/validation.py:90` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `Header` | `src/execution_service/utils/validation.py:91` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `Header` | `src/execution_service/utils/validation.py:92` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `Header` | `src/execution_service/utils/validation.py:93` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `get` | `src/execution_service/utils/validation.py:100` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `example` | `src/execution_service/utils/validation.py:101` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `Depends` | `src/execution_service/utils/validation.py:102` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/execution_service/utils/validation.py:109` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/execution_service/utils/validation.py:110` |
| 1 | `src/execution_service/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/execution_service/utils/validation.py:111` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py:93` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:112` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:113` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:114` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

> _Evidence_: `src/execution_service/utils/validation.py:90` (confidence 0.60)

## Flow: GET /.well-known/agent.json
**Trigger:** `GET /.well-known/agent.json`  
**Entry:** `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `get` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `Card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:299` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:302` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:303` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:313` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `get_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:314` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `HTTPException` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:317` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:109` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:135` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_all_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:200` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:214` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:272` |

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` (confidence 0.60)

## Flow: GET /.well-known/agent-card.json
**Trigger:** `GET /.well-known/agent-card.json`  
**Entry:** `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `get` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `Card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:328` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:331` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:332` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:344` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `get_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:345` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm` | `HTTPException` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:348` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:109` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:135` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_all_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:200` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:214` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:272` |

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` (confidence 0.60)

## Flow: GET /v1/a2a/agents
**Trigger:** `GET /v1/a2a/agents`  
**Entry:** `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `get` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:359` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:362` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:363` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:364` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:365` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:366` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:367` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:368` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:376` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:383` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `split` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:385` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `split` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:386` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `split` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:387` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:392` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 2 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` (confidence 0.60)

## Flow: GET /v1/a2a/agents/{agent_id}
**Trigger:** `GET /v1/a2a/agents/{agent_id}`  
**Entry:** `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `get` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:401` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:403` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `get_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:404` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `HTTPException` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:407` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:109` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:135` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_all_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:200` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:214` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:272` |
| 3 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:163` |
| 3 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:171` |

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` (confidence 0.60)

## Flow: GET /v1/a2a/agents/{agent_id}/skills
**Trigger:** `GET /v1/a2a/agents/{agent_id}/skills`  
**Entry:** `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `get` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:421` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:423` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `get_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:424` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills` | `HTTPException` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:427` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:109` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:135` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_all_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:200` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:214` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:272` |
| 3 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:163` |
| 3 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:171` |

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` (confidence 0.60)

## Flow: POST /v1/a2a/match/skills
**Trigger:** `POST /v1/a2a/match/skills`  
**Entry:** `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `post` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:456` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:463` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `get_all_agent_cards` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:464` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:473` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:473` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:474` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:474` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `any` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:480` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `any` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:486` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `append` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:492` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `append` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:503` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:503` |
| 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `sort` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:510` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_all_agent_cards` | `tests/agent_registry_app.py::get_all_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` (confidence 0.60)

## Flow: GET /{agent_id}
**Trigger:** `GET /{agent_id}`  
**Entry:** `src/reinvention_ai_integration_hub/routers/agents.py::get_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `get` | `src/reinvention_ai_integration_hub/routers/agents.py:37` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `src/reinvention_ai_integration_hub/routers/agents.py:38` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `Depends` | `src/reinvention_ai_integration_hub/routers/agents.py:40` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `Header` | `src/reinvention_ai_integration_hub/routers/agents.py:41` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `payload` | `src/reinvention_ai_integration_hub/routers/agents.py:47` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/routers/agents.py:49` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:51` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::get_agent` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:55` |
| 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:163` |
| 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:171` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:37` (confidence 0.60)

## Flow: DELETE /{agent_id}
**Trigger:** `DELETE /{agent_id}`  
**Entry:** `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `delete` | `src/reinvention_ai_integration_hub/routers/agents.py:151` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `src/reinvention_ai_integration_hub/routers/agents.py:152` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `Depends` | `src/reinvention_ai_integration_hub/routers/agents.py:154` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `Header` | `src/reinvention_ai_integration_hub/routers/agents.py:155` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/routers/agents.py:162` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:164` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:167` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `src/reinvention_ai_integration_hub/routers/agents.py:169` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:171` |
| 2 | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py:267` |
| 2 | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py:275` |
| 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:163` |
| 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:171` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:151` (confidence 0.60)

## Flow: PATCH /{agent_id}
**Trigger:** `PATCH /{agent_id}`  
**Entry:** `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `patch` | `src/reinvention_ai_integration_hub/routers/agents.py:183` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src/reinvention_ai_integration_hub/routers/agents.py:184` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `Depends` | `src/reinvention_ai_integration_hub/routers/agents.py:186` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `Header` | `src/reinvention_ai_integration_hub/routers/agents.py:187` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `Body` | `src/reinvention_ai_integration_hub/routers/agents.py:188` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:198` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `tests/agent_registry_app.py::get_agent_by_id` | `src/reinvention_ai_integration_hub/routers/agents.py:203` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:205` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:208` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `tests/agent_registry_app.py::update_agent` | `src/reinvention_ai_integration_hub/routers/agents.py:210` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` | `src/reinvention_ai_integration_hub/routers/agents.py:212` |
| 1 | `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/agents.py:215` |
| 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:163` |
| 2 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:171` |
| 2 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py:242` |
| 2 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py:252` |
| 2 | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` | `src/reinvention_ai_integration_hub/models/agent_registry.py:249` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:183` (confidence 0.60)

## Flow: POST /completions
**Trigger:** `POST /completions`  
**Entry:** `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `post` | `src/reinvention_ai_integration_hub/routers/chat.py:148` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py:149` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Depends` | `src/reinvention_ai_integration_hub/routers/chat.py:152` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:153` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:154` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:157` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:160` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `perf_counter` | `src/reinvention_ai_integration_hub/routers/chat.py:165` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/routers/chat.py:166` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/routers/chat.py:167` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/routers/chat.py:168` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `info` | `src/reinvention_ai_integration_hub/routers/chat.py:171` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `model_copy` | `src/reinvention_ai_integration_hub/routers/chat.py:176` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_semantic_cache_gate` | `src/reinvention_ai_integration_hub/routers/chat.py:177` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `hasattr` | `src/reinvention_ai_integration_hub/routers/chat.py:183` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `get_semantic_completion` | `src/reinvention_ai_integration_hub/routers/chat.py:186` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `model_dump_json` | `src/reinvention_ai_integration_hub/routers/chat.py:193` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `create_cached_hit_workflow_id` | `src/reinvention_ai_integration_hub/routers/chat.py:195` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_extract_workflow_id` | `src/reinvention_ai_integration_hub/routers/chat.py:198` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_refresh_cached_completion_workflow_id` | `src/reinvention_ai_integration_hub/routers/chat.py:205` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `info` | `src/reinvention_ai_integration_hub/routers/chat.py:210` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `src/reinvention_ai_integration_hub/routers/chat.py::_ms_since` | `src/reinvention_ai_integration_hub/routers/chat.py:219` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `warning` | `src/reinvention_ai_integration_hub/routers/chat.py:226` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions` | `chat_completion` | `src/reinvention_ai_integration_hub/routers/chat.py:232` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:148` (confidence 0.60)

## Flow: POST /completions/stream
**Trigger:** `POST /completions/stream`  
**Entry:** `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `post` | `src/reinvention_ai_integration_hub/routers/chat.py:282` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py:283` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Depends` | `src/reinvention_ai_integration_hub/routers/chat.py:285` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:286` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:287` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:290` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:293` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `backend` | `src/reinvention_ai_integration_hub/routers/chat.py:297` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `perf_counter` | `src/reinvention_ai_integration_hub/routers/chat.py:298` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/routers/chat.py:299` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/routers/chat.py:300` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/routers/chat.py:301` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `info` | `src/reinvention_ai_integration_hub/routers/chat.py:304` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `model_copy` | `src/reinvention_ai_integration_hub/routers/chat.py:309` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_semantic_cache_gate` | `src/reinvention_ai_integration_hub/routers/chat.py:310` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `hasattr` | `src/reinvention_ai_integration_hub/routers/chat.py:316` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `get_semantic_stream` | `src/reinvention_ai_integration_hub/routers/chat.py:318` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `create_cached_hit_workflow_id` | `src/reinvention_ai_integration_hub/routers/chat.py:325` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_extract_workflow_id` | `src/reinvention_ai_integration_hub/routers/chat.py:328` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_refresh_cached_payload_workflow_id` | `src/reinvention_ai_integration_hub/routers/chat.py:335` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `info` | `src/reinvention_ai_integration_hub/routers/chat.py:340` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_ms_since` | `src/reinvention_ai_integration_hub/routers/chat.py:353` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `StreamingResponse` | `src/reinvention_ai_integration_hub/routers/chat.py:357` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::_yield_cached_sse` | `src/reinvention_ai_integration_hub/routers/chat.py:358` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:282` (confidence 0.60)

## Flow: GET /journeys/{journey_id}/reconnect/stream
**Trigger:** `GET /journeys/{journey_id}/reconnect/stream`  
**Entry:** `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `get` | `src/reinvention_ai_integration_hub/routers/chat.py:415` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/routers/chat.py:416` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Depends` | `src/reinvention_ai_integration_hub/routers/chat.py:418` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:419` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:420` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:421` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:422` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/routers/chat.py:425` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/routers/chat.py:426` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/routers/chat.py:427` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/routers/chat.py:429` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::reconnect_journey_stream` | `StreamingResponse` | `src/reinvention_ai_integration_hub/routers/chat.py:437` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6825` |
| 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6829` |
| 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::_state_dict_to_workflow` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6834` |
| 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/core/planning_orchestrator.py::AgentActivityEmitter` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6859` |
| 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/execution_service/routers/stream.py::stream_journey_events` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6863` |
| 2 | `src/reinvention_ai_integration_hub/services/journey_builder_service.py::JourneyBuilderService.reconnect_workflow_stream` | `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py::emit_control_team_event` | `src/reinvention_ai_integration_hub/services/journey_builder_service.py:6921` |
| 3 | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src/reinvention_ai_integration_hub/services/execution_service_client.py:511` |
| 3 | `src/reinvention_ai_integration_hub/services/execution_service_client.py::get_execution_service_client` | `src/reinvention_ai_integration_hub/services/execution_service_client.py::ExecutionServiceClient` | `src/reinvention_ai_integration_hub/services/execution_service_client.py:515` |
| 3 | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py::get_journey_state` | `src/execution_service/routers/journeys.py:101` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:415` (confidence 0.60)

## Flow: POST /cache/invalidate
**Trigger:** `POST /cache/invalidate`  
**Entry:** `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `post` | `src/reinvention_ai_integration_hub/routers/chat.py:448` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `src/reinvention_ai_integration_hub/routers/chat.py:449` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `Depends` | `src/reinvention_ai_integration_hub/routers/chat.py:450` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `Header` | `src/reinvention_ai_integration_hub/routers/chat.py:451` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `Query` | `src/reinvention_ai_integration_hub/routers/chat.py:452` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `invalidate_key` | `src/reinvention_ai_integration_hub/routers/chat.py:461` |
| 1 | `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache` | `invalidate_tenant` | `src/reinvention_ai_integration_hub/routers/chat.py:464` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/chat.py:448` (confidence 0.60)

## Flow: GET /{chat_id}
**Trigger:** `GET /{chat_id}`  
**Entry:** `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `get` | `src/reinvention_ai_integration_hub/routers/evaluation.py:15` |
| 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src/reinvention_ai_integration_hub/routers/evaluation.py:16` |
| 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `src/reinvention_ai_integration_hub/services/evaluation_service.py::get_evaluation_result` | `src/reinvention_ai_integration_hub/routers/evaluation.py:26` |
| 1 | `src/reinvention_ai_integration_hub/routers/evaluation.py::get_evaluation` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/evaluation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/services/evaluation_service.py::get_evaluation_result` | `src/reinvention_ai_integration_hub/services/evaluation_service.py::get_evaluation_result` | `src/reinvention_ai_integration_hub/services/evaluation_service.py:41` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/evaluation.py:15` (confidence 0.60)

## Flow: GET /
**Trigger:** `GET /`  
**Entry:** `src/reinvention_ai_integration_hub/routers/health.py::root`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::root` | `get` | `src/reinvention_ai_integration_hub/routers/health.py:12` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::root` | `tests/agent_registry_app.py::root` | `src/reinvention_ai_integration_hub/routers/health.py:13` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::root` | `Depends` | `src/reinvention_ai_integration_hub/routers/health.py:13` |
| 2 | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py:93` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/health.py:12` (confidence 0.60)

## Flow: GET /health
**Trigger:** `GET /health`  
**Entry:** `src/reinvention_ai_integration_hub/routers/health.py::health_check`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `get` | `src/reinvention_ai_integration_hub/routers/health.py:28` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `tests/agent_registry_app.py::health_check` | `src/reinvention_ai_integration_hub/routers/health.py:29` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `Depends` | `src/reinvention_ai_integration_hub/routers/health.py:29` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `utcnow` | `src/reinvention_ai_integration_hub/routers/health.py:33` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `isoformat` | `src/reinvention_ai_integration_hub/routers/health.py:33` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `getenv` | `src/reinvention_ai_integration_hub/routers/health.py:35` |
| 1 | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | `lower` | `src/reinvention_ai_integration_hub/routers/health.py:35` |
| 2 | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py:119` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/health.py:28` (confidence 0.60)

## Flow: GET /models
**Trigger:** `GET /models`  
**Entry:** `src/reinvention_ai_integration_hub/routers/models.py::list_models`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src/reinvention_ai_integration_hub/routers/models.py:22` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `src/reinvention_ai_integration_hub/routers/models.py:23` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `Depends` | `src/reinvention_ai_integration_hub/routers/models.py:24` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `Header` | `src/reinvention_ai_integration_hub/routers/models.py:25` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get_tenant_config` | `src/reinvention_ai_integration_hub/routers/models.py:31` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/models.py:33` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `info` | `src/reinvention_ai_integration_hub/routers/models.py:37` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `s` | `src/reinvention_ai_integration_hub/routers/models.py:38` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `lower` | `src/reinvention_ai_integration_hub/routers/models.py:49` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `info` | `src/reinvention_ai_integration_hub/routers/models.py:55` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `rstrip` | `src/reinvention_ai_integration_hub/routers/models.py:56` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `AsyncClient` | `src/reinvention_ai_integration_hub/routers/models.py:62` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src/reinvention_ai_integration_hub/routers/models.py:63` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `raise_for_status` | `src/reinvention_ai_integration_hub/routers/models.py:64` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `json` | `src/reinvention_ai_integration_hub/routers/models.py:65` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src/reinvention_ai_integration_hub/routers/models.py:66` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `any` | `src/reinvention_ai_integration_hub/routers/models.py:68` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `get` | `src/reinvention_ai_integration_hub/routers/models.py:68` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `lower` | `src/reinvention_ai_integration_hub/routers/models.py:68` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `error` | `src/reinvention_ai_integration_hub/routers/models.py:72` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/models.py:78` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `error` | `src/reinvention_ai_integration_hub/routers/models.py:83` |
| 1 | `src/reinvention_ai_integration_hub/routers/models.py::list_models` | `HTTPException` | `src/reinvention_ai_integration_hub/routers/models.py:84` |
| 2 | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore.get_tenant_config` | `spikes/SHARED-001/metadata/global_metadata.py::GlobalMetadataStore` | `spikes/SHARED-001/metadata/global_metadata.py:41` |

> _Evidence_: `src/reinvention_ai_integration_hub/routers/models.py:22` (confidence 0.60)

## Flow: GET /example
**Trigger:** `GET /example`  
**Entry:** `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py:93` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Header` | `src/reinvention_ai_integration_hub/utils/validation.py:94` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Header` | `src/reinvention_ai_integration_hub/utils/validation.py:95` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Header` | `src/reinvention_ai_integration_hub/utils/validation.py:96` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `get` | `src/reinvention_ai_integration_hub/utils/validation.py:103` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `example` | `src/reinvention_ai_integration_hub/utils/validation.py:104` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `Depends` | `src/reinvention_ai_integration_hub/utils/validation.py:105` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:112` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:113` |
| 1 | `src/reinvention_ai_integration_hub/utils/validation.py::validated_optional_headers` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:114` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_trace_id` | `src/reinvention_ai_integration_hub/utils/validation.py:28` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_transaction_id` | `src/reinvention_ai_integration_hub/utils/validation.py:46` |
| 2 | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py::validate_product_caller` | `src/reinvention_ai_integration_hub/utils/validation.py:64` |

> _Evidence_: `src/reinvention_ai_integration_hub/utils/validation.py:93` (confidence 0.60)

## Flow: GET /
**Trigger:** `GET /`  
**Entry:** `tests/agent_registry_app.py::root`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::root` | `get` | `tests/agent_registry_app.py:92` |
| 1 | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py::root` | `tests/agent_registry_app.py:93` |

> _Evidence_: `tests/agent_registry_app.py:92` (confidence 0.60)

## Flow: GET /health
**Trigger:** `GET /health`  
**Entry:** `tests/agent_registry_app.py::health_check`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::health_check` | `get` | `tests/agent_registry_app.py:118` |
| 1 | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py:119` |
| 1 | `tests/agent_registry_app.py::health_check` | `utcnow` | `tests/agent_registry_app.py:123` |
| 1 | `tests/agent_registry_app.py::health_check` | `isoformat` | `tests/agent_registry_app.py:123` |

> _Evidence_: `tests/agent_registry_app.py:118` (confidence 0.60)

## Flow: GET /v1/agents
**Trigger:** `GET /v1/agents`  
**Entry:** `tests/agent_registry_app.py::get_all_agents`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::get_all_agents` | `get` | `tests/agent_registry_app.py:133` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py:134` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `agents` | `tests/agent_registry_app.py:143` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `type` | `tests/agent_registry_app.py:144` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `provider` | `tests/agent_registry_app.py:145` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `get_agents_by_type` | `tests/agent_registry_app.py:149` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `get_agents_by_provider` | `tests/agent_registry_app.py:151` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py::get_all_agents` | `tests/agent_registry_app.py:153` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `error` | `tests/agent_registry_app.py:158` |
| 1 | `tests/agent_registry_app.py::get_all_agents` | `HTTPException` | `tests/agent_registry_app.py:159` |
| 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_type` | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/repositories/agent_registry_repository.py:298` |
| 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_type` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/execution_service/repositories/agent_registry_repository.py:312` |
| 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_provider` | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/repositories/agent_registry_repository.py:339` |
| 2 | `src/execution_service/repositories/agent_registry_repository.py::AgentRegistryRepository.get_agents_by_provider` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/execution_service/repositories/agent_registry_repository.py:353` |
| 3 | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/executor/activity.py:81` |
| 3 | `src/execution_service/executor/activity.py::_get_session` | `src/execution_service/executor/activity.py::_TCPKeepaliveAdapter` | `src/execution_service/executor/activity.py:95` |
| 3 | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:29` |
| 3 | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py::_record_to_agent` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` | `src/reinvention_ai_integration_hub/repositories/agent_registry_repository.py:39` |
| 4 | `src/execution_service/executor/activity.py::_TCPKeepaliveAdapter` | `src/execution_service/executor/activity.py::_TCPKeepaliveAdapter` | `src/execution_service/executor/activity.py:54` |
| 4 | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` | `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` | `src/reinvention_ai_integration_hub/models/agent_registry.py:109` |

> _Evidence_: `tests/agent_registry_app.py:133` (confidence 0.60)

## Flow: GET /v1/agents/{agent_id}
**Trigger:** `GET /v1/agents/{agent_id}`  
**Entry:** `tests/agent_registry_app.py::get_agent_by_id`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::get_agent_by_id` | `get` | `tests/agent_registry_app.py:162` |
| 1 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:163` |
| 1 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py:171` |
| 1 | `tests/agent_registry_app.py::get_agent_by_id` | `HTTPException` | `tests/agent_registry_app.py:174` |
| 1 | `tests/agent_registry_app.py::get_agent_by_id` | `error` | `tests/agent_registry_app.py:181` |
| 1 | `tests/agent_registry_app.py::get_agent_by_id` | `HTTPException` | `tests/agent_registry_app.py:182` |

> _Evidence_: `tests/agent_registry_app.py:162` (confidence 0.60)

## Flow: GET /v1/agents/type/hyperscalar
**Trigger:** `GET /v1/agents/type/hyperscalar`  
**Entry:** `tests/agent_registry_app.py::get_hyperscalar_agents`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `get` | `tests/agent_registry_app.py:185` |
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `tests/agent_registry_app.py::get_hyperscalar_agents` | `tests/agent_registry_app.py:186` |
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `agents` | `tests/agent_registry_app.py:188` |
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `agents` | `tests/agent_registry_app.py:191` |
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `tests/agent_registry_app.py::get_hyperscalar_agents` | `tests/agent_registry_app.py:194` |
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `error` | `tests/agent_registry_app.py:198` |
| 1 | `tests/agent_registry_app.py::get_hyperscalar_agents` | `HTTPException` | `tests/agent_registry_app.py:199` |

> _Evidence_: `tests/agent_registry_app.py:185` (confidence 0.60)

## Flow: GET /v1/agents/type/framework
**Trigger:** `GET /v1/agents/type/framework`  
**Entry:** `tests/agent_registry_app.py::get_framework_agents`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `get` | `tests/agent_registry_app.py:202` |
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py:203` |
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `agents` | `tests/agent_registry_app.py:205` |
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `agents` | `tests/agent_registry_app.py:208` |
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py::get_framework_agents` | `tests/agent_registry_app.py:211` |
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `error` | `tests/agent_registry_app.py:215` |
| 1 | `tests/agent_registry_app.py::get_framework_agents` | `HTTPException` | `tests/agent_registry_app.py:216` |

> _Evidence_: `tests/agent_registry_app.py:202` (confidence 0.60)

## Flow: POST /v1/agents
**Trigger:** `POST /v1/agents`  
**Entry:** `tests/agent_registry_app.py::create_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::create_agent` | `post` | `tests/agent_registry_app.py:219` |
| 1 | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py:220` |
| 1 | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py:227` |
| 1 | `tests/agent_registry_app.py::create_agent` | `HTTPException` | `tests/agent_registry_app.py:232` |
| 1 | `tests/agent_registry_app.py::create_agent` | `error` | `tests/agent_registry_app.py:237` |
| 1 | `tests/agent_registry_app.py::create_agent` | `HTTPException` | `tests/agent_registry_app.py:238` |

> _Evidence_: `tests/agent_registry_app.py:219` (confidence 0.60)

## Flow: PATCH /v1/agents/{agent_id}
**Trigger:** `PATCH /v1/agents/{agent_id}`  
**Entry:** `tests/agent_registry_app.py::update_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::update_agent` | `patch` | `tests/agent_registry_app.py:241` |
| 1 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py:242` |
| 1 | `tests/agent_registry_app.py::update_agent` | `model` | `tests/agent_registry_app.py:249` |
| 1 | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py::update_agent` | `tests/agent_registry_app.py:252` |
| 1 | `tests/agent_registry_app.py::update_agent` | `HTTPException` | `tests/agent_registry_app.py:257` |
| 1 | `tests/agent_registry_app.py::update_agent` | `error` | `tests/agent_registry_app.py:262` |
| 1 | `tests/agent_registry_app.py::update_agent` | `HTTPException` | `tests/agent_registry_app.py:263` |

> _Evidence_: `tests/agent_registry_app.py:241` (confidence 0.60)

## Flow: DELETE /v1/agents/{agent_id}
**Trigger:** `DELETE /v1/agents/{agent_id}`  
**Entry:** `tests/agent_registry_app.py::delete_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::delete_agent` | `delete` | `tests/agent_registry_app.py:266` |
| 1 | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py:267` |
| 1 | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py::delete_agent` | `tests/agent_registry_app.py:275` |
| 1 | `tests/agent_registry_app.py::delete_agent` | `HTTPException` | `tests/agent_registry_app.py:280` |
| 1 | `tests/agent_registry_app.py::delete_agent` | `error` | `tests/agent_registry_app.py:285` |
| 1 | `tests/agent_registry_app.py::delete_agent` | `HTTPException` | `tests/agent_registry_app.py:286` |

> _Evidence_: `tests/agent_registry_app.py:266` (confidence 0.60)

## Flow: POST /v1/agents/{agent_id}/deactivate
**Trigger:** `POST /v1/agents/{agent_id}/deactivate`  
**Entry:** `tests/agent_registry_app.py::deactivate_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `post` | `tests/agent_registry_app.py:289` |
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py:290` |
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `agent` | `tests/agent_registry_app.py:292` |
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py::deactivate_agent` | `tests/agent_registry_app.py:298` |
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `HTTPException` | `tests/agent_registry_app.py:303` |
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `error` | `tests/agent_registry_app.py:308` |
| 1 | `tests/agent_registry_app.py::deactivate_agent` | `HTTPException` | `tests/agent_registry_app.py:309` |

> _Evidence_: `tests/agent_registry_app.py:289` (confidence 0.60)

## Flow: POST /v1/agents/{agent_id}/activate
**Trigger:** `POST /v1/agents/{agent_id}/activate`  
**Entry:** `tests/agent_registry_app.py::activate_agent`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::activate_agent` | `post` | `tests/agent_registry_app.py:312` |
| 1 | `tests/agent_registry_app.py::activate_agent` | `tests/agent_registry_app.py::activate_agent` | `tests/agent_registry_app.py:313` |
| 1 | `tests/agent_registry_app.py::activate_agent` | `tests/agent_registry_app.py::activate_agent` | `tests/agent_registry_app.py:321` |
| 1 | `tests/agent_registry_app.py::activate_agent` | `HTTPException` | `tests/agent_registry_app.py:326` |
| 1 | `tests/agent_registry_app.py::activate_agent` | `error` | `tests/agent_registry_app.py:331` |
| 1 | `tests/agent_registry_app.py::activate_agent` | `HTTPException` | `tests/agent_registry_app.py:332` |

> _Evidence_: `tests/agent_registry_app.py:312` (confidence 0.60)

## Flow: GET /v1/agents/cache/stats
**Trigger:** `GET /v1/agents/cache/stats`  
**Entry:** `tests/agent_registry_app.py::get_cache_stats`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::get_cache_stats` | `get` | `tests/agent_registry_app.py:335` |
| 1 | `tests/agent_registry_app.py::get_cache_stats` | `tests/agent_registry_app.py::get_cache_stats` | `tests/agent_registry_app.py:336` |
| 1 | `tests/agent_registry_app.py::get_cache_stats` | `tests/agent_registry_app.py::get_cache_stats` | `tests/agent_registry_app.py:341` |
| 1 | `tests/agent_registry_app.py::get_cache_stats` | `error` | `tests/agent_registry_app.py:345` |
| 1 | `tests/agent_registry_app.py::get_cache_stats` | `HTTPException` | `tests/agent_registry_app.py:346` |

> _Evidence_: `tests/agent_registry_app.py:335` (confidence 0.60)

## Flow: POST /v1/agents/cache/invalidate
**Trigger:** `POST /v1/agents/cache/invalidate`  
**Entry:** `tests/agent_registry_app.py::invalidate_cache`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::invalidate_cache` | `post` | `tests/agent_registry_app.py:349` |
| 1 | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py:350` |
| 1 | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py:355` |
| 1 | `tests/agent_registry_app.py::invalidate_cache` | `error` | `tests/agent_registry_app.py:359` |
| 1 | `tests/agent_registry_app.py::invalidate_cache` | `HTTPException` | `tests/agent_registry_app.py:360` |

> _Evidence_: `tests/agent_registry_app.py:349` (confidence 0.60)

## Flow: POST /v1/workflows/match
**Trigger:** `POST /v1/workflows/match`  
**Entry:** `tests/agent_registry_app.py::match_workflow`

| Depth | Caller | Callee | Source |
|---|---|---|---|
| 1 | `tests/agent_registry_app.py::match_workflow` | `post` | `tests/agent_registry_app.py:364` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `tests/agent_registry_app.py::match_workflow` | `tests/agent_registry_app.py:365` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `Header` | `tests/agent_registry_app.py:367` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `get_serialised_matches_from_json_hybrid` | `tests/agent_registry_app.py:380` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `getenv` | `tests/agent_registry_app.py:383` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `error` | `tests/agent_registry_app.py:386` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `HTTPException` | `tests/agent_registry_app.py:387` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `error` | `tests/agent_registry_app.py:389` |
| 1 | `tests/agent_registry_app.py::match_workflow` | `HTTPException` | `tests/agent_registry_app.py:390` |
| 2 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py::WorkflowMatchingService.get_serialised_matches_from_json_hybrid` | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py::TenantConfigRepository` | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:172` |
| 2 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py::WorkflowMatchingService.get_serialised_matches_from_json_hybrid` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:177` |
| 2 | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py::WorkflowMatchingService.get_serialised_matches_from_json_hybrid` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src/reinvention_ai_integration_hub/services/workflow_matching_service.py:191` |
| 3 | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py::TenantConfigRepository` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:20` |
| 3 | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py::TenantConfigRepository` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/repositories/tenant_config_repository.py:20` |
| 3 | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::HybridAgentMatcherError` | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:121` |
| 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:18` |
| 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py::MockConfigAdapter` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:39` |
| 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/mock_adapter.py::MockConfigAdapter` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:40` |
| 4 | `src/reinvention_ai_integration_hub/tenantconfig/factory.py::get_database_adapter` | `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py::AWSRDSPostgresAdapter` | `src/reinvention_ai_integration_hub/tenantconfig/factory.py:49` |

> _Evidence_: `tests/agent_registry_app.py:364` (confidence 0.60)

## Domain Entities
| Entity | Fields | Persisted | Source |
|---|---|---|---|
| `Settings` | `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_TOPIC_PREFIX` | ? | `event-library/src/event_library/config.py:4` |
| `EventContext` | `schema_version`, `tenant_id`, `region`, `trace_id`, `user_id`, `run_id`, `step_id`, `actor_type`… | no | `event-library/src/event_library/event_service.py:24` |
| `KafkaEvent` | `event_id`, `event_type`, `event_category`, `sub_topic`, `event_time`, `schema_version`, `tenant_id`, `region`… | no | `event-library/src/event_library/event_service.py:58` |
| `Settings` | `BACKEND_URL`, `ART_MCP_URL`, `GENWIZARD_MCP_URL`, `SYNOPS_MCP_URL`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, `KAFKA_ENABLED` | ? | `spikes/HUB-001/backend/app/core/config.py:8` |
| `BaseEvent` | `event_type`, `timestamp`, `correlation_ids`, `payload` | no | `spikes/HUB-001/backend/app/schemas/events.py:38` |
| `CorrelationIds` | `tenant_id`, `journey_id`, `workflow_run_id`, `trace_id` | no | `spikes/HUB-001/backend/app/schemas/events.py:10` |
| `Plan` | `name`, `description`, `steps`, `metadata`, `journey_id` | no | `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` |
| `PlanMetadata` | `version`, `author`, `created`, `schema_version` | no | `spikes/HUB-001/backend/app/schemas/plan_schema.py:30` |
| `Step` | `id`, `name`, `description`, `action`, `config` | no | `spikes/HUB-001/backend/app/schemas/plan_schema.py:8` |
| `CompileResponse` | `journeyId`, `status`, `message`, `stepCount` | no | `spikes/HUB-002/mcp-server/schemas.py:47` |
| `JourneyDefinition` | `name`, `description`, `steps`, `metadata` | no | `spikes/HUB-002/mcp-server/schemas.py:24` |
| `JourneyStep` | `id`, `name`, `description`, `action`, `config` | no | `spikes/HUB-002/mcp-server/schemas.py:15` |
| `ProgressNotification` | `runId`, `progress`, `currentStep`, `currentStepName`, `message`, `timestamp` | no | `spikes/HUB-002/mcp-server/schemas.py:98` |
| `RunResponse` | `runId`, `journeyId`, `status`, `message`, `sessionId` | no | `spikes/HUB-002/mcp-server/schemas.py:70` |
| `StatusResponse` | `runId`, `journeyId`, `status`, `progress`, `currentStep`, `currentStepName`, `completedSteps`, `totalSteps`… | no | `spikes/HUB-002/mcp-server/schemas.py:79` |
| `RunJourneyRequest` | `journeyId`, `sessionId` | no | `spikes/HUB-002/rest-api/server.py:32` |
| `CompiledJourney` | `id`, `name`, `version`, `type`, `description`, `entry_step_id`, `steps_by_id`, `edges`… | no | `spikes/HUB-003/compiler/models.py:83` |
| `Edge` | `source`, `target`, `condition`, `label` | no | `spikes/HUB-003/compiler/models.py:75` |
| `JourneyManifest` | `id`, `name`, `version`, `description`, `type`, `inputs`, `outputs`, `metadata`… | no | `spikes/HUB-003/compiler/models.py:52` |
| `JourneyStep` | `id`, `name`, `kind`, `tool`, `params`, `next`, `on_error`, `conditions`… | no | `spikes/HUB-003/compiler/models.py:38` |
| `StepConditions` | `on_success`, `on_failure`, `switch` | no | `spikes/HUB-003/compiler/models.py:14` |
| `StepHuman` | `role`, `approvalType`, `timeout`, `fallback`, `formSchema` | no | `spikes/HUB-003/compiler/models.py:29` |
| `StepLoop` | `mode`, `condition`, `collection`, `maxIterations` | no | `spikes/HUB-003/compiler/models.py:21` |
| `TemporalConfig` | `host`, `port`, `namespace`, `task_queue`, `workflow_timeout`, `activity_timeout`, `retry_policy_max_attempts` | no | `spikes/HUB-003/temporal_executor/config.py:9` |
| `KafkaConfig` | `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, `MANIFEST_EVENTS_TOPIC`, `CONSUMER_GROUP_ID`, `KAFKA_ENABLED` | ? | `spikes/HUB-004/config.py:8` |
| `TenantDataRequest` | `tenant_id`, `region` | no | `spikes/SHARED-001/api/main.py:22` |
| `TenantDataResponse` | `success`, `tenant_id`, `region`, `data`, `error` | no | `spikes/SHARED-001/api/main.py:28` |
| `JourneyRequest` | `tenant_id`, `action`, `payload` | no | `spikes/SHARED-002/services/hub/main.py:14` |
| `StoreRequest` | `tenant_id`, `action`, `payload` | no | `spikes/SHARED-002/services/memory/main.py:14` |
| `ExecutionResult` | `status`, `steps`, `total_duration_ms`, `steps_completed`, `steps_failed`, `steps_skipped`, `error`, `metadata`… | no | `src/execution_service/executor/models.py:399` |
| `HITLDecision` | `step_id`, `decision`, `approved_by`, `comment`, `timestamp` | no | `src/execution_service/executor/models.py:314` |
| `HITLStepConfig` | `requires_approval`, `approval_mode`, `approval_timeout_hours`, `prompt` | no | `src/execution_service/executor/models.py:295` |
| `HITLToolResponse` | `execution_id`, `step_id`, `tool_name`, `tool_index`, `scenario`, `selected_value`, `provided_inputs`, `file_content`… | no | `src/execution_service/executor/models.py:330` |
| `NormalizedPlan` | `steps`, `metadata` | no | `src/execution_service/executor/models.py:129` |
| `NormalizedStep` | `step_id`, `step_number`, `name`, `description`, `matched_agent_id`, `matched_agent_name`, `matched_agent_provider`, `justification`… | no | `src/execution_service/executor/models.py:64` |
| `ResolvedAgent` | `agent_id`, `agent_name`, `agent_type`, `provider`, `url`, `agent_card`, `runtime`, `marketplace_info`… | no | `src/execution_service/executor/models.py:150` |
| `StepContext` | `step`, `agent`, `tenant_id`, `execution_id`, `previous_results`, `caller_token`, `metadata` | no | `src/execution_service/executor/models.py:426` |
| `StepEvent` | `type`, `step`, `result`, `timestamp`, `message`, `execution_summary`, `total_steps`, `workflow_id`… | no | `src/execution_service/executor/models.py:237` |
| `StepResult` | `step_id`, `status`, `output`, `error`, `output_data`, `duration_ms`, `agent_used`, `metadata`… | no | `src/execution_service/executor/models.py:213` |
| `CreateJourneyRequest` | `phases`, `metadata` | no | `src/execution_service/models/requests.py:10` |
| `ExecuteJourneyRequest` | `phase_ids`, `step_ids`, `presigned_urls`, `conversation_summary` | no | `src/execution_service/models/requests.py:47` |
| `SendJourneyInputRequest` | `signal`, `step_id`, `comment`, `payload` | no | `src/execution_service/models/requests.py:75` |
| `UpdateJourneyRequest` | `phases`, `metadata` | no | `src/execution_service/models/requests.py:30` |
| `UpdateStepOutputRequest` | `output` | no | `src/execution_service/models/requests.py:93` |
| `CancelJourneyResponse` | `status`, `journey_id`, `action` | no | `src/execution_service/models/responses.py:64` |
| `CreateJourneyResponse` | `journey_id`, `status`, `created_at` | no | `src/execution_service/models/responses.py:11` |
| `JourneyPayloadResponse` | `journey_id`, `payload`, `created_at`, `updated_at` | no | `src/execution_service/models/responses.py:41` |
| `JourneyStateResponse` | `journey_id`, `status`, `current_step`, `steps_completed`, `steps_failed`, `steps_skipped`, `total_steps`, `awaiting_selection`… | no | `src/execution_service/models/responses.py:26` |
| `SendInputResponse` | `status`, `journey_id`, `signal`, `step_id` | no | `src/execution_service/models/responses.py:72` |
| `StepResultResponse` | `step_id`, `status`, `output`, `error`, `duration_ms`, `agent_used`, `started_at`, `completed_at`… | no | `src/execution_service/models/responses.py:50` |
| `UpdateJourneyResponse` | `journey_id`, `status` | no | `src/execution_service/models/responses.py:19` |
| `AgentMatch` | `agent_card`, `match_score`, `matched_skills`, `justification`, `score_breakdown` | no | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:120` |
| `DelegatedTask` | `task_id`, `agent_id`, `agent_card`, `requirements`, `state`, `state_history`, `messages`, `artifacts`… | no | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:136` |
| `TaskRequirements` | `description`, `required_skills`, `preferred_skills`, `input_modes`, `output_modes`, `requires_streaming`, `requires_push_notifications`, `requires_state_history`… | no | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:76` |
| `SkillMatchRequest` | `skills`, `inputModes`, `outputModes`, `requireAll` | no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:435` |
| `SkillMatchResult` | `agent`, `matchedSkills`, `matchScore` | no | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` |
| `HybridAgentMatcherResult` | `matches`, `raw_llm_response`, `inferred_skills_map` | no | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:125` |
| `RankedAgent` | `agent`, `agent_match`, `score` | no | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:98` |
| `StepAgentMatch` | `step`, `agent`, `agent_match`, `ranked_agents`, `skills`, `justification` | no | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:107` |
| `WorkflowStep` | `phase`, `phase_description`, `sub_phase`, `sub_phase_description`, `step_number`, `name`, `description`, `prerequisites`… | no | `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:31` |
| `TokenClaims` | `realm_id`, `user_id`, `token_str`, `raw` | no | `src/reinvention_ai_integration_hub/auth/dependency.py:44` |
| `MetadataContext` | `tenant_id`, `transaction_id`, `product_caller`, `model`, `session_id`, `custom_fields` | no | `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:12` |
| `StreamContext` | `tenant_id`, `transaction_id`, `product_caller`, `model`, `chat_id`, `session_id`, `start_time`, `chunk_index`… | no | `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:122` |
| `A2AAgentCapabilities` | `streaming`, `pushNotifications`, `stateTransitionHistory`, `extendedAgentCard`, `extensions` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:139` |
| `A2AAgentCard` | `name`, `description`, `agentId`, `version`, `supportedInterfaces`, `url`, `provider`, `capabilities`… | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204` |
| `A2AAgentProvider` | `organization`, `url` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:88` |
| `A2AAgentSkill` | `id`, `name`, `description`, `tags`, `examples`, `inputModes`, `outputModes` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99` |
| `A2ATask` | `id`, `agentId`, `state`, `stateHistory`, `messages`, `artifacts`, `metadata`, `createdAt`… | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` |
| `AgentCardSignature` | `algorithm`, `keyId`, `signature` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:192` |
| `AgentDiscoveryQuery` | `skill`, `tags`, `inputModes`, `outputModes`, `capabilities`, `provider` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` |
| `AgentDiscoveryResult` | `agents`, `total`, `query` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:444` |
| `CancelTaskRequest` | `taskId`, `reason` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:413` |
| `CancelTaskResponse` | `success`, `task`, `error` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:419` |
| `GetTaskRequest` | `taskId` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:403` |
| `GetTaskResponse` | `task` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:408` |
| `SecurityScheme` | `type`, `description`, `name`, `in_`, `scheme`, `bearer_format`, `flows`, `openid_connect_url` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:60` |
| `SendMessageRequest` | `taskId`, `message`, `metadata` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:391` |
| `SendMessageResponse` | `task` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:398` |
| `SupportedInterface` | `url`, `protocolBinding`, `protocolVersion` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:171` |
| `TaskArtifact` | `id`, `name`, `mimeType`, `data`, `metadata` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:326` |
| `TaskMessage` | `role`, `content`, `timestamp`, `metadata` | no | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:335` |
| `AgentCapabilities` | `streaming`, `pushNotifications`, `stateTransitionHistory` | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:62` |
| `AgentCard` | `name`, `description`, `url`, `version`, `documentationUrl`, `capabilities`, `defaultInputModes`, `defaultOutputModes` | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:74` |
| `AgentRegistry` | `agent_id`, `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, `url`, `protocol_version`… | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:109` |
| `AgentRegistryCreate` | `agent_id`, `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, `url`, `protocol_version`… | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:192` |
| `AgentRegistryUpdate` | `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, `url`, `protocol_version`, `agent_card`… | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:249` |
| `AgentSkill` | `id`, `name`, `description` | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:54` |
| `AgentUploadResponse` | `agent_id`, `agent_name`, `status`, `message`, `agent_card_fetched` | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:297` |
| `RuntimeConfig` | `type`, `protocol`, `http_config`, `input_schema`, `output_schema` | no | `src/reinvention_ai_integration_hub/models/agent_registry.py:91` |
| `AgenticMetadata` | `state`, `conversation_id`, `turn_count`, `message`, `pending_tool_calls`, `selected_tool_call_id`, `execution_payload`, `tool_activity`… | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:40` |
| `ChatCompletionChoice` | `index`, `message`, `finish_reason` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:329` |
| `ChatCompletionRequest` | `model`, `messages`, `temperature`, `top_p`, `n`, `stream`, `stop`, `max_tokens`… | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:201` |
| `ChatCompletionResponse` | `id`, `object`, `created`, `model`, `choices`, `usage`, `agentic_metadata` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:345` |
| `ChatCompletionUsage` | `prompt_tokens`, `completion_tokens`, `total_tokens` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:337` |
| `ChatMessage` | `role`, `content`, `name`, `tool_calls`, `tool_call_id`, `provider_specific_fields` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:107` |
| `ConversationSummary` | `summary`, `recent_messages`, `current_prompt` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:160` |
| `ConversationSummaryPrompt` | `role`, `content` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:153` |
| `DocumentReference` | `ingestion_id`, `document_name`, `document_type` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:140` |
| `MCPProviderFields` | `mcp_list_tools`, `mcp_tool_calls`, `mcp_call_results` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:93` |
| `MCPToolCallResult` | `tool_call_id`, `result`, `name` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:83` |
| `ToolCall` | `id`, `type`, `function` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:75` |
| `ToolOption` | `tool_call_id`, `tool_name`, `description`, `arguments`, `confidence`, `requires_approval` | no | `src/reinvention_ai_integration_hub/models/chat_completion.py:25` |
| `AskModeResult` | `formatted_context`, `has_context`, `search_attempted`, `avg_similarity`, `max_similarity`, `total_chunks`, `source_names`, `entities`… | no | `src/reinvention_ai_integration_hub/models/context_builder.py:577` |
| `ChatContext` | `documents` | no | `src/reinvention_ai_integration_hub/models/context_builder.py:533` |
| `ContextBuildResult` | `formatted_context`, `has_sa_plan`, `selected_sa`, `sa_plan`, `condensed_sa_plan`, `method_one_retrieval`, `source_name` | no | `src/reinvention_ai_integration_hub/models/context_builder.py:565` |
| `ContextBuilderConfig` | `enabled`, `retrieval_strategy`, `max_context_chars`, `fallback_to_llm_only`, `retrieval_triggers`, `context_sources`, `project_context`, `chat_context` | no | `src/reinvention_ai_integration_hub/models/context_builder.py:248` |
| `ContextSourceConfig` | `name`, `enabled`, `ask_mode`, `priority`, `applicable_phases`, `requires_synthesis`, `skill`, `event_source`… | no | `src/reinvention_ai_integration_hub/models/context_builder.py:122` |
| `EnterpriseMemorySourceConfig` | `base_url`, `tenant_id`, `classification_context`, `language`, `auth_audience`, `similarity_percentage`, `chunk_limit`, `timeout`… | no | `src/reinvention_ai_integration_hub/models/context_builder.py:65` |
| `ProjectContext` | `project_name`, `project_id`, `project_description`, `client`, `industry`, `documents`, `type`, `github_url`… | no | `src/reinvention_ai_integration_hub/models/context_builder.py:364` |
| `ProjectContextConfig` | `enabled`, `enterprise_memory` | no | `src/reinvention_ai_integration_hub/models/context_builder.py:229` |
| `ProjectDocument` | `ingestion_id` | no | `src/reinvention_ai_integration_hub/models/context_builder.py:355` |
| `RetrievalTriggers` | `indicative_journey`, `context_gathering`, `refined_journey`, `replan` | no | `src/reinvention_ai_integration_hub/models/context_builder.py:192` |
| `RetrievedContext` | `source_name`, `classification_context`, `chunks`, `total_results`, `search_query`, `requires_synthesis`, `error`, `entities`… | no | `src/reinvention_ai_integration_hub/models/context_builder.py:546` |
| `AccuracyResult` | `score`, `reasoning`, `issues` | no | `src/reinvention_ai_integration_hub/models/evaluation.py:27` |
| `EvaluationResult` | `chat_id`, `phase`, `status`, `faithfulness`, `accuracy`, `created_at`, `completed_at`, `error` | no | `src/reinvention_ai_integration_hub/models/evaluation.py:33` |
| `FaithfulnessResult` | `score`, `reasoning`, `verdict` | no | `src/reinvention_ai_integration_hub/models/evaluation.py:21` |
| `ExecuteRequest` | `workflow_id`, `step_selection` | no | `src/reinvention_ai_integration_hub/models/execute_request.py:10` |
| `CreateWorkflowRequest` | `goal` | no | `src/reinvention_ai_integration_hub/models/planning.py:151` |
| `Plan` | `id`, `rationale`, `phases`, `validation_results`, `has_hard_errors`, `created_at` | no | `src/reinvention_ai_integration_hub/models/planning.py:97` |
| `PlanPhase` | `phase_name`, `phase_description`, `sub_phases`, `steps` | no | `src/reinvention_ai_integration_hub/models/planning.py:88` |
| `PlanStep` | `id`, `step_number`, `step_name`, `step_description`, `tool_id`, `connector_id`, `depends_on`, `inputs`… | no | `src/reinvention_ai_integration_hub/models/planning.py:64` |
| `PlanSubPhase` | `sub_phase_name`, `sub_phase_description`, `steps` | no | `src/reinvention_ai_integration_hub/models/planning.py:80` |
| `ValidationResult` | `severity`, `code`, `message`, `step_id` | no | `src/reinvention_ai_integration_hub/models/planning.py:55` |
| `Workflow` | `id`, `tenant_id`, `goal`, `state`, `plan`, `pending_questions_xml`, `clarification_answers`, `tool_call_log`… | no | `src/reinvention_ai_integration_hub/models/planning.py:120` |
| `WorkflowResponse` | `workflow_id`, `state`, `plan`, `message` | no | `src/reinvention_ai_integration_hub/models/planning.py:155` |
| `AskModeConfig` | `enabled`, `general_source`, `workflow_source` | no | `src/reinvention_ai_integration_hub/models/tenant_config.py:9` |
| `LlmCacheConfig` | `semantic_cache_embedding_model`, `LOG_LEVEL`, `LLM_CACHE_ENABLED`, `LLM_SEMANTIC_CACHE_ENABLED`, `LLM_SEMANTIC_CACHE_INDEX`, `LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD`, `LLM_SEMANTIC_CACHE_MIN_TEXT_LEN`, `LLM_SEMANTIC_DEBUG_TOP_K`… | no | `src/reinvention_ai_integration_hub/models/tenant_config.py:66` |
| `TenantConfig` | `tenant_id`, `tenant_name`, `litellm_proxy_url`, `litellm_api_key`, `semantic_cache_embedding_model`, `llm_cache_config`, `LOG_LEVEL`, `LLM_CACHE_ENABLED`… | no | `src/reinvention_ai_integration_hub/models/tenant_config.py:144` |
| `WorkflowAskModeConfig` | `enabled`, `source_type`, `source_config`, `model`, `max_context_chars` | no | `src/reinvention_ai_integration_hub/models/tenant_config.py:29` |
| `WorkflowORM` | `id`, `tenant_id`, `goal`, `state`, `plan`, `pending_questions_xml`, `clarification_answers`, `tool_call_log`… | yes | `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:24` |
| `AgentStatusUpdate` | `is_active`, `enabled` | no | `src/reinvention_ai_integration_hub/routers/agents.py:19` |
| `ExecutionIntentResult` | `should_execute`, `phases`, `step_ids` | no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:31` |
| `UnifiedIntentResult` | `intent`, `phases`, `step_ids` | no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:40` |
| `UnifiedRoutingResult` | `intent`, `phases`, `step_ids` | no | `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:105` |
| `DocumentContent` | `ingestion_id`, `document_name`, `document_type`, `content`, `metadata` | no | `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:27` |
| `Config` | `SDK_API_KEYS`, `PROXY_URL`, `PROXY_API_KEY`, `PROXY_TIMEOUT`, `DEFAULT_MODEL`, `DEFAULT_TEMPERATURE`, `DEFAULT_MAX_TOKENS`, `LOG_LEVEL`… | ? | `src/reinvention_ai_integration_hub/services/litellm_service/config.py:9` |
| `_TenantCacheSettings` | `enabled`, `default_ttl_seconds`, `key_prefix`, `redis_url`, `semantic_enabled`, `semantic_distance_threshold`, `semantic_min_text_len`, `semantic_index_name`… | no | `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:47` |
| `AgentRegistryTable` | `agent_id`, `tenant_id`, `agent_name`, `display_name`, `agent_type`, `provider`, `url`, `protocol_version`… | yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:95` |
| `TenantConfigTable` | `tenant_id`, `tenant_name`, `litellm_proxy_url`, `litellm_api_key`, `llm_cache_config`, `mcp_server_urls`, `mcp_allowed_tools`, `enable_fallback_agent`… | yes | `src/reinvention_ai_integration_hub/tenantconfig/database.py:47` |

> _Evidence_: `event-library/src/event_library/config.py:4` (confidence 0.70)

> _Evidence_: `event-library/src/event_library/event_service.py:24` (confidence 0.70)

> _Evidence_: `event-library/src/event_library/event_service.py:58` (confidence 0.70)

> _Evidence_: `spikes/HUB-001/backend/app/core/config.py:8` (confidence 0.70)

> _Evidence_: `spikes/HUB-001/backend/app/schemas/events.py:10` (confidence 0.70)

> _Evidence_: `spikes/HUB-001/backend/app/schemas/events.py:38` (confidence 0.70)

> _Evidence_: `spikes/HUB-001/backend/app/schemas/plan_schema.py:8` (confidence 0.70)

> _Evidence_: `spikes/HUB-001/backend/app/schemas/plan_schema.py:30` (confidence 0.70)

> _Evidence_: `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/mcp-server/schemas.py:15` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/mcp-server/schemas.py:24` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/mcp-server/schemas.py:47` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/mcp-server/schemas.py:70` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/mcp-server/schemas.py:79` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/mcp-server/schemas.py:98` (confidence 0.70)

> _Evidence_: `spikes/HUB-002/rest-api/server.py:32` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:14` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:21` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:29` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:38` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:52` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:75` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/compiler/models.py:83` (confidence 0.70)

> _Evidence_: `spikes/HUB-003/temporal_executor/config.py:9` (confidence 0.70)

> _Evidence_: `spikes/HUB-004/config.py:8` (confidence 0.70)

> _Evidence_: `spikes/SHARED-001/api/main.py:22` (confidence 0.70)

> _Evidence_: `spikes/SHARED-001/api/main.py:28` (confidence 0.70)

> _Evidence_: `spikes/SHARED-002/services/hub/main.py:14` (confidence 0.70)

> _Evidence_: `spikes/SHARED-002/services/memory/main.py:14` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:64` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:129` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:150` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:213` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:237` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:295` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:314` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:330` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:399` (confidence 0.70)

> _Evidence_: `src/execution_service/executor/models.py:426` (confidence 0.70)

> _Evidence_: `src/execution_service/models/requests.py:10` (confidence 0.70)

> _Evidence_: `src/execution_service/models/requests.py:30` (confidence 0.70)

> _Evidence_: `src/execution_service/models/requests.py:47` (confidence 0.70)

> _Evidence_: `src/execution_service/models/requests.py:75` (confidence 0.70)

> _Evidence_: `src/execution_service/models/requests.py:93` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:11` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:19` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:26` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:41` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:50` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:64` (confidence 0.70)

> _Evidence_: `src/execution_service/models/responses.py:72` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:76` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:120` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:136` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:435` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:31` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:98` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:107` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:125` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/auth/dependency.py:44` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:12` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py:122` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:60` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:88` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:139` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:171` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:192` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:326` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:335` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:391` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:398` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:403` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:408` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:413` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:419` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:444` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:54` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:62` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:74` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:91` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:109` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:192` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:249` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/agent_registry.py:297` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:25` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:40` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:75` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:83` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:93` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:107` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:140` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:153` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:160` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:201` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:329` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:337` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/chat_completion.py:345` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:65` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:122` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:192` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:229` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:248` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:355` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:364` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:533` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:546` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:565` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/context_builder.py:577` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/evaluation.py:21` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/evaluation.py:27` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/evaluation.py:33` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/execute_request.py:10` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:55` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:64` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:80` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:88` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:97` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:120` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:151` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/planning.py:155` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/tenant_config.py:9` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/tenant_config.py:29` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/tenant_config.py:66` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/models/tenant_config.py:144` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/repositories/sqlalchemy_workflow_repository.py:24` (confidence 0.85)

> _Evidence_: `src/reinvention_ai_integration_hub/routers/agents.py:19` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:31` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:40` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:105` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:27` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/config.py:9` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/services/redis_llm_cache_service.py:47` (confidence 0.70)

> _Evidence_: `src/reinvention_ai_integration_hub/tenantconfig/database.py:47` (confidence 0.85)

> _Evidence_: `src/reinvention_ai_integration_hub/tenantconfig/database.py:95` (confidence 0.85)

## Entity-relationship diagram
Entities with typed fields. Edges derived from ORM relations (SQLAlchemy `relationship`, Django `ForeignKey/OneToOne/ManyToMany`, TypeORM `@ManyToOne/@OneToMany/...`) plus type-annotation inference; fallback to `*_id` naming convention for plain columns.

```mermaid
erDiagram
  A2AAgentCard {
    string name
    string description
    string agentId
    string version
    string supportedInterfaces
    string url
    string provider
    string capabilities
    string skills
    string securitySchemes
    string security
    string defaultInputModes
    string defaultOutputModes
    string iconUrl
    string documentationUrl
    string signatures
  }
  A2AAgentSkill {
    string id
    string name
    string description
    string tags
    string examples
    string inputModes
    string outputModes
  }
  A2ATask {
    string id
    string agentId
    string state
    string stateHistory
    string messages
    string artifacts
    string metadata
    date createdAt
    date updatedAt
    string completedAt
  }
  AgentDiscoveryResult {
    string agents
    int total
    string query
  }
  AgentMatch {
    string agent_card
    string match_score
    string matched_skills
    string justification
    string score_breakdown
  }
  AgenticMetadata {
    string state
    string conversation_id
    int turn_count
    string message
    string pending_tool_calls
    string selected_tool_call_id
    string execution_payload
    string tool_activity
    string workflow_id
  }
  ChatCompletionChoice {
    int index
    string message
    string finish_reason
  }
  ChatCompletionRequest {
    string model
    string messages
    string temperature
    string top_p
    string n
    string stream
    string stop
    string max_tokens
    string presence_penalty
    string frequency_penalty
    string user
    string documents
    string chat_id
    string conversation_id
    string tool_choice
    boolean agentic_mode
  }
  ChatCompletionResponse {
    string id
    string object
    int created
    string model
    string choices
    string usage
    string agentic_metadata
  }
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
  }
  CompiledJourney {
    string id
    string name
    string version
    string type
    string description
    string entry_step_id
    string steps_by_id
    string edges
    string metadata
  }
  ContextBuilderConfig {
    boolean enabled
    string retrieval_strategy
    int max_context_chars
    boolean fallback_to_llm_only
    string retrieval_triggers
    string context_sources
    string project_context
    string chat_context
  }
  ContextSourceConfig {
    string name
    boolean enabled
    boolean ask_mode
    int priority
    string applicable_phases
    boolean requires_synthesis
    string skill
    string event_source
    string enterprise_memory
  }
  ConversationSummary {
    string summary
    string recent_messages
    string current_prompt
  }
  DelegatedTask {
    string task_id
    string agent_id
    string agent_card
    string requirements
    string state
    string state_history
    string messages
    string artifacts
    string error
    date created_at
    date updated_at
    string completed_at
  }
  EnterpriseMemorySourceConfig {
    string base_url
    string tenant_id
    string classification_context
    string language
    string auth_audience
    int similarity_percentage
    int chunk_limit
    int timeout
    boolean method_one_retrieval
    boolean arc_retrieval
  }
  EventContext {
    string schema_version
    string tenant_id
    string region
    string trace_id
    string user_id
    string run_id
    string step_id
    string actor_type
    string workflow_id
    string connector_id
    string tool_id
    string artifact_id
    string memory_id
    string asset_id
    string document_id
    string status
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyStep {
    string id
    string name
    string kind
    string tool
    string params
    string next
    string on_error
    string conditions
    string loop
    string human
  }
  KafkaEvent {
    string event_id
    string event_type
    string event_category
    string sub_topic
    date event_time
    string schema_version
    string tenant_id
    string region
    string trace_id
    string run_id
    string user_id
    string actor_type
    string step_id
    string workflow_id
    string connector_id
    string tool_id
  }
  MCPProviderFields {
    string mcp_list_tools
    string mcp_tool_calls
    string mcp_call_results
  }
  MCPToolCallResult {
    string tool_call_id
    string result
    string name
  }
  NormalizedStep {
    string step_id
    string step_number
    string name
    string description
    string matched_agent_id
    string matched_agent_name
    string matched_agent_provider
    string justification
    string phase
    string phase_description
    string sub_phase
    string sub_phase_description
    string depends_on
    boolean is_parallelizable
    string tool_metadata
    string agent_metadata
  }
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  Plan {
    string id
    string rationale
    string phases
    string validation_results
    boolean has_hard_errors
    date created_at
  }
  PlanPhase {
    string phase_name
    string phase_description
    string sub_phases
    string steps
  }
  PlanStep {
    string id
    string step_number
    string step_name
    string step_description
    string tool_id
    string connector_id
    string depends_on
    string inputs
    string outputs
    boolean is_parallelizable
    string validation_results
  }
  ProjectContextConfig {
    boolean enabled
    string enterprise_memory
  }
  ProjectDocument {
    string ingestion_id
  }
  SkillMatchResult {
    string agent
    string matchedSkills
    string matchScore
  }
  Step {
    string id
    string name
    string description
    string action
    string config
  }
  StepAgentMatch {
    string step
    string agent
    string agent_match
    string ranked_agents
    string skills
    string justification
  }
  StepContext {
    string step
    string agent
    string tenant_id
    string execution_id
    string previous_results
    string caller_token
    string metadata
  }
  StepEvent {
    string type
    string step
    string result
    date timestamp
    string message
    string execution_summary
    string total_steps
    string workflow_id
    string hitl_context
  }
  StepResult {
    string step_id
    string status
    string output
    string error
    string output_data
    int duration_ms
    string agent_used
    string metadata
    string started_at
    string completed_at
  }
  TaskArtifact {
    string id
    string name
    string mimeType
    string data
    string metadata
  }
  TaskMessage {
    string role
    string content
    date timestamp
    string metadata
  }
  TenantConfig {
    string tenant_id
    string tenant_name
    string litellm_proxy_url
    string litellm_api_key
    string semantic_cache_embedding_model
    string llm_cache_config
    string LOG_LEVEL
    string LLM_CACHE_ENABLED
    string LLM_SEMANTIC_CACHE_ENABLED
    string LLM_SEMANTIC_CACHE_INDEX
    string LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD
    string LLM_SEMANTIC_CACHE_MIN_TEXT_LEN
    string LLM_SEMANTIC_DEBUG_TOP_K
    string LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS
    string LLM_CACHE_TTL_SECONDS
    string REDIS_URL
  }
  ToolCall {
    string id
    string type
    string function
  }
  ToolOption {
    string tool_call_id
    string tool_name
    string description
    string arguments
    string confidence
    boolean requires_approval
  }
  EventContext }o--|| Step : step_id
  KafkaEvent }o--|| Step : step_id
  Plan ||--o{ Step : steps
  CompiledJourney }o--|| JourneyStep : steps_by_id
  NormalizedStep }o--|| Step : step_id
  StepResult }o--|| Step : step_id
  StepEvent }o--|| NormalizedStep : step
  StepEvent }o--|| StepResult : result
  StepContext }o--|| NormalizedStep : step
  StepContext ||--o{ StepResult : previous_results
  AgentMatch }o--|| A2AAgentCard : agent_card
  AgentMatch ||--o{ A2AAgentSkill : matched_skills
  DelegatedTask }o--|| A2AAgentCard : agent_card
  DelegatedTask ||--o{ TaskMessage : messages
  DelegatedTask ||--o{ TaskArtifact : artifacts
  SkillMatchResult }o--|| A2AAgentCard : agent
  SkillMatchResult ||--o{ A2AAgentSkill : matchedSkills
  A2AAgentCard ||--o{ A2AAgentSkill : skills
  A2ATask ||--o{ TaskMessage : messages
  A2ATask ||--o{ TaskArtifact : artifacts
  AgentDiscoveryResult ||--o{ A2AAgentCard : agents
  ToolOption }o--|| ToolCall : tool_call_id
  AgenticMetadata ||--o{ ToolOption : pending_tool_calls
  MCPToolCallResult }o--|| ToolCall : tool_call_id
  MCPProviderFields ||--o{ ToolCall : mcp_tool_calls
  MCPProviderFields ||--o{ MCPToolCallResult : mcp_call_results
  ChatMessage ||--o{ ToolCall : tool_calls
  ChatMessage }o--|| ToolCall : tool_call_id
  ChatMessage }o--|| MCPProviderFields : provider_specific_fields
  ChatCompletionRequest ||--o{ ChatMessage : messages
  ChatCompletionRequest }o--|| ConversationSummary : conversation_summary
  ChatCompletionChoice }o--|| ChatMessage : message
  ChatCompletionResponse ||--o{ ChatCompletionChoice : choices
  ChatCompletionResponse }o--|| AgenticMetadata : agentic_metadata
  ContextSourceConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ProjectContextConfig }o--|| EnterpriseMemorySourceConfig : enterprise_memory
  ContextBuilderConfig ||--o{ ContextSourceConfig : context_sources
  ContextBuilderConfig }o--|| ProjectContextConfig : project_context
  ContextBuilderConfig }o--|| ProjectContextConfig : chat_context
  PlanPhase ||--o{ PlanStep : steps
  Plan ||--o{ PlanPhase : phases
```

> _Evidence_: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204`, `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99`, `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` (confidence 0.85)
