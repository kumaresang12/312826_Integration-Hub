# Enterprise multi-tenant AI/agent orchestration platform — LLM chat completion, agent registry (A2A/MCP), and durable multi-phase 'journey' workflow execution with Human-in-the-Loop Documentation — Bounded contexts

A bounded context is a self-consistent area of the domain — its own language, its own rules, its own model boundaries. Modules within a context speak the same dialect; modules across contexts may use the same word for different concepts (e.g. `Customer` in Billing vs Support). Sourced from the business-semantics agent's domain rollup; descriptions are LLM-derived against the modules it groups.

## `access control / policy enforcement for multi-tenant data connectors with data governance (residency, classification) concerns`

Modules participating in the 'access control / policy enforcement for multi-tenant data connectors with data governance (residency, classification) concerns' domain.

**Modules in this context:**

- `spikes/HUB-006/policy`

**Capabilities (1):**

- **policy** — Provides an OPA (Open Policy Agent)-style policy engine for enforcing deny-by-default access control on tenant connector operations. It validates requests against allowed connectors, operations, regions, data classifications, and data residency requirements, returning structured policy decisions. This module appears isolated in the dependency graph, functioning as a standalone policy evaluation component within the HUB-006 spike.

## `agent-to-agent (a2a) protocol integration and inter-agent task delegation/discovery`

Modules participating in the 'agent-to-agent (a2a) protocol integration and inter-agent task delegation/discovery' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching/a2a`

**Capabilities (1):**

- **a2a** — Implements the Agent-to-Agent (A2A) protocol layer for the agent_matching subsystem, providing agent discovery (via Agent Cards and skill-based matching), a client for delegating tasks to remote agents with lifecycle tracking, and an adapter that bridges the project's custom A2A protocol models with the official `a2a-sdk` types. Together these components enable both exposing local agents through standard A2A discovery endpoints and delegating work to remote A2A-compliant agents over HTTP or the SDK.

## `agentic ai orchestration and tool integration (llm agents, mcp tool protocol, agent-to-agent messaging, workflow planning)`

Modules participating in the 'agentic ai orchestration and tool integration (llm agents, mcp tool protocol, agent-to-agent messaging, workflow planning)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/core`

**Capabilities (1):**

- **core** — This module is the core engine of the AI integration hub, providing the central orchestration, execution, and protocol-handling machinery for agentic AI workflows. It houses the `AgenticOrchestrator` which drives multi-iteration LLM decision loops with tool use and approval gating, an MCP (Model Context Protocol) subsystem (`MCPConnector`, `MCPExecutor`) that bridges LiteLLM proxy with MCP tool servers for discovery and invocation, and an A2A (Agent-to-Agent) client (`A2ACaller`) for JSON-RPC based remote agent communication. It additionally provides planning primitives (`PlanValidator`, `PlanningOrchestrator`/SSE activity emitter, `WorkflowStateMachine`), tool call approval handling (`ToolCallHandler`), and dynamic skill/system-prompt loading (`SkillsLoader`). The module is marked isolated in the dependency graph, meaning no other packaged modules are shown as importing from or being imported by it in the provided graph block, though internally it references sibling packages like `models`, `services.agent_registry_service`, and its own submodules.

## `ai agent journey execution, streaming orchestration, and integration hub infrastructure`

Modules participating in the 'ai agent journey execution, streaming orchestration, and integration hub infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/helpers`

**Capabilities (1):**

- **helpers** — Provides a collection of shared helper utilities supporting the integration hub's journey execution and streaming infrastructure. Includes builders for structured lifecycle events (`EventBuilder`, `EventMapper`), metadata construction (`MetadataBuilder`), SSE stream enrichment (`StreamResponseBuilder`), Claude Agent Skill loading with hot-reload and YAML front-matter parsing (`ClaudeSkillLoader`), stateless journey step tracking from conversation history (`JourneyContextTracker`), and a standalone database utility for populating marketplace agent metadata (`MarketplaceInfoPopulator`). The module is graph-isolated (no declared fan-in/fan-out), but internally cross-references reveal that `stream_response_builder` composes `event_builder`, `journey_context_tracker`, and `metadata_builder`, while `event_builder` builds on `metadata_builder`, forming a small internal dependency chain around event and stream orchestration.

## `ai agent orchestration / workflow-to-agent assignment for an integration hub`

Modules participating in the 'ai agent orchestration / workflow-to-agent assignment for an integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching`

**Capabilities (1):**

- **agent_matching** — Provides agent-to-workflow-step matching capabilities, offering two complementary strategies: a two-stage `HybridAgentMatcher` that first uses an LLM to infer required skills per step then performs A2A capability matching against the agent registry, and a `SingleShotAgentMatcher` that sends the full agent catalogue and workflow to an LLM in one call for ranked recommendations. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) used to represent workflow steps with dependencies, ranked agent candidates, and final matching results with error handling.

## `ai agent orchestration and multi-tenant integration platform persistence layer`

Modules participating in the 'ai agent orchestration and multi-tenant integration platform persistence layer' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/repositories`

**Capabilities (1):**

- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence operations for agent registries, tenant configurations, and workflows. It offers repository implementations backed by PostgreSQL (via SQLAlchemy and a `tenantconfig` database adapter) with fallback support for mock JSON file storage, and defines the `WorkflowRepository` protocol as an abstraction for workflow persistence. The module centralizes CRUD logic and ORM-to-domain-model translation, isolating higher-level business logic from database concerns.

## `ai assistant tooling / mcp server for orchestrating multi-step 'journey' workflows (notes and todos management)`

Modules participating in the 'ai assistant tooling / mcp server for orchestrating multi-step 'journey' workflows (notes and todos management)' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-server`

**Capabilities (1):**

- **mcp-server** — Implements a standalone MCP (Model Context Protocol) server spike (HUB-002) that exposes a 'journey' lifecycle API — compiling multi-step journey definitions, executing them with progress tracking, and reporting run status. It packages a FastMCP-based server (`server.py`), Pydantic schemas for the journey/run/status contract (`schemas.py`), and a thread-safe in-memory session/run store (`session_manager.py`), along with Docker packaging (Dockerfile exposing port 8126) and Python dependency manifests. The module is isolated in the dependency graph, indicating it is a self-contained prototype not yet integrated with other modules in the repo.

## `ai integration hub observability and request validation — control team lifecycle event telemetry and api header hygiene`

Modules participating in the 'ai integration hub observability and request validation — control team lifecycle event telemetry and api header hygiene' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/utils`

**Capabilities (1):**

- **utils** — Provides shared utility functionality for the reinvention_ai_integration_hub package, including a comprehensive Control Team event emission system that publishes lifecycle events (stream, journey, step) to Kafka with proper context propagation (JWT tokens, trace IDs, session IDs), and HTTP header validation/sanitization helpers for FastAPI endpoints (trace IDs, transaction IDs, product callers). Also includes reference documentation (CT_Events_README.md) describing the Control Team event schemas.

## `ai workflow execution / mcp tool orchestration`

Modules participating in the 'ai workflow execution / mcp tool orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/executor`

**Capabilities (1):**

- **executor** — Provides tool-matching strategies that map workflow plan steps to appropriate MCP tools for execution. Exposes both a lightweight keyword/regex-based matcher tailored to market-research workflows and a dynamic LLM-driven matcher that semantically selects tools from a dynamically discovered catalog, with lexical fallback. The package uses lazy imports in its `__init__` to defer loading until the matchers are accessed. This module appears isolated in the current dependency graph (no recorded fan-in/fan-out), but internally it relies on `core.mcp_connector` for tool discovery and `models.chat_completion` for LLM-based matching.

## `ai workflow/journey execution orchestration (temporal-backed agent execution service)`

Modules participating in the 'ai workflow/journey execution orchestration (temporal-backed agent execution service)' domain.

**Modules in this context:**

- `src/execution_service/routers`

**Capabilities (1):**

- **routers** — This module defines the FastAPI HTTP layer for the Execution Service, exposing REST and Server-Sent Event (SSE) endpoints that orchestrate the full journey execution lifecycle. It aggregates routers for health checks, journey CRUD (`journeys.py`), planning phases (`planning.py`), workflow execution with streaming (`execute.py`, `stream.py`), step-level operations (`steps.py`), input/approval signaling (`input.py`), and workflow context retrieval (`context.py`). Routers delegate business logic to services like `JourneyStoreService`, the Temporal client, and executor utilities (normalizer, event formatter), while enforcing authentication via `auth` and request validation via `execution_service.utils.validation`.

## `ai/llm integration and model inference orchestration`

Modules participating in the 'ai/llm integration and model inference orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

**Capabilities (1):**

- **connectors** — This module provides connector implementations for interfacing with LiteLLM through two distinct integration methods: a proxy-based HTTP connector (`ProxyConnector`) that communicates with a LiteLLM Proxy Server for chat completions, streaming, model listing, and health checks; and an SDK-based connector (`SDKConnector`) that performs direct in-process model inference using the `litellm` library. It serves as an isolated abstraction layer offering interchangeable transport mechanisms for downstream LiteLLM service consumers.

## `ai/llm integration hub — a service aggregating chat, agent, model, and evaluation apis for an enterprise 'reinvention' platform`

Modules participating in the 'ai/llm integration hub — a service aggregating chat, agent, model, and evaluation apis for an enterprise 'reinvention' platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub`

**Capabilities (1):**

- **reinvention_ai_integration_hub** — Serves as the top-level package for the Reinvention AI Integration Hub, exposing a FastAPI application (`app.py`) that acts as the primary HTTP entry point. It wires together API routers (chat, evaluation, health, models, agents), manages application startup/shutdown lifecycle including database migrations via Alembic, configures CORS and static file serving, and installs custom exception handlers for uniform error reporting. The graph indicates this module is currently isolated (no tracked intra-project fan-in/fan-out), so it appears to be a standalone service boundary that integrates with sibling components (routers, services, execution service, tenant config) via runtime imports rather than tracked package dependencies.

## `ai/llm integration hub — http api layer for multi-tenant chat completion, agent registry, and model management`

Modules participating in the 'ai/llm integration hub — http api layer for multi-tenant chat completion, agent registry, and model management' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP routing layer for the Reinvention AI Integration Hub, exposing endpoints for chat completions (with streaming, semantic caching, and journey reconnection), agent registry CRUD and status management, evaluation result retrieval, tenant-scoped model listing (with LiteLLM proxy fallback), and service health/metadata checks. Each router delegates business logic to the corresponding service or repository layer while enforcing tenant-based authentication.

## `ai/llm model integration and inference orchestration`

Modules participating in the 'ai/llm model integration and inference orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/client`

**Capabilities (1):**

- **client** — Provides the top-level client abstraction for the LiteLLM service, exposing a unified interface (`LiteLLMClient`) that routes model inference requests — including completion, streaming, model listing, and health checks — to either an SDK-based or Proxy-based connector implementation selected via `ConnectorType`. The module acts as the facade over the underlying connector layer for LiteLLM interactions.

## `ai/llm prompt engineering for an agent integration platform`

Modules participating in the 'ai/llm prompt engineering for an agent integration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/prompts`

**Capabilities (1):**

- **prompts** — This module centralizes prompt templates and prompt-generation logic for various AI-driven capabilities in the reinvention AI integration hub, including agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. It acts as a namespace-organized collection of prompt definitions, though most submodules are currently placeholders. The module is isolated in the dependency graph with no external fan-in or fan-out, suggesting it is a self-contained resource layer intended to be consumed by future components.

## `api testing / secrets management for a marketplace platform`

Modules participating in the 'api testing / secrets management for a marketplace platform' domain.

**Modules in this context:**

- `bruno-collection/Marketplace API`

**Capabilities (1):**

- **Marketplace API** — Provides a Postman collection artifact for testing and documenting the Marketplace API, specifically containing a GraphQL query (`fetchSecretDetails`) that retrieves secret details from AWS Secrets Manager via the Model Context Protocol (MCP). This module is isolated within the codebase and serves as a standalone API testing/documentation resource rather than executable application code.

## `api testing / workflow automation and agent orchestration (journey builder)`

Modules participating in the 'api testing / workflow automation and agent orchestration (journey builder)' domain.

**Modules in this context:**

- `bruno-collection/jounery builder service`

**Capabilities (1):**

- **jounery builder service** — Provides a Bruno API test collection for the Journey Builder service, defining HTTP request specifications covering agent lifecycle management (register standard/marketplace agents, get, list, update status, delete), model listing, health checks, chat completions (both streaming and non-streaming), and workflow execution streaming. This is a declarative test/documentation artifact for exercising the Journey Builder REST API; it is isolated in the module graph and has no code-level collaborators.

## `application configuration management for a connector/integration hub`

Modules participating in the 'application configuration management for a connector/integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/config`

**Capabilities (1):**

- **config** — Provides centralized configuration management for the HUB-006 spike, loading and parsing JSON configuration files that define connectors, authentication strategies, filtering rules, and rate limits. The package exposes `config_manager` via its `__init__.py`, acting as a self-contained (isolated in the module graph) configuration layer intended to be consumed by other components of the spike.

## `authorization / policy enforcement (dev configuration)`

Modules participating in the 'authorization / policy enforcement (dev configuration)' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs/opa`

**Capabilities (1):**

- **opa** — Provides an Open Policy Agent (OPA) Rego policy configuration for the SHARED-002 spike, defining a permissive `allow` rule that grants all authorization requests. Intended as a development-time stub for local environments where fine-grained authorization is not yet enforced. This module is isolated with no fan-in or fan-out dependencies within the codebase, and is consumed externally by an OPA runtime rather than imported by other code modules.

## `automated testing / qa for an ai integration and agent orchestration platform (chat completions, agent registry, workflow matching, itsm/servicenow integrations)`

Modules participating in the 'automated testing / qa for an ai integration and agent orchestration platform (chat completions, agent registry, workflow matching, itsm/servicenow integrations)' domain.

**Modules in this context:**

- `tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the Reinvention AI Integration Hub, covering unit and integration tests across chat completions (streaming, non-streaming, cache behavior, Bedrock models), routing and intent classification, agent registry and workflow matching, ServiceNow client integration, ITSM agent responses, manifest transformation, execution marketplace authentication, caller token storage, Redis cache keying, control team event emission, and the core IntegrationEngine. Also hosts a standalone FastAPI `agent_registry_app` used for interactive/manual testing of the agent registry service, plus a launcher script `start_agent_registry_server.py`. Consumed by spike branches (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/SHARED-001`) that reuse these fixtures and test utilities.

## `backend application configuration / infrastructure for an mcp + kafka integration hub`

Modules participating in the 'backend application configuration / infrastructure for an mcp + kafka integration hub' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/core`

**Capabilities (1):**

- **Provides centralized application configuration for the HUB-001 backend spike** — Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class that loads runtime parameters (MCP server URLs, Kafka integration settings) from environment variables with defaults, serving as the single source of truth for configuration across the app. Currently isolated with no intra-project consumers in the dependency graph.

## `backend application package (hub-001 spike)`

Modules participating in the 'backend application package (hub-001 spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app`

**Capabilities (1):**

- **app** — Marks the `app` directory as a Python package for the HUB-001 spike backend, enabling imports from `app.*` submodules. Currently an empty package initializer with no exported symbols; per the dependency graph it is isolated with no fan-in or fan-out at this level.

## `compliance and audit logging`

Modules participating in the 'compliance and audit logging' domain.

**Modules in this context:**

- `spikes/HUB-006/audit`

**Capabilities (1):**

- **audit** — Provides centralized audit logging capability for the HUB-006 spike, capturing compliance events at system boundaries and supporting compliance reporting and audit trail export for regulatory verification. This module is currently isolated with no inter-module dependencies, functioning as a self-contained audit service package.

## `connector governance / api gateway for policy-enforced external integrations`

Modules participating in the 'connector governance / api gateway for policy-enforced external integrations' domain.

**Modules in this context:**

- `spikes/HUB-006/gateway`

**Capabilities (1):**

- **gateway** — Provides a governance layer between the hub and external connectors, enforcing security policies (via OPA), managing token exchange through an auth shim, and maintaining an audit trail for all connector invocations. This module is currently isolated (no graph-tracked internal callers or dependencies), suggesting it is a self-contained spike prototype exposing `ConnectorGateway` as its primary entry point.

## `control tower event streaming / kafka-based manifest event consumption`

Modules participating in the 'control tower event streaming / kafka-based manifest event consumption' domain.

**Modules in this context:**

- `spikes/HUB-004/consumer`

**Capabilities (1):**

- **consumer** — Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module appears isolated in the dependency graph (no fan-in or fan-out to other project modules), suggesting it's a standalone spike/prototype under HUB-004.

## `data processing journey/pipeline orchestration (spike test fixtures)`

Modules participating in the 'data processing journey/pipeline orchestration (spike test fixtures)' domain.

**Modules in this context:**

- `spikes/HUB-002/inputs`

**Capabilities (1):**

- **inputs** — Provides static JSON fixture inputs for the HUB-002 spike, supplying example journey configurations used to exercise a journey execution/processing system. Contains one happy-path journey (`example_journey_correct.json`) with a five-step pipeline (initialize, load, transform, validate, save) and one failure-scenario journey (`example_journey_with_error.json`) designed to trigger and validate error-handling behavior. This module is isolated in the dependency graph and functions purely as test/example data.

## `database migration / deployment tooling`

Modules participating in the 'database migration / deployment tooling' domain.

**Modules in this context:**

- `scripts`

**Capabilities (1):**

- **scripts** — Provides operational scripts for the project; currently contains a standalone CLI utility (`check_migration_state.py`) that connects to the database and compares the applied Alembic revision against the expected head revision, exiting with an error if the schema is out of date. The module is isolated in the dependency graph, meaning it is not imported by other application code and is intended to be executed directly (e.g., in CI or deployment health checks).

## `database migration / seed data for multi-tenant ai agent platform (devops environment)`

Modules participating in the 'database migration / seed data for multi-tenant ai agent platform (devops environment)' domain.

**Modules in this context:**

- `migrations/seed_data/devops11`

**Capabilities (1):**

- **devops11** — Provides JSON seed data files for initializing the devops11 environment database, including agent configurations (capabilities, skills, runtime settings, protocols) and tenant configurations (LiteLLM proxy settings, MCP server integration, model permissions, agentic mode settings). This module is isolated with no code dependencies and serves purely as static bootstrap data consumed by migration scripts.

## `database provisioning / infrastructure setup for a multi-tenant integration hub with an agent registry`

Modules participating in the 'database provisioning / infrastructure setup for a multi-tenant integration hub with an agent registry' domain.

**Modules in this context:**

- `db_configration`

**Capabilities (1):**

- **db_configration** — Provides database provisioning and schema definition for the Integration Hub's PostgreSQL backend. Defines the SQL schema (`ih_tenant_configs` for tenant configurations and `agent_registry` for agent metadata/capabilities) and supplies a setup script that loads environment variables, verifies dependencies, tests the connection, creates the database if absent, applies the schema, and seeds sample data from JSON files. This module is isolated in the dependency graph — it operates as a standalone bootstrap/DevOps utility rather than being imported by runtime code.

## `database schema and seed-data migrations for a multi-tenant integration hub / agent registry platform`

Modules participating in the 'database schema and seed-data migrations for a multi-tenant integration hub / agent registry platform' domain.

**Modules in this context:**

- `migrations/versions`

**Capabilities (1):**

- **versions** — Contains the ordered set of Alembic migration revisions for the Integration Hub database. The baseline migration (`0001_baseline_schema`) creates the core `ih_tenant_configs` and `agent_registry` tables, followed by `0002_seed_baseline_data` which loads tenant and agent seed data from environment-specific JSON files with environment-variable substitution. Subsequent revisions apply incremental, targeted updates: refreshing Redis URLs, tuning semantic cache parameters (distance thresholds, top_k, timeouts), switching semantic rerank/embedding models, and revising input/output schemas plus enablement flags for specific agents (codebuilder-009, deployer-010, reverse engineering). Each revision implements bidirectional `upgrade`/`downgrade` handlers. This module is isolated in the dependency graph — it is executed by the Alembic CLI/runtime rather than imported by application code.

## `database schema migration / devops tooling`

Modules participating in the 'database schema migration / devops tooling' domain.

**Modules in this context:**

- `migrations`

**Capabilities (1):**

- **Provides the Alembic database migration infrastructure for the project** — Provides the Alembic database migration infrastructure for the project. Contains the environment configuration (`env.py`) that bootstraps Alembic in offline and online modes using the project's SQLAlchemy metadata and `.env`-driven database URL, a Mako template (`script.py.mako`) used to scaffold new revision files, and developer documentation covering migration workflows, seed data updates, and command usage. This is an isolated tooling module — it is executed by the Alembic CLI rather than imported by application code.

## `database seed/fixture data for a multi-tenant ai agent orchestration platform (demo02 environment)`

Modules participating in the 'database seed/fixture data for a multi-tenant ai agent orchestration platform (demo02 environment)' domain.

**Modules in this context:**

- `migrations/seed_data/demo02`

**Capabilities (1):**

- **demo02** — Contains static JSON seed data for the demo02 environment, providing initial database fixtures for agent registrations (`agents.json`) and tenant configurations (`tenant_configs.json`). The agent seeds define multiple agents such as Polymorphic Agent and Blueprint Architect with their capabilities, skills, and runtime settings, while tenant configs seed LiteLLM proxy settings, LLM cache, MCP server integration, fallback/secondary agent behavior, tool approval rules, and allowed models. This module is isolated with no code-level dependencies and is consumed externally by migration or bootstrap scripts that load these fixtures into the database.

## `demo tenant seeding / initial configuration for a multi-tenant agentic ai platform`

Modules participating in the 'demo tenant seeding / initial configuration for a multi-tenant agentic ai platform' domain.

**Modules in this context:**

- `migrations/seed_data/demo01`

**Capabilities (1):**

- **demo01** — Provides static JSON seed data for the demo01 environment, defining initial agent definitions (`orchestrator-001` polymorphic-agent and `architect-002` blueprint-architect) and tenant-level configuration including LiteLLM proxy settings, LLM cache, MCP server URLs, fallback/secondary agent behavior, agentic mode limits, and allowed AI models. This module is isolated in the dependency graph and is intended to be loaded by migration/seeding tooling to bootstrap a demo tenant.

## `developer tooling / ai assistant configuration`

Modules participating in the 'developer tooling / ai assistant configuration' domain.

**Modules in this context:**

- `.github/instructions`

**Capabilities (1):**

- **instructions** — Holds GitHub Copilot instruction files that configure AI coding assistant behavior for the repository, specifically prohibiting automatic creation of documentation or .md files about implementation changes and mandating clarification requests when requirements are ambiguous.

## `developer tooling / local environment bootstrap`

Modules participating in the 'developer tooling / local environment bootstrap' domain.

**Modules in this context:**

- `spikes/SHARED-002/scripts`

**Capabilities (1):**

- **scripts** — Provides cross-platform convenience scripts (PowerShell for Windows and Bash for Unix-like systems) to bootstrap the SHARED-002 spike's local development stack via `docker compose`, handling directory navigation to the project root and emitting user-facing status messages. The module is isolated with no code-level dependencies on other modules in the graph.

## `developer tooling / local infrastructure orchestration`

Modules participating in the 'developer tooling / local infrastructure orchestration' domain.

**Modules in this context:**

- `spikes/SHARED-002`

**Capabilities (1):**

- **SHARED-002** — Contains the SHARED-002 spike that prototypes a local development environment setup using Docker Compose. It provisions a multi-service infrastructure stack (Hub, Memory, PostgreSQL, Redis, Kafka, Temporal + Temporal UI, Qdrant vector store, OPA, and Keycloak) intended to support end-to-end local development and testing of the broader application. This module is isolated with no in-repo dependencies and serves as reference/spike documentation and configuration rather than importable code.

## `development environment seeding for a multi-tenant ai agent platform`

Modules participating in the 'development environment seeding for a multi-tenant ai agent platform' domain.

**Modules in this context:**

- `migrations/seed_data/dev01`

**Capabilities (1):**

- **dev01** — Provides JSON seed data for initializing the dev01 environment database, containing predefined agent configurations (e.g., Polymorphic Agent, Blueprint Architect) with their skills, protocols, and runtime settings, as well as tenant configuration records including LiteLLM proxy setup, LLM cache config, MCP server URLs, agentic mode settings, and model permissions. This module is isolated with no code dependencies and serves as static fixture data consumed by migration or bootstrap tooling.

## `devops / ci-cd automation for integration hub`

Modules participating in the 'devops / ci-cd automation for integration hub' domain.

**Modules in this context:**

- `.github/workflows`

**Capabilities (1):**

- **Defines the GitHub Actions CI/CD pipeline for the Integration Hub project** — Defines the GitHub Actions CI/CD pipeline for the Integration Hub project. This workflow builds a Docker image, publishes it to AWS ECR, and deploys the application to an AWS EKS Kubernetes cluster by delegating to a shared reusable workflow (`py-k8s-build-deploy.yml`) hosted in the `Accenture-NEU/312826_ci-cd` repository. The module is isolated within this codebase (no internal fan-in/fan-out) and serves purely as external build/deploy automation configuration.

## `durable workflow orchestration for agent-based journey/plan execution with human-in-the-loop controls`

Modules participating in the 'durable workflow orchestration for agent-based journey/plan execution with human-in-the-loop controls' domain.

**Modules in this context:**

- `src/execution_service/executor/temporal`

**Capabilities (1):**

- **temporal** — Implements the Temporal-backed execution backend for the execution service, providing durable orchestration of journey plans and planning sessions across containers. The module defines two core Temporal workflows (`JourneyExecutionWorkflow` for step execution and `PlanningWorkflow` for plan lifecycle), supporting activities (`resolve_and_execute_step`), and handlers for human-in-the-loop approvals (`HITLHandler`), tool/step execution with concurrency and retries (`ToolExecutionHandler`), and DAG dependency resolution (`dag_utils`). It exposes a domain-specific `ExecutorTemporalClient` for starting workflows and sending signals/queries, a `TemporalExecutionStreamHelper` that bridges workflow events to SSE streams, and an `EmbeddedTemporalWorker` that runs per-tenant task queues in-process. Error classification (`errors.py`) determines retryability of step failures. Package-level lazy loading via `__init__.py` avoids importing Temporal SDK during worker validation.

## `enterprise ai assistant configuration for integration hub / journey builder — covering itsm incident resolution, enterprise transformation journey planning, and knowledge-base q&a`

Modules participating in the 'enterprise ai assistant configuration for integration hub / journey builder — covering itsm incident resolution, enterprise transformation journey planning, and knowledge-base q&a' domain.

**Modules in this context:**

- `skills`

**Capabilities (1):**

- **skills** — This module is a collection of Markdown-based prompt/configuration documents that define the system prompts, operational rules, output schemas, and behavioral guidelines for various AI Assistant personas within an enterprise Integration Hub / Journey Builder platform. It covers multiple assistant modes — an Ask Mode knowledge assistant, an ITSM Engineering assistant for ServiceNow incident resolution, several Journey Builder variants (deterministic, non-deterministic, UMP) for enterprise transformation planning, and a planning orchestrator SSE event protocol spec. The module is isolated (no code dependencies in the graph); it functions as declarative specification content consumed at runtime by assistant/agent infrastructure to shape LLM behavior, tool invocation, phase/step planning, and EXECUTION_PAYLOAD formatting.

## `enterprise ai integration platform — tenant-aware chat completion, agent registry/a2a interoperability, and workflow planning`

Modules participating in the 'enterprise ai integration platform — tenant-aware chat completion, agent registry/a2a interoperability, and workflow planning' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/models`

**Capabilities (1):**

- **models** — Defines the canonical Pydantic data models and enums for the Reinvention AI Integration Hub, covering tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with A2A Protocol Agent Cards, agent-to-agent messaging and task lifecycle, context builder retrieval configuration across journey phases, evaluation results (faithfulness/accuracy), workflow planning (plans, phases, steps, validation), and workflow execution requests. Serves as the shared schema layer exposing validated request/response types and domain entities for use across the hub.

## `enterprise integration / secure connector hub (salesforce, servicenow, zendesk) with threat and pii policy enforcement`

Modules participating in the 'enterprise integration / secure connector hub (salesforce, servicenow, zendesk) with threat and pii policy enforcement' domain.

**Modules in this context:**

- `spikes/HUB-006`

**Capabilities (1):**

- **HUB-006** — This module (spike HUB-006) is an experimental Integration Hub prototype that provides containerized infrastructure and a test harness for validating multiple external connector integrations (Salesforce, ServiceNow, Zendesk). It packages the application via `Dockerfile` and `docker-compose.yml` (defining `integration-hub` and `integration-hub-test` services), documents the request-flow architecture (threat validation, PII filtering, policy evaluation) via `sequencediagram.md` and `shim.drawio`, and orchestrates connector test execution through `run_tests.py`, which composes suites from the `tests` module and exports audit events to JSON.

## `enterprise integration security / saas connector authentication and governance`

Modules participating in the 'enterprise integration security / saas connector authentication and governance' domain.

**Modules in this context:**

- `spikes/HUB-006/tests`

**Capabilities (1):**

- **tests** — Provides the integration and unit test suite for the HUB-006 security spike, exercising the end-to-end flow across the hub, gateway, audit, policy, vault, and shim components. Covers token exchange, policy enforcement, response/PII filtering, audit trail emission, and data residency, plus connector-specific validation for Salesforce (OAuth Password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer), and threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection) in the auth shim. The module is isolated in the dependency graph (no fan-in/fan-out to other tracked modules) and functions as the verification harness for the spike.

## `enterprise saas integration / crm / itsm / customer support connectors (poc for a data hub or pii-aware integration platform)`

Modules participating in the 'enterprise saas integration / crm / itsm / customer support connectors (poc for a data hub or pii-aware integration platform)' domain.

**Modules in this context:**

- `spikes/HUB-006/connectors`

**Capabilities (1):**

- **connectors** — Provides mock service connectors for external SaaS/enterprise systems (Salesforce CRM, ServiceNow ITSM, and Zendesk support) used in the HUB-006 spike/POC. Each connector simulates its respective API operations (queries, record retrieval, creation, updates) with sample data containing PII, and integrates token/JWT-based authentication and audit event emission. The package `__init__` aggregates the three connector classes into a unified import surface. The module is currently isolated in the dependency graph, with no other tracked modules importing from or being imported by it.

## `event publishing / messaging infrastructure testing`

Modules participating in the 'event publishing / messaging infrastructure testing' domain.

**Modules in this context:**

- `event-library/tests`

**Capabilities (1):**

- **tests** — Provides the unit test suite for the `event-library` package, validating event publishing behavior via `send_event`, including JWT-based context enrichment, required-field validation, OpenTelemetry trace propagation, and outbound header construction. This module is isolated in the dependency graph (no fan-in/fan-out) as it is a test-only consumer of `event_library`.

## `event streaming / kafka infrastructure provisioning for the skyhigh manifest events pipeline`

Modules participating in the 'event streaming / kafka infrastructure provisioning for the skyhigh manifest events pipeline' domain.

**Modules in this context:**

- `spikes/HUB-004/scripts`

**Capabilities (1):**

- **scripts** — Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure, handling one-time setup tasks: creating the `skyhigh.manifest.events.v1` Kafka topic (with 3 partitions, supporting both Dockerized and local Kafka via `kafka-topics.sh`/`kafka-topics`) and registering the corresponding Avro schema (`manifest_event.avsc`) under subject `skyhigh.manifest.events.v1-value` with the Confluent Schema Registry over HTTP. This module is isolated with no code-level collaborators; it is intended to be invoked manually or by deployment tooling to prepare the messaging substrate before producers/consumers run.

## `event streaming / message publishing infrastructure for a manifest event pipeline (spike prototype)`

Modules participating in the 'event streaming / message publishing infrastructure for a manifest event pipeline (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-004/producer`

**Capabilities (1):**

- **producer** — Provides a Kafka producer component (for the HUB-004 spike) that serializes manifest journey/step events using Avro schemas from a schema registry and publishes them to a Kafka topic. Handles schema loading, event normalization, partition key derivation, and delivery confirmation. The module is isolated in the current dependency graph (no other tracked modules import from or depend on it), suggesting it is a standalone spike-level prototype.

## `event-driven messaging / kafka event publishing infrastructure`

Modules participating in the 'event-driven messaging / kafka event publishing infrastructure' domain.

**Modules in this context:**

- `event-library/src/event_library`

**Capabilities (1):**

- **event_library** — This module provides a self-contained Kafka event publishing library that emits structured, CloudEvents-compatible events enriched with JWT claim context and OpenTelemetry trace propagation. It exposes a top-level `send_event` facade that composes `KafkaEventService` (event enrichment and formatting) over `KafkaPublishService` (Kafka producer management, topic resolution, and header encoding), with configuration driven by pydantic `Settings` for bootstrap servers and topic prefix. The module is currently isolated in the dependency graph, indicating it is intended to be consumed as a standalone library by external services rather than by other in-repo modules.

## `event-driven messaging / kafka integration for the reinvention ai platform`

Modules participating in the 'event-driven messaging / kafka integration for the reinvention ai platform' domain.

**Modules in this context:**

- `event-library`

**Capabilities (1):**

- **event-library** — Packages and documents the `reinvention-ai-kafka` library, a reusable Kafka producer used by Reinvention AI modules to publish events to Kafka topics. This directory contains only packaging metadata (`pyproject.toml` using the hatchling build backend) and a `README.md` describing installation and usage; it is currently isolated in the dependency graph, meaning no other analyzed modules import from or feed into it here.

## `event-driven messaging / manifest tracking (kafka integration spike)`

Modules participating in the 'event-driven messaging / manifest tracking (kafka integration spike)' domain.

**Modules in this context:**

- `spikes/HUB-004/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-004 Kafka messaging spike, validating end-to-end production and consumption of manifest journey and step events through Kafka. Tests verify correlation ID propagation, payload field correctness, and latency thresholds against the local Kafka producer/consumer components and configuration. This module is isolated in the dependency graph and serves as a standalone test suite for the spike.

## `event-driven messaging infrastructure / manifest lifecycle event streaming`

Modules participating in the 'event-driven messaging infrastructure / manifest lifecycle event streaming' domain.

**Modules in this context:**

- `spikes/HUB-004`

**Capabilities (1):**

- **HUB-004** — Isolated spike (HUB-004) prototyping Kafka Event Backbone Integration for event-driven communication between microservices. Contains a local Kafka development stack (Zookeeper, broker, Schema Registry, Kafka UI) via Docker Compose, centralized Kafka configuration, topic design documentation for manifest journey/step events with partitioning by manifest ID, and Python dependencies for Kafka/Avro clients. Not imported by other modules — serves as an exploratory reference implementation.

## `http request validation and observability/tracing support within an execution service`

Modules participating in the 'http request validation and observability/tracing support within an execution service' domain.

**Modules in this context:**

- `src/execution_service/utils`

**Capabilities (1):**

- **utils** — Provides shared utility functions for the execution_service, currently focused on validating optional HTTP tracing headers (trace_id, transaction_id, product_caller) via UUID and alphanumeric pattern checks. Exposes a FastAPI dependency (`validated_optional_headers`) that request handlers can use to inject validated header values. The module is currently isolated with no intra-project fan-in or fan-out per the dependency graph.

## `identity and access management (keycloak-based authentication/authorization for an ai integration hub)`

Modules participating in the 'identity and access management (keycloak-based authentication/authorization for an ai integration hub)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/auth`

**Capabilities (1):**

- **auth** — Provides authentication and authorization primitives for the reinvention_ai_integration_hub system, integrating with Keycloak for identity management. Handles JWT Bearer token validation via JWKS signature verification, OAuth 2.0 token exchange (RFC 8693), role-based access control, and permission decision checks. Exposes a FastAPI dependency (`get_token_claims`) that extracts verified claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for tracing/auditing. This module appears isolated in the dependency graph but is intended as a reusable auth layer for API route handlers.

## `infrastructure / deployment configuration for temporal workflow orchestration`

Modules participating in the 'infrastructure / deployment configuration for temporal workflow orchestration' domain.

**Modules in this context:**

- `spikes/HUB-001/helm`

**Capabilities (1):**

- **helm** — Provides Helm chart configuration values for deploying the Temporal workflow engine as part of the HUB-001 spike, wiring together Cassandra persistence, the Temporal UI, and multi-tenant namespace setup. This is an isolated deployment/infrastructure module with no code-level fan-in or fan-out inside the repo.

## `infrastructure / kubernetes deployment configuration for an integration-hub api service`

Modules participating in the 'infrastructure / kubernetes deployment configuration for an integration-hub api service' domain.

**Modules in this context:**

- `k8s`

**Capabilities (1):**

- **k8s** — Provides the Kubernetes deployment manifests for the integration-hub application, packaging all cluster resources (Namespace, Deployment, Service, Ingress, ConfigMap, Secret, ServiceAccount) via a Kustomize overlay. It defines runtime configuration (Python app settings, Keycloak, Temporal, LiteLLM, database credentials), 4-replica rolling-update deployment topology, in-cluster service exposure on port 8000 with Prometheus scrape annotations, and external NGINX ingress routing with rate limiting. This module is an isolated infrastructure module with no code-level fan-in/fan-out; it is consumed by cluster tooling (kubectl/kustomize) rather than by other source modules.

## `journey execution / mcp tooling spike (hub-002)`

Modules participating in the 'journey execution / mcp tooling spike (hub-002)' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-client`

**Capabilities (1):**

- **mcp-client** — Provides a standalone command-line MCP (Model Context Protocol) client for the HUB-002 spike that loads journey definitions from JSON manifests, compiles them via MCP server tools, and executes them while streaming real-time progress back to the user. Packaged as a Dockerized Python 3.12 application built around `canvas.py`, it operates in isolation (no intra-repo dependencies) and communicates externally with an MCP server through `FastMCPClient`.

## `journey execution orchestration / durable workflow state management`

Modules participating in the 'journey execution orchestration / durable workflow state management' domain.

**Modules in this context:**

- `src/execution_service/core`

**Capabilities (1):**

- **core** — Provides the core Temporal orchestration layer for the execution service, exposing a durable `JourneyStoreWorkflow` that acts as the centralized state store for a journey's full lifecycle (planning, approval, execution, step results), a client facade (`ExecutionServiceTemporalClient`) for managing and signaling journey/execution workflows, and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers for journey-store and tenant-specific execution task queues. The package uses lazy `__getattr__` imports to keep the workflow sandbox environment minimal and deterministic. The module is marked isolated in the graph, but internally it composes Temporal services and the execution_service.executor subsystem (normalizer, workflow, caller_token_store).

## `journey manifest compilation/validation testing (workflow or process orchestration dsl)`

Modules participating in the 'journey manifest compilation/validation testing (workflow or process orchestration dsl)' domain.

**Modules in this context:**

- `spikes/HUB-003/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the HUB-003 spike's journey manifest compiler and validator. Contains positive tests that compile and validate all example manifests, negative tests that assert proper error handling for malformed manifests (duplicate IDs, invalid references, missing fields, bad loop iterations, invalid entry steps), and a CLI utility script for ad-hoc manifest validation/compilation with JSON output. The module is isolated in the dependency graph, exercising the `compiler.validator` and `compiler.compiler` components directly.

## `journey manifest schema validation and compilation (spike/prototype)`

Modules participating in the 'journey manifest schema validation and compilation (spike/prototype)' domain.

**Modules in this context:**

- `spikes/HUB-003`

**Capabilities (1):**

- **HUB-003** — Contains the HUB-003 spike, a proof-of-concept validating the Journey Manifest Schema and a minimal compiler. It defines Python dependencies (`jsonschema`, `pydantic`) and provides a `run_tests.py` entry point that orchestrates validation, compilation, and negative-case test suites from the `tests` module, reporting overall spike results.

## `journey orchestration / workflow execution api (spike prototype)`

Modules participating in the 'journey orchestration / workflow execution api (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-002/rest-api`

**Capabilities (1):**

- **rest-api** — Standalone spike implementing a FastAPI-based REST API for journey compilation, execution, and status monitoring. Exposes endpoints backed by `schemas` and `session_manager` (imported locally within the spike) to compile journeys, kick off asynchronous background executions, poll run status, and report service health. This is an isolated exploratory prototype (no fan-in or fan-out in the module graph), positioned as a REST-based alternative to an MCP server approach for the HUB-002 spike.

## `journey/request orchestration hub in a microservice architecture`

Modules participating in the 'journey/request orchestration hub in a microservice architecture' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/hub`

**Capabilities (1):**

- **hub** — Provides a containerized FastAPI-based `hub` service that exposes an HTTP endpoint for receiving journey requests and forwards them to a downstream memory service for storage. The module packages both the application code (`main.py`) and its runtime environment (`Dockerfile`) serving via uvicorn on port 8080. Per the graph block, this module is isolated with no in-repo fan-in or fan-out, so its collaborators are external services (the memory service) reached over HTTP rather than other modules in this codebase.

## `llm gateway testing / observability artifacts for the litellm service integration`

Modules participating in the 'llm gateway testing / observability artifacts for the litellm service integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/output`

**Capabilities (1):**

- **Stores JSON test output artifacts generated by the litellm_service test suite** — Stores JSON test output artifacts generated by the litellm_service test suite. These files capture historical test run results including SDK-vs-proxy performance comparisons, multi-model summarization metrics, tenant access restriction validations, and rate limiting/throttling test outcomes for models like bedrock-claude-3-haiku and groq-llama-3.1-8b. This module is isolated with no code dependencies — it serves purely as a persisted results directory consumed by humans or offline analysis rather than by other modules.

## `llm proxy / ai model gateway infrastructure`

Modules participating in the 'llm proxy / ai model gateway infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service`

**Capabilities (1):**

- **litellm_service** — Deploys and configures a self-contained LiteLLM proxy service that provides a unified interface to multiple LLM providers. This module bundles Docker Compose orchestration (PostgreSQL database, LiteLLM proxy server, and a config-sync sidecar), a Python `Config` class for exposing SDK/Proxy connector settings from environment variables, and a `sync_mcp_servers_to_db` script that reconciles MCP (Model Context Protocol) server definitions from `config.yaml` into the LiteLLM database. It also includes a healthcheck script and a shell entrypoint that waits for the proxy to be ready before running the sync. The graph indicates this module is currently isolated (no in-repo importers or dependencies), operating as a standalone deployable service.

## `llm proxy/gateway infrastructure for ai integration`

Modules participating in the 'llm proxy/gateway infrastructure for ai integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/server`

**Capabilities (1):**

- **server** — Bootstraps and runs a standalone LiteLLM proxy server that fronts multiple LLM providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Replicate, Perplexity, Together AI). The module bundles a `config.yaml` describing available models and their credentials/endpoints, plus a `start_server.py` script that installs dependencies, loads environment variables from `.env`, and launches the proxy with CLI arguments. It is isolated in the dependency graph and functions as an operational entry point rather than an imported library.

## `llm service integration testing and validation (performance, multi-tenancy, throttling, summarization)`

Modules participating in the 'llm service integration testing and validation (performance, multi-tenancy, throttling, summarization)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test`

**Capabilities (1):**

- **test** — Provides a suite of standalone test scripts and utility classes for validating the LiteLLM service integration, covering SDK-vs-proxy performance comparison, multi-model routing through the proxy, transcript summarization workflows, tenant-based model access restrictions, and rate-limiting/throttling behavior. Each script exercises the `client.client` LiteLLM client using configuration from the `config` module, collects execution metrics (timing, token usage, error rates), and persists results to JSON for analysis.

## `mcp (model context protocol) journey orchestration — testing/validation for a spike comparing mcp vs rest protocols`

Modules participating in the 'mcp (model context protocol) journey orchestration — testing/validation for a spike comparing mcp vs rest protocols' domain.

**Modules in this context:**

- `spikes/HUB-002/tests`

**Capabilities (1):**

- **tests** — Integration and performance test suite for the HUB-002 spike's FastMCP journey server. Exercises the full journey workflow (compile → run → status), session management (multiple runs, persistence, concurrency, isolation), server connectivity, error handling, and benchmarks MCP protocol latency against an equivalent REST API. This module is isolated in the dependency graph — it stands alone as a test/validation harness for the spike, not consumed by other modules.

## `model context protocol (mcp) server proof-of-concept / developer infrastructure spike`

Modules participating in the 'model context protocol (mcp) server proof-of-concept / developer infrastructure spike' domain.

**Modules in this context:**

- `spikes/HUB-002`

**Capabilities (1):**

- **HUB-002** — Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server. Provides Docker-based orchestration configuration (`docker-compose.yml`, `.dockerignore`) to run an MCP server alongside an MCP client with defined networking, volumes, and health checks, plus a `README.md` documenting validation, setup, API reference, and deployment for the POC. This module is isolated in the dependency graph (no fan-in or fan-out), consistent with its role as a standalone exploratory spike.

## `multi-region data residency and compliance (tenant data locality)`

Modules participating in the 'multi-region data residency and compliance (tenant data locality)' domain.

**Modules in this context:**

- `spikes/SHARED-001`

**Capabilities (1):**

- **SHARED-001** — Top-level scaffolding for the SHARED-001 spike exploring multi-region data residency patterns, providing configuration loading via environment variables (`config.py`), dependency declarations (`requirements.txt`), and a test orchestrator (`run_all_tests.py`) that composes and executes region routing, data residency, global metadata, and end-to-end suites from the `tests` module, producing summary reports with timing and acceptance-criteria validation.

## `multi-region data residency and tenant routing (compliance/data sovereignty)`

Modules participating in the 'multi-region data residency and tenant routing (compliance/data sovereignty)' domain.

**Modules in this context:**

- `spikes/SHARED-001/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the SHARED-001 spike, validating multi-region data residency architecture. Covers region routing by tenant, region-based access enforcement and cross-region blocking, global metadata lookups (tenant configs, region assignments, existence checks), and full end-to-end integration flows spanning routing, enforcement, metadata, and region factories. This module is an isolated test package with no fan-in/fan-out in the module graph.

## `multi-region tenant data isolation and access control (data residency / saas multi-tenancy)`

Modules participating in the 'multi-region tenant data isolation and access control (data residency / saas multi-tenancy)' domain.

**Modules in this context:**

- `spikes/SHARED-001/api`

**Capabilities (1):**

- **api** — Provides the HTTP API surface for the SHARED-001 spike, exposing a FastAPI application (`app`) with endpoints to fetch tenant data, metadata, list tenants per region, and validate cross-region access controls. It composes the regional routing (`router.region_router`), regional store factory (`regions.region_factory`), access enforcement (`enforcement.region_enforcement`), and global metadata lookups (`metadata.global_metadata`) into a cohesive multi-region tenant data service, drawing runtime settings from the `config` module.

## `multi-region tenant data storage / data residency`

Modules participating in the 'multi-region tenant data storage / data residency' domain.

**Modules in this context:**

- `spikes/SHARED-001/regions`

**Capabilities (1):**

- **regions** — Provides mock region-specific data stores for multi-region tenant data management, with per-region implementations for EU, US, and Asia Pacific, plus a factory function to select the correct store by region identifier. This is an isolated module (no fan-in/fan-out in the graph), likely serving as a self-contained spike/prototype for exploring region-based data partitioning.

## `multi-tenant agent execution / configuration management`

Modules participating in the 'multi-tenant agent execution / configuration management' domain.

**Modules in this context:**

- `src/execution_service/repositories`

**Capabilities (1):**

- **repositories** — Provides the data-access (repository) layer for the execution service, encapsulating persistence logic for agent registry entries and tenant configurations. It abstracts database interactions behind repository classes, supporting both mock (local JSON) and production (PostgreSQL/AWS RDS) modes for CRUD operations, and shields upper layers from direct DB coupling.

## `multi-tenant ai agent platform seed data / environment provisioning`

Modules participating in the 'multi-tenant ai agent platform seed data / environment provisioning' domain.

**Modules in this context:**

- `migrations/seed_data/uat01`

**Capabilities (1):**

- **uat01** — Provides static JSON seed data for bootstrapping the `uat01` (user acceptance testing) environment. Contains initial agent registrations (e.g. Polymorphic Agent, Blueprint Architect) with their capabilities, skills, runtime settings, and A2A protocol metadata, along with tenant configuration data covering LiteLLM proxy setup, LLM caching, MCP server integration, agent behavior toggles, and allowed model lists. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than by other code modules.

## `multi-tenant ai chat/integration platform (journey builder api) with mcp tool integration and temporal workflow orchestration`

Modules participating in the 'multi-tenant ai chat/integration platform (journey builder api) with mcp tool integration and temporal workflow orchestration' domain.

**Modules in this context:**

- `.`

**Capabilities (1):**

- **.** — Repository root for the Reinvention AI Integration Hub / Journey Builder API — a multi-tenant FastAPI backend providing chat completion with MCP server integration and Temporal-based workflow orchestration. This directory holds project-level configuration (packaging via `pyproject.toml`/`requirements.txt`, Nx `project.json`, Alembic migration config, environment template `.env.example`), containerization assets (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), the OpenAPI contract (`openapi.yaml`), documentation (`README.md`, `CODEOWNERS`), a browser-based smoke-test UI (`test-chat.html`), and the two service entry points `start_server.py` (main API via `reinvention_ai_integration_hub.app`) and `start_execution_service.py` (execution service via `execution_service.app`), both of which verify Temporal connectivity before launching Uvicorn.

## `multi-tenant ai/llm integration hub configuration (agent marketplace, model routing, enterprise memory)`

Modules participating in the 'multi-tenant ai/llm integration hub configuration (agent marketplace, model routing, enterprise memory)' domain.

**Modules in this context:**

- `config`

**Capabilities (1):**

- **config** — Central repository for static JSON configuration and documentation used across the Integration Hub. Provides sample tenant settings (`sample_tenant_configs.json`) including LiteLLM proxy endpoints, caching, MCP servers, and allowed models; sample agent definitions (`sample_agents.json`) with A2A protocol cards; marketplace agent templates (`example_marketplace_agents.json`); LLM parameter compatibility rules per provider/model family (`model_config.json`); and context retrieval settings for the Enterprise Memory system (`context_builder_config.json`). Consumed by downstream components including the LiteLLM service tests, HUB-006 shim, and SHARED-001 spikes (api, enforcement, metadata, router) to seed multi-tenant behavior, agent registrations, and model routing rules.

## `multi-tenant configuration management / persistence for an ai integration hub`

Modules participating in the 'multi-tenant configuration management / persistence for an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/tenantconfig`

**Capabilities (1):**

- **tenantconfig** — Provides the tenant configuration persistence layer for the integration hub, defining a `DatabaseAdapter` abstract interface with CRUD operations over tenant configs and offering two implementations: an `AWSRDSPostgresAdapter` backed by SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`) against AWS RDS PostgreSQL, and a `MockConfigAdapter` using local JSON files for tests/dev. A `get_database_adapter` factory selects the appropriate implementation based on environment configuration, and the `database` module manages SQLAlchemy session lifecycle (`get_db`, `init_db`).

## `multi-tenant data residency and regional access compliance`

Modules participating in the 'multi-tenant data residency and regional access compliance' domain.

**Modules in this context:**

- `spikes/SHARED-001/enforcement`

**Capabilities (1):**

- **enforcement** — Provides region-based access control enforcement for tenants, validating tenant regional assignments and gating cross-region data access according to configured policies. Consumes configuration from the `config` module and coordinates with `router.region_router` to determine tenant region routing before applying enforcement decisions.

## `multi-tenant request routing / regional data residency`

Modules participating in the 'multi-tenant request routing / regional data residency' domain.

**Modules in this context:**

- `spikes/SHARED-001/router`

**Capabilities (1):**

- **router** — Provides region-based routing for multi-tenant requests, mapping tenants to their designated regions and dispatching requests accordingly. Depends on `config` to source tenant/region mappings and related settings.

## `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`

Modules participating in the 'multi-tenant workflow orchestration infrastructure (temporal on kubernetes)' domain.

**Modules in this context:**

- `spikes/HUB-001/k8s`

**Capabilities (1):**

- **k8s** — Provides Kubernetes deployment manifests for running Temporal workers in a multi-tenant configuration. Defines three separate `Deployment` resources (`acme-worker-deployment`, `contoso-worker-deployment`, `default-worker-deployment`) that spawn tenant-scoped worker instances, each polling its own task queue. This module is an isolated infrastructure/deployment artifact with no code-level dependencies on other modules in the repo.

## `multi-tenant, multi-region metadata management (tenant configuration/routing infrastructure)`

Modules participating in the 'multi-tenant, multi-region metadata management (tenant configuration/routing infrastructure)' domain.

**Modules in this context:**

- `spikes/SHARED-001/metadata`

**Capabilities (1):**

- **metadata** — Defines the global metadata store for tenant configuration data accessible across all regions. Exposes `GlobalMetadataStore` for retrieving, updating, and checking tenant configurations along with their associated regions. Depends on the `config` module (per the graph) to source tenant/region configuration definitions.

## `security / authentication and threat validation boundary for a connector hub`

Modules participating in the 'security / authentication and threat validation boundary for a connector hub' domain.

**Modules in this context:**

- `spikes/HUB-006/shim`

**Capabilities (1):**

- **shim** — Implements a security shim layer that sits between clients and connectors, providing configuration-driven authentication strategies (OAuth, API keys, JWT), PII/sensitive data redaction on responses, and pre-request threat validation (SQL injection, XSS, path traversal, rate limiting, IP blocking). It composes configuration from the `config` module to drive its auth and filtering behavior, and emits audit events for security compliance.

## `service infrastructure / dependency management for an api services spike`

Modules participating in the 'service infrastructure / dependency management for an api services spike' domain.

**Modules in this context:**

- `spikes/SHARED-002/services`

**Capabilities (1):**

- **services** — Declares the Python runtime dependencies for the SHARED-002 spike's services component, pinning the web/API stack (FastAPI, uvicorn, httpx, pydantic) needed to build and run HTTP services. This module is isolated in the dependency graph, serving purely as a package manifest rather than exporting code.

## `spike/experimental compiled output artifacts for human-in-the-loop workflow prototyping`

Modules participating in the 'spike/experimental compiled output artifacts for human-in-the-loop workflow prototyping' domain.

**Modules in this context:**

- `spikes/HUB-003/compiled_outputs`

**Capabilities (1):**

- **compiled_outputs** — Stores compiled JSON output artifacts produced by the HUB-003 spike, including placeholders for general compilation results (`compiled.json`), branching-related outputs (`branching_compiled.json`), and human-in-the-loop workflow data (`compiled_hitl.json`). This module is isolated in the dependency graph and contains only data artifacts rather than executable code.

## `system architecture and developer documentation for an integration hub / agent orchestration platform`

Modules participating in the 'system architecture and developer documentation for an integration hub / agent orchestration platform' domain.

**Modules in this context:**

- `docs`

**Capabilities (1):**

- **docs** — Provides human-readable documentation and architectural diagrams for the Integration Hub system. Contains descriptions of the overall architecture and technology stack (PostgreSQL, LiteLLM, Temporal, Keycloak, Enterprise Memory, A2A Agents, MCP), the Marketplace agent authentication and registration flow via OAuth token exchanges, a DrawIO component diagram, and a reverse-engineering QA handover workflow for generating documentation from Git repositories. This module is isolated in the dependency graph and serves as reference material rather than executable code.

## `temporal workflow orchestration infrastructure and multi-tenant deployment spike`

Modules participating in the 'temporal workflow orchestration infrastructure and multi-tenant deployment spike' domain.

**Modules in this context:**

- `spikes/HUB-001`

**Capabilities (1):**

- **HUB-001** — Provides the local deployment and verification harness for spike HUB-001 (Temporal Cluster Deployment & Multi-Tenancy). Contains Docker Compose infrastructure for a Temporal stack (server, PostgreSQL, UI, and per-tenant workers for `acme`, `contoso`, `default`, and `journey`), a PowerShell script to register tenant namespaces via `kubectl` and `tctl`, and documentation covering setup, end-to-end run instructions, and acceptance-criteria verification. This module is isolated in the dependency graph — it stands alone as an operational spike environment rather than being imported by other modules.

## `tenant-scoped memory/state storage for a multi-tenant agent or action-tracking system`

Modules participating in the 'tenant-scoped memory/state storage for a multi-tenant agent or action-tracking system' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/memory`

**Capabilities (1):**

- **memory** — Provides a standalone, tenant-scoped in-memory storage microservice built with FastAPI, exposing a REST endpoint to persist action-payload pairs keyed by tenant ID. Packaged as a Docker container running uvicorn on port 8081. The module is isolated with no inter-module dependencies within the codebase, functioning as a self-contained service (likely consumed over HTTP by other services rather than via imports).

## `test fixtures for llm/transcript-processing services`

Modules participating in the 'test fixtures for llm/transcript-processing services' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

**Capabilities (1):**

- **data** — Provides static test fixture data (sample transcripts) used by the litellm_service test suite. Contains a Q1 planning meeting transcript (`sample_transcript.txt`) and a bank customer service PIN-change transcript (`testdata1.txt`) that serve as inputs for exercising transcript-processing and LLM-integration behaviors. This module is isolated in the dependency graph with no fan-in or fan-out at the code level — it is consumed by test files as file-based fixtures.

## `test fixtures for workflow/journey orchestration and agent matching`

Modules participating in the 'test fixtures for workflow/journey orchestration and agent matching' domain.

**Modules in this context:**

- `tests/data`

**Capabilities (1):**

- **Holds static JSON fixture data used by the test suite** — Holds static JSON fixture data used by the test suite. Provides mock payloads representing workflows (collect-to-cash, proposal development, medical device launch, mainframe modernization), journey creation payloads, and agent matching test data. These fixtures support unit and integration tests for journey creation, workflow processing, prompt building, and agent selection logic. The module is isolated with no code imports.

## `travel/journey planning configuration fixtures`

Modules participating in the 'travel/journey planning configuration fixtures' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs`

**Capabilities (1):**

- **configs** — Provides sample configuration fixtures for the SHARED-002 spike, specifically a JSON journey request payload used to exercise trip planning flows with budget, dates, traveler details, and LLM orchestration settings against a local development stack. This module is isolated in the dependency graph and serves as static test/demo input rather than being imported by other modules.

## `uncategorised`

Modules grouped by inferred domain hint.

**Modules in this context:**

- `skills/subskills`
- `src/execution_service/executor`
- `src/reinvention_ai_integration_hub/services`

**Capabilities (3):**

- **(no responsibility returned)** — (no responsibility returned)
- **(no responsibility returned)** — (no responsibility returned)
- **subskills** — Defines the catalog of dynamically-loadable subskills for Ask Mode, providing specialized capability extensions that compose on top of a base skill without replacing it. Each Markdown file is a self-contained skill specification describing purpose, inputs, outputs, behavior guidelines, and cross-skill delegations for a specific domain task (reading formats like PDF/DOCX/XLSX/PPTX/audio/video/email/webpage/image; writing artifacts like memos/emails/reports/presentations/press releases/proposals/status updates; analyzing contracts/financials/feedback/spend/surveys/resumes/RFPs/meetings/policies; researching companies/competitors/people/markets/news/topics/regulations; advising on architecture/methodology/prioritization/risk/vendors/buy-vs-build; planning projects/events/travel/onboarding/rollouts/meetings; communicating with stakeholders/crisis/announcements; auditing bias/PII/compliance; and domain specializations for legal, healthcare, banking KYC, insurance underwriting, tax, and clinical trials). The directory also includes `_classifier_prompt.md` (LLM prompt for selecting the best subskill from user intent), `_config.json` (loader configuration with per-base-skill allow/deny lists and fast-path triggers), and a `README.md` explaining the discovery, classification, loading, and composition architecture. As an isolated module with no graph-level fan-in or fan-out, this directory is consumed at runtime by an external `SubskillClassifier` and loader rather than by Python import.

## `workflow execution context retrieval for ai-assisted workflow inspection (workflow ask mode)`

Modules participating in the 'workflow execution context retrieval for ai-assisted workflow inspection (workflow ask mode)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/workflow_context_source`

**Capabilities (1):**

- **workflow_context_source** — Defines an abstraction for fetching workflow execution context (status, steps) used in Workflow Ask Mode, with a factory that selects a concrete implementation by source type string. Currently ships a Temporal-backed implementation that queries an execution service client to retrieve customer journey workflow context.

## `workflow execution orchestration (temporal-based journey/workflow execution service)`

Modules participating in the 'workflow execution orchestration (temporal-based journey/workflow execution service)' domain.

**Modules in this context:**

- `src/execution_service`

**Capabilities (1):**

- **execution_service** — Bootstraps and manages the lifecycle of the execution service, a FastAPI-based microservice that orchestrates workflow execution via Temporal. The `app.py` module initializes the shared Temporal SDK client and workers on the execution namespace, starts the journey store services, aggregates and registers all API routers (context, execute, health, input, journeys, planning, steps, stream), and handles graceful startup and shutdown. This module operates as a self-contained service entry point with no cross-module graph dependencies reported.

## `workflow execution service api testing / local development configuration`

Modules participating in the 'workflow execution service api testing / local development configuration' domain.

**Modules in this context:**

- `bruno-collection/Execution Service/environments`

**Capabilities (1):**

- **environments** — Provides Bruno environment configuration for local development of the Execution Service API collection, defining shared variables (base URL, authentication token, and resource identifiers) that individual request definitions reference when exercised against a local instance. This module is isolated in the dependency graph and stands alone as configuration input to the Bruno API client.

## `workflow orchestration / integration platform`

Modules participating in the 'workflow orchestration / integration platform' domain.

**Modules in this context:**

- `spikes/HUB-006/hub`

**Capabilities (1):**

- **hub** — Implements the integration hub package, which orchestrates workflow execution by managing workflow runs, dispatching connector steps through a Gateway, and coordinating audit logging of connector invocations. The package exposes `IntegrationHub` as its primary entry point via the `integration_hub` submodule. This module appears to be isolated in the current dependency graph, suggesting it is a standalone spike or top-level orchestrator not yet consumed by other modules in the analyzed scope.

## `workflow orchestration / journey execution engine (hitl-capable)`

Modules participating in the 'workflow orchestration / journey execution engine (hitl-capable)' domain.

**Modules in this context:**

- `spikes/HUB-003/temporal_executor`

**Capabilities (1):**

- **temporal_executor** — Provides a Temporal-based execution runtime for compiled journey manifests, orchestrating multi-step workflows including task execution, human-in-the-loop (HITL) approvals, loops, and conditional branching. The module wraps the Temporal SDK to define workflows (`JourneyWorkflow`), activities (tool execution, approval waits, error handling), configuration, and a client/worker entry point. It also ships CLI runners and example scripts for starting workers and executing journeys from files. This is a standalone spike module (no fan-in/fan-out) intended as a proof-of-concept for HUB-003, consuming compiled manifests produced by a sibling `compiler` package.

## `workflow orchestration / journey execution runtime (temporal-based backend spike)`

Modules participating in the 'workflow orchestration / journey execution runtime (temporal-based backend spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend`

**Capabilities (1):**

- **backend** — Provides the containerized Temporal worker backend infrastructure and command-line utilities for the HUB-001 spike. It includes a Dockerfile for building the Python 3.12-based worker image, a `run_journey.py` CLI that loads compiled journey JSON definitions and launches `JourneyWorkflow` instances via the Temporal client, and a `check_workflows.py` diagnostic tool for inspecting open workflows, task queues, and workflow status summaries. This module appears to be a standalone entrypoint layer (isolated in the graph) that wraps and drives the `app.services.journey_workflow` service.

## `workflow orchestration / journey manifest specification`

Modules participating in the 'workflow orchestration / journey manifest specification' domain.

**Modules in this context:**

- `spikes/HUB-003/manifests`

**Capabilities (1):**

- **manifests** — Provides example journey manifest configurations in JSON format for the HUB-003 spike, demonstrating four distinct workflow orchestration patterns: linear (sequential steps), branching (conditional paths), looping (retry logic), and human-in-the-loop (approval gates). These declarative manifests serve as reference specifications and test fixtures for a journey/workflow orchestration engine. The module is isolated in the dependency graph, functioning purely as static configuration data.

## `workflow orchestration / temporal-based data processing pipeline (hub spike)`

Modules participating in the 'workflow orchestration / temporal-based data processing pipeline (hub spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-001 spike, validating Temporal workflow-based plan execution, worker resilience under Docker container failures, and multi-tenant workflow isolation via task queues. This module is isolated in the dependency graph and serves as a standalone test harness that exercises the spike's `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` components.

## `workflow orchestration and customer journey automation (temporal-driven plan/journey execution with mcp integration for ai-assisted code and workflow generation)`

Modules participating in the 'workflow orchestration and customer journey automation (temporal-driven plan/journey execution with mcp integration for ai-assisted code and workflow generation)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/services`

**Capabilities (1):**

- **services** — This module provides the service layer for a Temporal-based workflow orchestration system, encompassing two parallel workflow tracks: a generic plan execution pipeline (`PlanExecutionWorkflow` with `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, `AggregateActivity`) and a customer journey orchestration pipeline (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`). It includes Temporal client wrappers (`TemporalWorkflowClient`) and worker runners (`TemporalWorker`, `run_worker`, `run_journey_worker`) for lifecycle management, mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) simulating external AI/codegen services, and a manifest event emission subsystem (`emit`, `emit_manifest_event`) that publishes correlation-tracked events to Kafka with logging fallback. The module is currently isolated in the dependency graph (no fan-in/fan-out), suggesting it is a self-contained spike implementation.

## `workflow orchestration infrastructure (temporal integration)`

Modules participating in the 'workflow orchestration infrastructure (temporal integration)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/temporal_service`

**Capabilities (1):**

- **temporal_service** — Provides infrastructure and configuration for integrating Temporal workflow orchestration into the Integration Hub. This module wraps the Temporal SDK client (`TemporalClientWrapper`) for managing connections to a Temporal server, exposes global setters (`set_temporal_client`, `set_temporal_worker`) for singleton access to the client and worker throughout the application, and supplies deployment scaffolding via a `docker-compose.yml` (Temporal server, PostgreSQL backend, web UI) and a `.env.example` template. It is an isolated service module intended to be consumed by workflow-hosting modules that need a configured Temporal client/worker.

## `workflow/journey event streaming and observability (avro-based event schema contracts)`

Modules participating in the 'workflow/journey event streaming and observability (avro-based event schema contracts)' domain.

**Modules in this context:**

- `spikes/HUB-004/schemas`

**Capabilities (1):**

- **schemas** — Defines Avro schemas for event records used in the HUB-004 spike, covering journey-level (`JourneyEvent`), step-level (`StepEvent`), and a unified (`ManifestEvent`) event type that merges both into a single evolvable schema. These schemas standardize event structure — including identifiers, correlation IDs, timestamps, status, and payloads — to support serialization, observability, and tracing across distributed workflow components. The module is currently isolated in the dependency graph, indicating it serves as a standalone schema definition artifact intended for consumption by producers/consumers not yet wired in.

## `workflow/journey execution api contracts`

Modules participating in the 'workflow/journey execution api contracts' domain.

**Modules in this context:**

- `src/execution_service/models`

**Capabilities (1):**

- **models** — Defines the Pydantic request and response schemas for the execution service's journey lifecycle API. This module centralizes the data contracts used for creating, updating, executing, and cancelling journeys, as well as handling human-in-the-loop inputs and step output updates. As an isolated module with no graph-level dependencies, it acts as a standalone schema definition layer intended for use by execution service API handlers.

## `workflow/journey execution orchestration`

Modules participating in the 'workflow/journey execution orchestration' domain.

**Modules in this context:**

- `src/execution_service/services`

**Capabilities (1):**

- **services** — Provides the service layer for the execution_service, encapsulating journey lifecycle operations such as creation, updates, cancellation, and rerun, along with querying journey state, payloads, and step results. State management is delegated to Temporal workflows via a temporal client abstraction.

## `workflow/journey orchestration and execution api testing (agent-based multi-phase workflows with hitl controls)`

Modules participating in the 'workflow/journey orchestration and execution api testing (agent-based multi-phase workflows with hitl controls)' domain.

**Modules in this context:**

- `bruno-collection/Execution Service`

**Capabilities (1):**

- **Execution Service** — Provides a Bruno API test collection documenting and exercising the Execution Service's HTTP endpoints. Covers the full journey lifecycle: creation, updating, approval, execution (full journey, single phase, or single step) with Server-Sent Events streaming, state and payload retrieval, step result inspection, Human-in-the-Loop control signals (pause/resume), cancellation, event streaming, and health checks. Serves as both executable API tests and living documentation for the Execution Service; the module is isolated with no code dependencies on other modules in the graph.

## `workflow/journey orchestration compilation (agentic workflow definition tooling)`

Modules participating in the 'workflow/journey orchestration compilation (agentic workflow definition tooling)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiler`

**Capabilities (1):**

- **compiler** — Provides a journey manifest compiler toolchain that loads, validates, and compiles journey workflow definitions (JSON manifests) into a normalized graph representation. It exposes both a CLI (`main`) and a programmatic API (`compile_journey`) that orchestrate loading manifests from disk (`loader`), schema-based validation (`validator`), typed Pydantic modeling (`models`), and semantic checks (uniqueness, reference integrity, reachability, loop/human-in-the-loop constraints) to produce a `CompiledJourney` with edges and an entry point. This is an isolated spike module with no other in-repo consumers or dependencies.

## `workflow/journey orchestration manifest validation`

Modules participating in the 'workflow/journey orchestration manifest validation' domain.

**Modules in this context:**

- `spikes/HUB-003/schemas`

**Capabilities (1):**

- **schemas** — Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) that establishes foundational structure (required fields, step definitions, common properties) and four specialized schemas that extend it to enforce constraints for distinct journey execution patterns: linear (sequential task-only steps), branching (conditional entry, no loops), looping (loop configurations with required entry), and human-in-the-loop (mixing automated and human intervention steps). This module is isolated with no fan-in/fan-out in the current graph, serving as a standalone schema reference for manifest validation.

## `workflow/journey orchestration with plan execution and event-driven observability`

Modules participating in the 'workflow/journey orchestration with plan execution and event-driven observability' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/schemas`

**Capabilities (1):**

- **schemas** — Defines Pydantic data models used across the backend for structured messaging and API contracts. Contains two schema families: execution plan representations (`Plan`, `Step`, `PlanMetadata`) suitable for JSON serialization over Kafka or HTTP, and event-driven lifecycle schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) that track journey/step started, completed, and failed events with correlation IDs for cross-tenant/workflow/trace observability. The package `__init__` aggregates these submodules into a single import surface. Currently isolated in the dependency graph, meaning consumers are not tracked here but this module is intended as a shared contract layer.

## `workflow/plan templating for a plan-execution or orchestration hub`

Modules participating in the 'workflow/plan templating for a plan-execution or orchestration hub' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/templates`

**Capabilities (1):**

- **templates** — Provides pre-configured plan template factories that produce standardized, schema-conforming plan structures with predefined steps and metadata (e.g., data processing workflows). Currently isolated in the dependency graph, this module serves as a self-contained source of canned plan blueprints intended to be consumed by plan creation or orchestration layers.
