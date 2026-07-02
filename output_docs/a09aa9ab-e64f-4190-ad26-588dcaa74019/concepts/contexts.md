# Multi-tenant AI/LLM agent orchestration and enterprise workflow (‘journey’) execution Documentation — Bounded contexts

A bounded context is a self-consistent area of the domain — its own language, its own rules, its own model boundaries. Modules within a context speak the same dialect; modules across contexts may use the same word for different concepts (e.g. `Customer` in Billing vs Support). Sourced from the business-semantics agent's domain rollup; descriptions are LLM-derived against the modules it groups.

## `agent orchestration / demo environment seeding`

Modules participating in the 'agent orchestration / demo environment seeding' domain.

**Modules in this context:**

- `migrations/seed_data/demo02`

**Capabilities (1):**

- **demo02** — Provides seed data for the demo02 demonstration environment, defining a set of orchestrator and specialized agent configurations (including capabilities, API endpoints, authentication, and metadata) used to initialize the system during database migrations or environment bootstrapping. This module is isolated in the dependency graph, serving as static JSON fixture data consumed by migration or seeding tooling.

## `agent registry / configuration management within an agent execution platform`

Modules participating in the 'agent registry / configuration management within an agent execution platform' domain.

**Modules in this context:**

- `src/execution_service/repositories`

**Capabilities (1):**

- **repositories** — Provides data access for agent registry entries, exposing CRUD operations over agent configurations. Supports a dual-mode implementation: PostgreSQL-backed persistence for production and local JSON file storage for mock/testing scenarios. This module is currently isolated in the dependency graph, suggesting it is a leaf repository layer to be consumed by higher-level services within the execution_service.

## `agent-to-agent (a2a) protocol integration and remote agent task delegation within an ai integration hub`

Modules participating in the 'agent-to-agent (a2a) protocol integration and remote agent task delegation within an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching/a2a`

**Capabilities (1):**

- **a2a** — This module implements Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provides three core capabilities: (1) a discovery service that builds and serves A2A-compliant Agent Cards via FastAPI REST endpoints, enabling agent discovery and skill-based matching against the agent registry; (2) an A2A client agent that delegates tasks to remote agents, managing the full task lifecycle including discovery, matching, execution, state tracking, and cancellation via httpx; and (3) an SDK adapter that provides bidirectional conversion between the project's custom A2A protocol types and the official `a2a-sdk` types for interoperability. The module appears isolated in the dependency graph (no fan-in/fan-out recorded), suggesting it is a self-contained integration layer.

## `ai agent integration hub — persistence layer for multi-tenant agent orchestration and workflow management`

Modules participating in the 'ai agent integration hub — persistence layer for multi-tenant agent orchestration and workflow management' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/repositories`

**Capabilities (1):**

- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence logic for agent registry entries, tenant configurations, and workflow domain objects. It implements the repository pattern with support for PostgreSQL (via SQLAlchemy) and mock/JSON storage backends, and defines abstract interfaces (e.g., `WorkflowRepository`) that concrete implementations like `SQLAlchemyWorkflowRepository` fulfill. This module isolates CRUD operations, ORM mapping, and serialization concerns from the rest of the application.

## `ai agent orchestration / conversational journey execution infrastructure`

Modules participating in the 'ai agent orchestration / conversational journey execution infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/helpers`

**Capabilities (1):**

- **helpers** — Provides a collection of cross-cutting helper utilities for the AI integration hub, including: streaming LLM response transformation into SSE, standardized lifecycle event construction for journeys and steps, metadata dictionary building via a fluent builder pattern, Claude Agent Skills loading from markdown/YAML files with caching and hot-reload, journey conversation context tracking via regex parsing, and a database script for populating agent marketplace metadata. The `helpers` package publicly re-exports `stream_response_builder` for consumers. The graph block indicates no tracked inter-module edges, so collaborators are inferred from internal cross-file imports.

## `ai agent orchestration and integration platform (multi-tenant chat, agent registry with a2a protocol, workflow planning, and rag/context-building)`

Modules participating in the 'ai agent orchestration and integration platform (multi-tenant chat, agent registry with a2a protocol, workflow planning, and rag/context-building)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/models`

**Capabilities (1):**

- **models** — Central Pydantic model layer for the reinvention AI integration hub, defining all domain data structures including tenant configuration, chat completions, agent registry entries, the A2A (Agent-to-Agent) protocol v1.0, planning workflows, context building for Enterprise Memory retrieval, evaluation results, and workflow execution requests. The package's `__init__.py` re-exports models from several submodules to provide a unified access point for data contracts used across the application.

## `ai agent orchestration and model context protocol (mcp) tool integration`

Modules participating in the 'ai agent orchestration and model context protocol (mcp) tool integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/core`

**Capabilities (1):**

- **core** — This module is the core orchestration layer of the AI integration hub, responsible for coordinating agentic LLM workflows with Model Context Protocol (MCP) tool execution. It provides the primary agentic decision loop (`AgenticOrchestrator`) that iteratively calls LLMs with available tools, manages tool discovery and chat completions via LiteLLM (`MCPConnector`), executes MCP tool calls with tenant filtering and retry logic (`MCPExecutor`), and handles tool approval workflows and decision responses (`ToolCallHandler`). It additionally supports agent-to-agent JSON-RPC communication (`A2ACaller`), plan generation validation (`PlanValidator`), workflow state management via a pure state machine (`WorkflowStateMachine`) and SSE event emission (`AgentActivityEmitter`, `PlanningFailedError`), and dynamic skill/prompt loading from markdown (`SkillsLoader`). The module appears self-contained per the graph (no fan-in/fan-out modules recorded), suggesting it is either the top-level entry point or the graph metadata is incomplete; per the file-level imports it consumes `models.chat_completion`, `models.tenant_config`, `models.planning`, and `services.agent_registry_service`.

## `ai agent orchestration and workflow-step-to-agent assignment`

Modules participating in the 'ai agent orchestration and workflow-step-to-agent assignment' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching`

**Capabilities (1):**

- **agent_matching** — Provides agent matching capabilities for assigning AI agents to workflow steps within the reinvention AI integration hub. Offers two matching strategies: a hybrid two-stage approach (`HybridAgentMatcher`) that separates LLM-based skill inference from A2A capability-based agent matching, and a single-shot approach (`SingleShotAgentMatcher`) that performs skill inference and agent ranking in a single LLM call. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and error/result types used across both matching pipelines, integrating with agent registries, MCP connectors, and tenant configuration.

## `ai agent workflow orchestration and execution (journey/plan runtime with hitl support)`

Modules participating in the 'ai agent workflow orchestration and execution (journey/plan runtime with hitl support)' domain.

**Modules in this context:**

- `src/execution_service/executor`

**Capabilities (1):**

- **executor** — This module is the core Journey Executor for the execution service, responsible for taking agent-matched journey plans and executing them sequentially step-by-step. It normalizes heterogeneous plan payloads into a canonical `NormalizedPlan`, resolves each step to an execution target (MCP tools via `MCPToolMatcher`, A2A protocol agents, direct HTTP APIs, or LLM fallback), and drives execution through a Temporal-compatible `Activity` pattern. It handles authentication for outbound agent calls (via `AgentAuthProvider`, `marketplace_auth`, and a Redis-backed `caller_token_store`), detects and manages Human-in-the-Loop (HITL) pauses through `HITLDetector`, fetches presigned URL content, and streams progress to clients as Server-Sent Events via `event_formatter` and the top-level `ExecutionOrchestrator`. The graph indicates this module is currently isolated in the dependency graph (no tracked fan-in/fan-out), suggesting it is either a self-contained subsystem entry point or its consumers are outside the analyzed scope.

## `ai integration hub / journey builder platform orchestrating chat completions and workflow execution over temporal`

Modules participating in the 'ai integration hub / journey builder platform orchestrating chat completions and workflow execution over temporal' domain.

**Modules in this context:**

- `.`

**Capabilities (1):**

- **Repository root for the Reinvention AI Integration Hub / Journey Builder API** — Repository root for the Reinvention AI Integration Hub / Journey Builder API. It houses project-wide configuration (`pyproject.toml`, `requirements.txt`, `alembic.ini`, `project.json`, `.env.example`, `CODEOWNERS`, `.gitignore`), container/orchestration assets (`Dockerfile`, `entrypoint.sh`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`, `test-chat.html`), and the two Uvicorn entry-point scripts (`start_server.py` for the main integration hub app and `start_execution_service.py` for the execution service). Together these files bootstrap the runtime environment, validate Temporal backend reachability before launch, run Alembic migrations on container start, and define how the Journey Builder API, ITSM orchestrator agent, PostgreSQL, Redis, and Temporal services are composed for local and deployed environments.

## `ai workflow orchestration / mcp tool selection for executing plan steps (market research automation)`

Modules participating in the 'ai workflow orchestration / mcp tool selection for executing plan steps (market research automation)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/executor`

**Capabilities (1):**

- **executor** — Provides tool-matching strategies for mapping workflow plan steps to concrete MCP (Model Context Protocol) tools within the executor pipeline. Offers both a static/hard-coded matcher tailored to market-research patterns and a dynamic LLM-driven semantic matcher with lexical fallbacks. Exposes these via lazy-loaded imports so consumers can retrieve them on demand.

## `ai/agent orchestration and integration hub testing (agent registry, workflow-to-agent matching, chat completions with caching, and itsm/servicenow integrations)`

Modules participating in the 'ai/agent orchestration and integration hub testing (agent registry, workflow-to-agent matching, chat completions with caching, and itsm/servicenow integrations)' domain.

**Modules in this context:**

- `tests`

**Capabilities (1):**

- **tests** — Provides the automated test suite for the wider `reinvention_ai_integration_hub` project. Contains pytest-based unit and integration tests covering core services (agent registry, workflow matching, routing/flow detection, unified intent classification, Redis LLM cache keying, control team event emitter, integration engine), API endpoints (chat completions, streaming, Bedrock model support, cache behavior), external integrations (ServiceNow client, ITSM agent A2A responses, marketplace auth, manifest transformer), and a standalone FastAPI Agent Registry app (`agent_registry_app.py`) with its `start_agent_registry_server.py` launcher used for manual/integration testing. Consumed by the spike modules `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001`, which reference these tests as validation harnesses for their respective features.

## `ai/llm integration and model inference orchestration`

Modules participating in the 'ai/llm integration and model inference orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/client`

**Capabilities (1):**

- **client** — Provides a unified LiteLLM client facade that abstracts model inference operations behind a single interface, dynamically routing requests to either an SDK-based or Proxy-based connector. Supports completion, streaming, model listing, and health-check operations while allowing runtime switching between connector types. The module appears isolated in the dependency graph (no declared fan-in/fan-out), suggesting it is a standalone integration surface intended to be composed by higher-level services not yet wired in.

## `ai/llm integration hub — a multi-tenant service orchestrating chat, model evaluation, and agent execution via fastapi`

Modules participating in the 'ai/llm integration hub — a multi-tenant service orchestrating chat, model evaluation, and agent execution via fastapi' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub`

**Capabilities (1):**

- **reinvention_ai_integration_hub** — This module is the top-level FastAPI application package for the Reinvention AI Integration Hub. Its `app.py` bootstraps the web service by configuring the FastAPI instance, registering routers for chat, evaluation, health, models, and agents, wiring up middleware and global exception handlers, running Alembic database migrations, and managing startup/shutdown lifecycle events that initialize the execution service, agent registry, Redis LLM cache, database connections, and control-team event emitter. The package is currently isolated in the dependency graph, indicating it acts as a standalone service entry point rather than being imported by other modules in the codebase.

## `ai/llm integration hub — http api layer for multi-tenant chat completions, agent registry, and model orchestration`

Modules participating in the 'ai/llm integration hub — http api layer for multi-tenant chat completions, agent registry, and model orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub application, exposing endpoints for chat completions (streaming, non-streaming, journey reconnection, cache invalidation), agent lifecycle management (CRUD with tenant-based access), evaluation result retrieval, tenant-scoped model listing, and health/root informational checks. The package aggregates individual router modules and delegates business logic to underlying services, repositories, and auth utilities.

## `ai/llm proxy infrastructure and model routing (litellm + mcp server configuration management)`

Modules participating in the 'ai/llm proxy infrastructure and model routing (litellm + mcp server configuration management)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service`

**Capabilities (1):**

- **litellm_service** — Deploys and configures a LiteLLM proxy server as a self-contained, isolated service within the integration hub. It provides multi-tenant AI model routing backed by PostgreSQL, orchestrated via Docker Compose (proxy, database, and a config-sync sidecar). The module exposes a `Config` class for reading LiteLLM SDK/proxy settings from environment variables, a `sync_mcp_servers_to_db` routine that reconciles MCP (Model Context Protocol) server definitions from a YAML file into the LiteLLM database over HTTP, and supporting shell/Python entrypoints (`entrypoint-sync.sh`, `healthcheck.py`) that gate synchronization on proxy health. The graph indicates this module is currently isolated — it is not imported by other Python modules in the repo and does not import from them, so it operates as a standalone deployable service.

## `api testing / developer tooling for an agent orchestration and journey/workflow builder platform (a2a protocol)`

Modules participating in the 'api testing / developer tooling for an agent orchestration and journey/workflow builder platform (a2a protocol)' domain.

**Modules in this context:**

- `bruno-collection/jounery builder service`

**Capabilities (1):**

- **jounery builder service** — Provides a Bruno API collection ('Journey Builder API') that documents and exercises the HTTP endpoints of the Journey Builder service running on localhost:8001 (with chat completion endpoints on localhost:8000). The collection covers agent lifecycle operations (register standard/marketplace agents, get, list, update status, delete), model listing, workflow execution via streaming, chat completions (streaming and non-streaming) for generating workflows, and service health checks. This module is an isolated tooling/testing artifact — it has no code fan-in or fan-out — meant to help developers manually invoke and validate the Journey Builder service's REST API.

## `api testing / workflow execution service configuration`

Modules participating in the 'api testing / workflow execution service configuration' domain.

**Modules in this context:**

- `bruno-collection/Execution Service/environments`

**Capabilities (1):**

- **environments** — Provides Bruno API client environment configuration for the Execution Service in local development. Defines variables such as `BASE_URL`, `token`, `tenant_id`, `workflow_id`, `step_id`, and `journey_id` used when executing API test requests against a locally running Execution Service. This module is isolated with no code-level dependencies on other modules; it functions purely as a configuration input for the Bruno collection runtime.

## `application configuration / infrastructure settings for a backend hub integrating mcp services, kafka, and a schema registry`

Modules participating in the 'application configuration / infrastructure settings for a backend hub integrating mcp services, kafka, and a schema registry' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/core`

**Capabilities (1):**

- **Provides centralized application configuration for the HUB-001 backend spike** — Provides centralized application configuration for the HUB-001 backend spike. Exposes a `Settings` class that reads environment variables (with defaults) for backend URLs, MCP service endpoints, Kafka bootstrap servers, and schema registry URL, giving other parts of the app a single place to obtain runtime configuration. Currently isolated in the dependency graph with no known internal collaborators.

## `authentication & authorization (identity/access management via keycloak)`

Modules participating in the 'authentication & authorization (identity/access management via keycloak)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/auth`

**Capabilities (1):**

- **auth** — Provides authentication and authorization infrastructure for the application, centered on Keycloak-based JWT token validation and OAuth 2.0 token exchange (RFC 8693). Exposes FastAPI dependency injection utilities (`get_token_claims`) that verify Bearer tokens, extract user claims into `TokenClaims`, enforce role-based access policies via `check_decision`, and seed request context for event tracing. The module is currently isolated in the dependency graph but is designed to be consumed by API route handlers requiring authenticated access.

## `authorization / policy enforcement (development configuration)`

Modules participating in the 'authorization / policy enforcement (development configuration)' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs/opa`

**Capabilities (1):**

- **opa** — Provides an Open Policy Agent (OPA) policy configuration for local development environments. Contains a single Rego policy file that unconditionally grants access via an `allow` rule, serving as a permissive stand-in for real authorization logic during development and testing. This module is isolated with no code dependencies and is consumed at runtime by an OPA server rather than imported by other modules.

## `authorization / policy enforcement for multi-tenant connector invocations`

Modules participating in the 'authorization / policy enforcement for multi-tenant connector invocations' domain.

**Modules in this context:**

- `spikes/HUB-006/policy`

**Capabilities (1):**

- **policy** — Provides an OPA-like (Open Policy Agent) policy engine for tenant-specific authorization of connector invocations. Enforces deny-by-default authorization with allowlists governing which connectors, operations, regions, and data classifications a tenant may access, returning structured policy decisions. This module appears isolated (no graph-tracked producers or consumers), suggesting it is a standalone spike/prototype exploring policy enforcement for the HUB-006 initiative.

## `backend application package initialization`

Modules participating in the 'backend application package initialization' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app`

**Capabilities (1):**

- **app** — Serves as the root Python package marker for the backend application in the HUB-001 spike, enabling the `app` directory to be importable as a package. Currently empty and isolated with no fan-in or fan-out module dependencies.

## `canvas journey workflow orchestration via mcp (model context protocol)`

Modules participating in the 'canvas journey workflow orchestration via mcp (model context protocol)' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-client`

**Capabilities (1):**

- **mcp-client** — Standalone spike module (HUB-002) providing an MCP (Model Context Protocol) client for executing and monitoring Canvas journey workflows. It loads journey definitions from JSON manifests, invokes FastMCP tools to compile and run them, and streams real-time execution progress. The module is packaged as a Docker container with pinned Python dependencies. Per the dependency graph, it is isolated with no fan-in or fan-out to other internal modules, indicating it is an experimental/prototype component.

## `ci/cd pipeline configuration for a python-based integration hub deployed to kubernetes`

Modules participating in the 'ci/cd pipeline configuration for a python-based integration hub deployed to kubernetes' domain.

**Modules in this context:**

- `.github/workflows`

**Capabilities (1):**

- **Defines the GitHub Actions CI/CD entrypoint for the Integration Hub application** — Defines the GitHub Actions CI/CD entrypoint for the Integration Hub application. Triggers on pull requests and pushes to designated branches and delegates the actual build, test, and deployment (to AWS ECR/EKS) work to a reusable external workflow `py-k8s-build-deploy.yml`. This module is isolated within the repo's code dependency graph, serving purely as pipeline configuration.

## `compliance / audit logging for an integration hub`

Modules participating in the 'compliance / audit logging for an integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/audit`

**Capabilities (1):**

- **audit** — Provides a centralized audit logging module for the Integration Hub system, capturing and reporting events at system boundaries for compliance and regulatory purposes. Exposes an `AuditService` and `AuditEventType` enum via the package's public interface. Currently isolated in the dependency graph with no known internal collaborators.

## `configuration management for api connector/integration hub`

Modules participating in the 'configuration management for api connector/integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/config`

**Capabilities (1):**

- **config** — Provides centralized configuration management for the HUB-006 spike, loading and validating JSON configuration files (connectors, filtering rules, JWKS settings) from a directory and exposing typed accessors for connector-specific settings such as authentication strategies, rate limits, and allowed operations. Currently isolated in the module dependency graph with no known internal consumers or dependencies.

## `cross-cutting observability and request validation for an ai integration/orchestration platform`

Modules participating in the 'cross-cutting observability and request validation for an ai integration/orchestration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/utils`

**Capabilities (1):**

- **utils** — Provides shared utility functions for the Integration Hub, primarily focused on observability and request hygiene. It emits Control Team lifecycle events (streams, journeys, steps, errors) to Kafka with trace/JWT context propagation via `contextvars`, and validates/sanitizes HTTP header identifiers (`trace_id`, `transaction_id`, `product_caller`) used across the service. The package is currently isolated in the dependency graph, indicating it is a leaf utility module ready to be consumed by higher-level API and orchestration layers.

## `database migration tooling / devops`

Modules participating in the 'database migration tooling / devops' domain.

**Modules in this context:**

- `scripts`

**Capabilities (1):**

- **Provides standalone operational scripts for the project** — Provides standalone operational scripts for the project. Currently contains a single utility, `check_migration_state.py`, which verifies whether the database schema is aligned with the latest Alembic migration head by querying the `alembic_version` table and comparing against the Alembic script directory's head revision. The module is isolated in the dependency graph, indicating these scripts are invoked directly (e.g., via CLI or CI) rather than imported by other application code.

## `database provisioning and schema management for a multi-tenant integration hub`

Modules participating in the 'database provisioning and schema management for a multi-tenant integration hub' domain.

**Modules in this context:**

- `db_configration`

**Capabilities (1):**

- **db_configration** — Provides the database schema definition and setup tooling for the Integration Hub's PostgreSQL backend. Contains the SQL schema for tenant configurations and agent registry tables, plus a standalone CLI utility (`setup_database.py`) that loads environment configuration, verifies dependencies, creates the database if missing, applies the schema, and optionally loads sample data. This module is isolated from the rest of the codebase and is intended to be invoked as a one-time provisioning/bootstrap step rather than imported by application code.

## `database schema and seed-data migrations for a multi-tenant integration hub / agent registry platform`

Modules participating in the 'database schema and seed-data migrations for a multi-tenant integration hub / agent registry platform' domain.

**Modules in this context:**

- `migrations/versions`

**Capabilities (1):**

- **versions** — Contains the Alembic migration version scripts that define and evolve the Integration Hub database schema over time. The baseline migration (`0001`) creates the core `ih_tenant_configs` and `agent_registry` tables, `0002` seeds them from environment-specific JSON seed files (with env-var placeholder resolution), and subsequent revisions incrementally adjust tenant configurations (Redis URLs, semantic cache/rerank/embedding settings, cache tuning thresholds, allowed model lists) and agent registry entries (input/output schemas, timeouts, enabled flags for agents like `codebuilder-009`, `deployer-010`, and ReverseEng). Each script exports `upgrade`/`downgrade` for forward and reverse application. The module is isolated in the import graph — it is executed by the Alembic CLI/runtime rather than imported by application code.

## `database schema management / devops tooling`

Modules participating in the 'database schema management / devops tooling' domain.

**Modules in this context:**

- `migrations`

**Capabilities (1):**

- **migrations** — Provides the Alembic database migration infrastructure for the project, including environment configuration (`env.py`) that supports both offline SQL generation and online direct-connection migration modes, a Mako template (`script.py.mako`) for scaffolding new revision scripts, and documentation for migration workflows and seeding. This module is isolated in the dependency graph and serves as a standalone tooling entry point invoked via the Alembic CLI rather than imported by application code.

## `demo/seed data provisioning for a multi-agent system`

Modules participating in the 'demo/seed data provisioning for a multi-agent system' domain.

**Modules in this context:**

- `migrations/seed_data/demo01`

**Capabilities (1):**

- **demo01** — Holds static seed data for the 'demo01' demonstration environment, specifically an `agents.json` file that predefines a set of agent instances (orchestrator, architect, and specialized agents) along with their runtime configurations, skills, and authentication credentials. This module is consumed at system initialization / database seeding time to bootstrap a working demo deployment. It has no code dependencies and is isolated in the module graph.

## `developer infrastructure / local environment tooling`

Modules participating in the 'developer infrastructure / local environment tooling' domain.

**Modules in this context:**

- `spikes/SHARED-002`

**Capabilities (1):**

- **SHARED-002** — Provides the SHARED-002 spike that defines a local development environment via Docker Compose, orchestrating supporting infrastructure services (PostgreSQL, Redis, MinIO/Mailpit per the README; Kafka, Temporal, Qdrant, OPA, Keycloak plus the `hub` and `memory` application services per the compose file) with networking, volumes, and inter-service dependencies for developer setup. It is an isolated module with no code-level fan-in or fan-out, serving as infrastructure tooling rather than an importable component.

## `developer tooling / ai assistant configuration`

Modules participating in the 'developer tooling / ai assistant configuration' domain.

**Modules in this context:**

- `.github/instructions`

**Capabilities (1):**

- **instructions** — Holds repository-level coding instructions for AI/automation agents working in this project. Specifically, the single file `coding.instructions.md` directs contributors (or AI assistants) to avoid generating extraneous documentation files and to request clarification from the user rather than making assumptions. This module is isolated in the dependency graph and serves purely as a configuration/guidance artifact consumed by tooling (e.g., GitHub Copilot instructions).

## `developer tooling / local environment bootstrap`

Modules participating in the 'developer tooling / local environment bootstrap' domain.

**Modules in this context:**

- `spikes/SHARED-002/scripts`

**Capabilities (1):**

- **scripts** — Provides cross-platform developer convenience scripts for launching the SHARED-002 spike's local development environment via Docker Compose. Contains equivalent PowerShell (`run_local.ps1`) and Bash (`run_local.sh`) entrypoints that change into the project directory and bring up the containerized stack. This module is isolated with no code-level dependencies on other modules in the repository.

## `development environment seeding / configuration bootstrap for a multi-tenant agent orchestration platform`

Modules participating in the 'development environment seeding / configuration bootstrap for a multi-tenant agent orchestration platform' domain.

**Modules in this context:**

- `migrations/seed_data/dev01`

**Capabilities (1):**

- **dev01** — Contains static JSON seed data for the dev01 development environment, providing initial configurations for agents (orchestrator and specialized agents with capabilities, endpoints, and auth settings) and tenant configurations (LiteLLM proxy, LLM caching, MCP server endpoints, and agent behavior parameters for 'Integration Hub Tenant 1'). This module is isolated with no code dependencies; it is consumed by migration/seeding tooling at deployment time to bootstrap the dev01 environment.

## `devops agent orchestration / system seeding`

Modules participating in the 'devops agent orchestration / system seeding' domain.

**Modules in this context:**

- `migrations/seed_data/devops11`

**Capabilities (1):**

- **devops11** — Provides seed data for initializing the devops11 environment's agent registry, defining an orchestrator agent alongside specialized agents (code generation, deployment, monitoring) with their capabilities, API endpoints, authentication methods, and metadata. This module is isolated in the dependency graph and serves as a static data fixture consumed during migrations or environment bootstrapping.

## `distributed workflow orchestration infrastructure`

Modules participating in the 'distributed workflow orchestration infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/temporal_service`

**Capabilities (1):**

- **temporal_service** — Provides the core Temporal workflow infrastructure integration for the Integration Hub, wrapping the Temporal SDK client for connection lifecycle management and acting as a central registry (via singleton setters) for the Temporal client and worker instances used across the application. Includes Docker Compose orchestration for running Temporal server, PostgreSQL persistence, and the Temporal UI, along with environment configuration templates for connection, concurrency, retry, timeout, and HITL settings. This module appears isolated in the current dependency graph, suggesting it is either newly introduced or consumed dynamically at runtime rather than through static imports.

## `durable workflow orchestration for ai agent journey/plan execution (execution backend)`

Modules participating in the 'durable workflow orchestration for ai agent journey/plan execution (execution backend)' domain.

**Modules in this context:**

- `src/execution_service/executor/temporal`

**Capabilities (1):**

- **temporal** — Implements the Temporal-based execution backend for the execution service, providing durable, distributed workflow orchestration of journey plans and planning lifecycles. It defines Temporal workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`), activities that bridge to core agent execution logic (`resolve_and_execute_step`, `_signal_tool_result`, etc.), an embedded worker (`EmbeddedTemporalWorker`) that manages per-tenant task queues inside the ih-server process, and an executor-specific client (`ExecutorTemporalClient`) for starting workflows and sending signals/queries. It also provides supporting utilities for DAG construction and cycle detection, HITL (human-in-the-loop) coordination, tool execution with retries and concurrency control, error classification for retry decisions, and a streaming helper (`TemporalExecutionStreamHelper`) that emits SSE-format events so the Temporal backend can be swapped in as a drop-in replacement for the in-process executor. Lazy loading via `__getattr__` in `__init__.py` avoids importing heavy Temporal SDK dependencies during worker validation.

## `enterprise ai assistant configuration for transformation journeys, itsm automation, and knowledge-based q&a`

Modules participating in the 'enterprise ai assistant configuration for transformation journeys, itsm automation, and knowledge-based q&a' domain.

**Modules in this context:**

- `skills`

**Capabilities (1):**

- **skills** — This module houses declarative Markdown skill specifications and prompt-style operating manuals for various AI assistant modes and journey-building capabilities. It defines the roles, scope boundaries, interaction protocols, workflow phases, and output formats (including EXECUTION_PAYLOAD JSON and SSE event schemas) for assistants such as ASK MODE, ITSM Engineering Journey, Journey Builder (deterministic and non-deterministic variants), UMP/Reinvention AI Assistants, and Integration Hub Journey Builder. It also documents the planning orchestrator's real-time event protocol and maps journey phases to MCP-powered tool chains (e.g., tavily_search, fetch, creative_brief, generateImageUrl, method_one_workflow). As an isolated module with no code-level fan-in or fan-out, it serves as configuration/documentation content consumed at runtime by LLM-driven agents rather than as importable code.

## `enterprise integration / secure connector gateway for third-party saas platforms (salesforce, servicenow, zendesk)`

Modules participating in the 'enterprise integration / secure connector gateway for third-party saas platforms (salesforce, servicenow, zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006`

**Capabilities (1):**

- **HUB-006** — Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector integration service (Salesforce, ServiceNow, Zendesk) with Docker/Docker Compose deployment, environment configuration templates, a top-level test runner (`run_tests.py`) that delegates to the `tests` module, and architecture documentation (Mermaid sequence diagrams and draw.io UML) describing request flow through the Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

## `enterprise saas integrations (crm / itsm / customer support) for a security-audited data hub poc`

Modules participating in the 'enterprise saas integrations (crm / itsm / customer support) for a security-audited data hub poc' domain.

**Modules in this context:**

- `spikes/HUB-006/connectors`

**Capabilities (1):**

- **connectors** — Provides a unified package of mock external service connectors (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, aggregating them via `__init__.py` to offer a single import surface. Each connector simulates its respective third-party API (CRM, ITSM, support ticketing) with in-memory data stores, token-based authentication, security validation, and audit logging hooks — intended for POC/testing rather than real integration. The module is isolated in the current dependency graph, indicating it is a standalone integration layer likely consumed by higher-level orchestration code not captured here.

## `event publishing / observability testing`

Modules participating in the 'event publishing / observability testing' domain.

**Modules in this context:**

- `event-library/tests`

**Capabilities (1):**

- **tests** — Provides the unit test suite for the `event-library` module, verifying the behavior of `send_event` and `EventContext` including event emission, JWT token enrichment, trace ID propagation, OpenTelemetry integration, and validation of required fields. It is an isolated test module with no fan-in or fan-out to other project modules.

## `event streaming / manifest event publishing (kafka-based messaging spike, hub-004)`

Modules participating in the 'event streaming / manifest event publishing (kafka-based messaging spike, hub-004)' domain.

**Modules in this context:**

- `spikes/HUB-004/producer`

**Capabilities (1):**

- **producer** — Provides a Kafka producer package for emitting manifest journey and step events to a Kafka topic. It handles Avro serialization via Schema Registry, event normalization, keyed partitioning, and delivery with error handling and logging. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), operating as a standalone spike component.

## `event streaming / messaging infrastructure (kafka producer library)`

Modules participating in the 'event streaming / messaging infrastructure (kafka producer library)' domain.

**Modules in this context:**

- `event-library`

**Capabilities (1):**

- **event-library** — Packages and distributes `reinvention-ai-kafka`, a reusable Kafka producer library intended to be installed by other Reinvention AI modules for emitting Kafka messages. This directory contains only the package manifest (`pyproject.toml`) and usage documentation (`README.md`); it is an isolated module in the dependency graph, meaning no other modules in this repository currently import from it — it is consumed externally as a published Python package.

## `event streaming / observability infrastructure spike`

Modules participating in the 'event streaming / observability infrastructure spike' domain.

**Modules in this context:**

- `spikes/HUB-004`

**Capabilities (1):**

- **HUB-004** — Standalone spike (HUB-004) exploring Kafka event backbone integration for event-driven observability with Temporal workflows. Provides local Kafka infrastructure via Docker Compose (Zookeeper, broker, Schema Registry, Kafka UI), Python configuration for connecting producers/consumers, and design documentation for manifest journey and step event topics including naming, partitioning, and schema evolution. Isolated from the rest of the codebase — serves as a reference prototype and design record rather than production-integrated code.

## `event streaming / workflow event schemas (avro contracts for journey and step tracking)`

Modules participating in the 'event streaming / workflow event schemas (avro contracts for journey and step tracking)' domain.

**Modules in this context:**

- `spikes/HUB-004/schemas`

**Capabilities (1):**

- **schemas** — Provides Avro schema definitions for events emitted in the HUB-004 spike, defining the on-the-wire contracts for JourneyEvent, StepEvent, and a unified ManifestEvent that can represent both journey- and step-level events with correlation identifiers and flexible payload fields. This module is isolated in the dependency graph and serves as a standalone schema registry artifact for downstream producers/consumers.

## `event-driven messaging / control tower observability for manifest processing`

Modules participating in the 'event-driven messaging / control tower observability for manifest processing' domain.

**Modules in this context:**

- `spikes/HUB-004/consumer`

**Capabilities (1):**

- **Provides a Kafka-based Control Tower consumer that subscribes to the `skyhigh** — Provides a Kafka-based Control Tower consumer that subscribes to the `skyhigh.manifest.events.v1` topic, deserializes Avro-encoded manifest journey and step events via the schema registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is an isolated spike (HUB-004) with no in-repo consumers or dependencies in the module graph.

## `event-driven messaging / kafka integration testing for a control-tower / manifest tracking system`

Modules participating in the 'event-driven messaging / kafka integration testing for a control-tower / manifest tracking system' domain.

**Modules in this context:**

- `spikes/HUB-004/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-004 spike's Kafka messaging layer, validating end-to-end production and consumption of manifest events (journey and step events) via `KafkaProducer` and `ControlTowerConsumer`. Tests verify correlation ID preservation and latency thresholds. This is an isolated test module with no fan-in or fan-out in the module graph, exercising the spike's Kafka producer, consumer, and config components directly.

## `event-driven messaging infrastructure / kafka event publishing`

Modules participating in the 'event-driven messaging infrastructure / kafka event publishing' domain.

**Modules in this context:**

- `event-library/src/event_library`

**Capabilities (1):**

- **event_library** — Provides a self-contained event publishing library that emits CloudEvents-compatible messages to Kafka. It wraps producer lifecycle management, topic derivation from event types, and enriches event envelopes with contextual metadata extracted from JWT tokens and OpenTelemetry traces. The top-level `send_event` function offers a simplified public API, composing `KafkaEventService` (envelope construction and context handling) over `KafkaPublishService` (connection and delivery), with configuration loaded via Pydantic `Settings` from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone utility intended to be consumed by external services.

## `infrastructure / deployment configuration for a workflow orchestration hub`

Modules participating in the 'infrastructure / deployment configuration for a workflow orchestration hub' domain.

**Modules in this context:**

- `spikes/HUB-001/helm`

**Capabilities (1):**

- **Provides Helm chart values (`temporal-values** — Provides Helm chart values (`temporal-values.yaml`) for deploying a Temporal server with Cassandra persistence and the Temporal UI, defining multi-tenant namespaces for development, staging, and production environments as part of the HUB-001 spike. This module is isolated with no code-level dependents; it is consumed by Helm tooling at deploy time rather than by other modules in the repository.

## `integration governance / connector orchestration for enterprise saas systems (crm, itsm, customer support)`

Modules participating in the 'integration governance / connector orchestration for enterprise saas systems (crm, itsm, customer support)' domain.

**Modules in this context:**

- `spikes/HUB-006/gateway`

**Capabilities (1):**

- **gateway** — This isolated module provides a gateway orchestration layer for external service connector invocations. The `ConnectorGateway` class in `connector_gateway.py` centralizes governance concerns — policy enforcement, authentication handling, audit logging, and data filtering — around calls to third-party connectors such as Salesforce, ServiceNow, and Zendesk. The package's `__init__.py` re-exports the `connector_gateway` submodule as the public entry point.

## `integration hub / developer documentation`

Modules participating in the 'integration hub / developer documentation' domain.

**Modules in this context:**

- `docs`

**Capabilities (1):**

- **docs** — Houses project documentation assets describing the Integration Hub's architecture and workflows. Contents include an architectural draw.io diagram, a comprehensive architecture markdown covering the API Gateway, orchestration service, integrations, and tools, an authentication-flow document for Marketplace agents (registration and OBO token exchange), and a QA handover guide for the Reverse Engineering flow. This module is isolated in the dependency graph — it neither imports from nor is imported by other code modules, serving purely as human-readable reference material.

## `integration/workflow orchestration platform`

Modules participating in the 'integration/workflow orchestration platform' domain.

**Modules in this context:**

- `spikes/HUB-006/hub`

**Capabilities (1):**

- **hub** — Provides the `hub` package which centralizes workflow orchestration via the `IntegrationHub` class. It coordinates workflow runs by dispatching connector calls through a gateway and recording interactions through an audit layer, acting as the top-level entry point for multi-connector workflow integration in the HUB-006 spike.

## `journey compilation/execution api (performance spike comparing rest vs rpc)`

Modules participating in the 'journey compilation/execution api (performance spike comparing rest vs rpc)' domain.

**Modules in this context:**

- `spikes/HUB-002/rest-api`

**Capabilities (1):**

- **rest-api** — Provides a standalone REST API spike (HUB-002) for the Journey system, exposing FastAPI endpoints to compile and asynchronously execute journeys with status polling. Primarily used as a benchmarking harness to compare REST-based latency against an RPC-based alternative. The module is isolated in the dependency graph, indicating it is a self-contained experimental spike rather than a production-integrated component.

## `journey manifest compilation and temporal workflow orchestration (proof-of-concept spike)`

Modules participating in the 'journey manifest compilation and temporal workflow orchestration (proof-of-concept spike)' domain.

**Modules in this context:**

- `spikes/HUB-003`

**Capabilities (1):**

- **HUB-003** — Contains the HUB-003 spike/POC that validates journey manifest schema design, compilation, and Temporal workflow execution. Provides a top-level test runner (`run_tests.py`) that orchestrates validation, compilation, and negative-case test suites from the `tests` module, along with project documentation, dependency specifications, and Git ignore rules for the spike environment.

## `journey manifest compilation and validation testing`

Modules participating in the 'journey manifest compilation and validation testing' domain.

**Modules in this context:**

- `spikes/HUB-003/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the HUB-003 journey compiler spike, covering positive compilation of example manifests, manifest validation against schemas, CLI-driven validate/compile workflows, and negative test cases ensuring invalid manifests (duplicate step IDs, invalid references, missing required fields, bad loop parameters, invalid entry steps) raise appropriate `CompilationError` exceptions. This module is isolated in the dependency graph and exists solely to exercise the sibling `compiler` package (`compiler.compiler` and `compiler.validator`).

## `journey orchestration / tenant-scoped event processing (test fixtures)`

Modules participating in the 'journey orchestration / tenant-scoped event processing (test fixtures)' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs`

**Capabilities (1):**

- **configs** — Provides static configuration/fixture data for the SHARED-002 spike, specifically a `sample_journey.json` file containing a tenant identifier, an action type, and a payload message used as sample input for journey-related operations. The module is isolated in the dependency graph, indicating it is consumed indirectly (e.g., loaded at runtime) rather than imported.

## `journey orchestration / workflow execution exposed via the model context protocol (mcp)`

Modules participating in the 'journey orchestration / workflow execution exposed via the model context protocol (mcp)' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-server`

**Capabilities (1):**

- **mcp-server** — Standalone spike implementation of a Journey MCP (Model Context Protocol) server that exposes tools for compiling, running, and querying multi-step journey definitions. The module packages a FastMCP-based service (`server.py`) with Pydantic schemas (`schemas.py`) for journey/run/status payloads and a thread-safe in-memory `SessionManager` for tracking journey definitions and their runs. It is containerized via a Dockerfile and declares its Python dependencies in requirements.txt. The graph indicates this module is isolated (no intra-repo fan-in or fan-out), consistent with its role as an exploratory HUB-002 spike.

## `journey orchestration hub / api gateway for a multi-service memory-storage spike`

Modules participating in the 'journey orchestration hub / api gateway for a multi-service memory-storage spike' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/hub`

**Capabilities (1):**

- **hub** — Defines the Hub microservice for a SHARED-002 spike: a small FastAPI application (`main.py`) exposing a POST endpoint (`run_journey`) that accepts a `JourneyRequest` payload and forwards it via `httpx` to a downstream memory service for persistence. Packaged as a container via the `Dockerfile` (Python 3.12 slim base) running under uvicorn with hot reload for development. The module is isolated in the dependency graph — it has no in-repo fan-in or fan-out and communicates with peer services strictly over HTTP.

## `journey/pipeline execution test fixtures`

Modules participating in the 'journey/pipeline execution test fixtures' domain.

**Modules in this context:**

- `spikes/HUB-002/inputs`

**Capabilities (1):**

- **inputs** — Provides static JSON fixture files representing example journey definitions used as inputs for the HUB-002 spike. Contains both a valid multi-step pipeline configuration (`example_journey_correct.json`) and an intentionally failing configuration (`example_journey_with_error.json`) to exercise happy-path and error-handling scenarios in the journey execution system. This module is isolated with no code dependencies — it purely supplies sample data.

## `kafka/schema registry provisioning for manifest event streaming (skyhigh hub spike)`

Modules participating in the 'kafka/schema registry provisioning for manifest event streaming (skyhigh hub spike)' domain.

**Modules in this context:**

- `spikes/HUB-004/scripts`

**Capabilities (1):**

- **scripts** — Provides operational shell scripts for bootstrapping the Kafka infrastructure used in the HUB-004 spike: `create_topics.sh` creates and verifies the `skyhigh.manifest.events.v1` topic (3 partitions, RF=1) via `kafka-topics` inside Docker, and `register_schemas.sh` registers the `manifest_event.avsc` Avro schema under the subject `skyhigh.manifest.events.v1-value` in the Schema Registry by flattening the schema with Python and POSTing it via curl. This module is isolated in the dependency graph and serves as a standalone setup/provisioning utility.

## `kubernetes deployment / infrastructure-as-code for the integration-hub api service`

Modules participating in the 'kubernetes deployment / infrastructure-as-code for the integration-hub api service' domain.

**Modules in this context:**

- `k8s`

**Capabilities (1):**

- **k8s** — Provides the complete Kubernetes deployment manifests for the integration-hub application, composed via Kustomize. Defines all cluster resources required to run the service: Namespace, ServiceAccount, ConfigMap (model settings, auth, service URLs), Secret (DB credentials, Keycloak client secrets, LiteLLM API keys), Deployment (replicas, resource limits, scheduling), Service (ClusterIP on port 8000 with Prometheus scraping), and Ingress (nginx-based external exposure at '/riai/integration-hub' with rate limiting and timeouts). This module is isolated in the dependency graph as it contains infrastructure-as-code YAML rather than application code.

## `llm integration / ai model inference connectivity`

Modules participating in the 'llm integration / ai model inference connectivity' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

**Capabilities (1):**

- **connectors** — Provides connector implementations for the LiteLLM service, offering two interchangeable strategies for interacting with LLM providers: direct SDK-based inference via `SDKConnector` and remote proxy-server-based inference via `ProxyConnector`. Both connectors support synchronous and streaming completions across multiple LLM providers, with the proxy variant additionally exposing model listing and health checks. This module is isolated in the dependency graph and acts as a self-contained abstraction layer for LiteLLM connectivity choices.

## `llm integration testing / observability artifacts`

Modules participating in the 'llm integration testing / observability artifacts' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/output`

**Capabilities (1):**

- **Stores JSON test output artifacts produced by the litellm_service test suite** — Stores JSON test output artifacts produced by the litellm_service test suite. These files capture historical results from various test scenarios including SDK-vs-proxy performance comparisons, multi-model metrics benchmarking, tenant-based model access restriction validation, and throttling/rate-limiting behavior tests. The directory serves as a passive results archive with no code dependencies (isolated in the module graph), used for post-hoc analysis and regression tracking of the LiteLLM service integration.

## `llm integration testing and benchmarking (multi-tenant ai gateway qa)`

Modules participating in the 'llm integration testing and benchmarking (multi-tenant ai gateway qa)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test`

**Capabilities (1):**

- **test** — This module contains a suite of test harnesses and benchmarking utilities for the LiteLLM service, exercising the `LiteLLMClient` across multiple operational concerns: SDK-vs-Proxy performance comparison, multi-model routing through the proxy, transcript summarization workflows, multi-tenant access restrictions, and rate-limiting/throttling behavior. Each test script loads environment configuration via `dotenv`, invokes the client against live or proxied LLM endpoints, and produces structured metrics/reports (durations, token usage, success rates, error breakdowns). It depends on the shared `config` module for configuration values and consumes the sibling `client.client.LiteLLMClient` as the system-under-test; it has no fan-in consumers, consistent with being an executable test/verification layer rather than importable library code.

## `llm prompt engineering / ai agent orchestration templates`

Modules participating in the 'llm prompt engineering / ai agent orchestration templates' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/prompts`

**Capabilities (1):**

- **prompts** — Centralizes prompt templates and prompt-generation utilities used across the AI integration hub. The subpackage aggregates specialized prompt modules covering agent ranking, journey synthesis, skill inference, summarization, evaluation of AI outputs, and a placeholder for ask-mode intent classification. The `__init__.py` re-exports from these submodules to provide a single entry point for prompt access. The graph reports this module as isolated (no tracked internal fan-in/fan-out), suggesting it is either a leaf utility layer intended to be consumed by higher-level orchestration code not yet wired in, or its consumers import prompts dynamically.

## `llm proxy / ai model gateway infrastructure`

Modules participating in the 'llm proxy / ai model gateway infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/server`

**Capabilities (1):**

- **server** — Bootstraps and configures a LiteLLM proxy server that fronts a large catalog of third-party LLM providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The `config.yaml` declares the `model_list` with provider credentials and endpoints, while `start_server.py` verifies/installs dependencies, loads environment variables via `dotenv`, and launches the proxy process. This module is isolated in the dependency graph — it operates as a standalone server entry point rather than being imported by other in-repo modules.

## `marketplace api testing / secrets management integration`

Modules participating in the 'marketplace api testing / secrets management integration' domain.

**Modules in this context:**

- `bruno-collection/Marketplace API`

**Capabilities (1):**

- **Marketplace API** — Provides a Bruno/Postman collection artifact for manually testing the Marketplace API, specifically a GraphQL `fetchSecretDetails` query that retrieves AWS Secrets Manager secret details for a given contribution ID via MCP. This module is isolated in the codebase graph and serves as standalone API testing and documentation tooling rather than runtime code.

## `mcp (model context protocol) server prototyping / developer journey tooling`

Modules participating in the 'mcp (model context protocol) server prototyping / developer journey tooling' domain.

**Modules in this context:**

- `spikes/HUB-002`

**Capabilities (1):**

- **HUB-002** — Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server. It provides the Docker-based scaffolding (compose file, dockerignore) and documentation needed to run and validate a minimal MCP server alongside a client, demonstrating core journey functionality in an isolated development environment. This module is isolated with no fan-in or fan-out to other modules in the codebase.

## `mcp journey workflow orchestration — spike/prototype testing`

Modules participating in the 'mcp journey workflow orchestration — spike/prototype testing' domain.

**Modules in this context:**

- `spikes/HUB-002/tests`

**Capabilities (1):**

- **tests** — Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Protocol) server implementation of journey workflows. Covers end-to-end journey compile/run/status flows, tool latency measurements, session lifecycle (persistence, concurrency, isolation), error handling, basic server connectivity checks, and a comparative latency benchmark between MCP and REST APIs with statistical analysis (min/max/avg/median/stdev/p95/p99).

## `multi-region data residency and tenant compliance architecture`

Modules participating in the 'multi-region data residency and tenant compliance architecture' domain.

**Modules in this context:**

- `spikes/SHARED-001`

**Capabilities (1):**

- **SHARED-001** — Serves as a self-contained spike project (SHARED-001) exploring multi-region data residency patterns for tenant data compliance. It bundles environment configuration loading (`config.py`), dependency specifications, documentation, and a top-level test orchestrator (`run_all_tests.py`) that composes and executes the spike's test suites from the `tests` module, producing a consolidated pass/fail report.

## `multi-region data residency and tenant routing (compliance/geo-partitioning)`

Modules participating in the 'multi-region data residency and tenant routing (compliance/geo-partitioning)' domain.

**Modules in this context:**

- `spikes/SHARED-001/tests`

**Capabilities (1):**

- **tests** — Contains the test suite for the SHARED-001 spike, validating multi-region tenant data handling across four concerns: region routing (`test_region_routing`), data residency enforcement (`test_data_residency`), global tenant metadata management (`test_global_metadata`), and full end-to-end integration flows (`test_end_to_end`). The module is isolated in the dependency graph, exercising sibling spike modules (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) via runtime sys.path manipulation rather than package imports.

## `multi-region multi-tenant data storage / data residency`

Modules participating in the 'multi-region multi-tenant data storage / data residency' domain.

**Modules in this context:**

- `spikes/SHARED-001/regions`

**Capabilities (1):**

- **regions** — Provides region-specific mock data stores for multi-tenant data management across geographic regions (EU, US, AP), along with a factory function to instantiate the appropriate region store based on a region identifier. This module is isolated in the dependency graph and appears to be a self-contained spike exploring region-based data partitioning.

## `multi-region tenant data residency and access control (data sovereignty / regional isolation)`

Modules participating in the 'multi-region tenant data residency and access control (data sovereignty / regional isolation)' domain.

**Modules in this context:**

- `spikes/SHARED-001/api`

**Capabilities (1):**

- **api** — Exposes a FastAPI HTTP service that provides multi-region, tenant-scoped data access. It composes internal components — `router.region_router` for region routing, `regions.region_factory` for regional data backends, `enforcement.region_enforcement` for cross-region access policy checks, and `metadata.global_metadata` for tenant metadata — into REST endpoints (tenant data, metadata, regional listings, and cross-region access testing), while pulling settings from the `config` module.

## `multi-tenant / multi-region metadata management`

Modules participating in the 'multi-tenant / multi-region metadata management' domain.

**Modules in this context:**

- `spikes/SHARED-001/metadata`

**Capabilities (1):**

- **metadata** — Provides a global metadata store for tenant configuration data, mapping tenants to their regions and holding configuration details in an in-memory structure. It sources configuration primitives from the `config` module and exposes them for use across regions in the SHARED-001 spike.

## `multi-tenant ai agent platform provisioning / environment seeding (uat)`

Modules participating in the 'multi-tenant ai agent platform provisioning / environment seeding (uat)' domain.

**Modules in this context:**

- `migrations/seed_data/uat01`

**Capabilities (1):**

- **uat01** — Provides seed data for the UAT01 tenant environment, defining the initial agent roster (orchestrator plus specialized SAP, Salesforce, and ServiceNow agents with their capabilities, endpoints, auth, and metadata) and tenant-level configuration (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior settings). Consumed by migration/seeding tooling to bootstrap the UAT01 tenant; this module is isolated in the code graph and holds only static JSON configuration.

## `multi-tenant ai/llm integration hub configuration and agent marketplace`

Modules participating in the 'multi-tenant ai/llm integration hub configuration and agent marketplace' domain.

**Modules in this context:**

- `config`

**Capabilities (1):**

- **config** — Central repository of static JSON configuration files and sample data used across the platform, including LLM model parameter compatibility rules (`model_config.json`), context builder retrieval strategies (`context_builder_config.json`), marketplace agent asset templates (`example_marketplace_agents.json`), and sample tenant/agent registry data (`sample_tenant_configs.json`, `sample_agents.json`). Consumed by the `litellm_service` tests and multiple SHARED-001/HUB-006 spike modules (api, enforcement, metadata, router, shim) that read these files to bootstrap tenant configs, agent registries, and model routing/compatibility behavior.

## `multi-tenant configuration management / tenant onboarding infrastructure`

Modules participating in the 'multi-tenant configuration management / tenant onboarding infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/tenantconfig`

**Capabilities (1):**

- **Provides tenant configuration persistence and retrieval for the integration hub** — Provides tenant configuration persistence and retrieval for the integration hub. Defines an abstract `DatabaseAdapter` interface with concrete implementations for AWS RDS PostgreSQL (via SQLAlchemy ORM) and a file-based mock adapter for testing/development. Includes SQLAlchemy schema definitions (`TenantConfigTable`, `AgentRegistryTable`), session/connection management, and a factory function that selects the appropriate adapter based on environment configuration. The module is currently isolated in the dependency graph, suggesting it is a self-contained infrastructure layer intended to be consumed by higher-level services for multi-tenant configuration management.

## `multi-tenant data residency / regional access control`

Modules participating in the 'multi-tenant data residency / regional access control' domain.

**Modules in this context:**

- `spikes/SHARED-001/enforcement`

**Capabilities (1):**

- **enforcement** — Enforces data residency and cross-region access rules for tenants, providing validation logic to determine whether a tenant is permitted to access data from a given region and to block unauthorized cross-region access attempts. It depends on `config` (for region configuration) and the `router.region_router` module to resolve tenant-to-region assignments.

## `multi-tenant geographic request routing / data residency`

Modules participating in the 'multi-tenant geographic request routing / data residency' domain.

**Modules in this context:**

- `spikes/SHARED-001/router`

**Capabilities (1):**

- **router** — Provides region-based request routing for a multi-tenant, geographically-distributed system. It maintains and queries tenant-to-region mappings so incoming tenant requests can be dispatched to the correct geographic region, using tenant configuration data sourced from the `config` module.

## `multi-tenant memory/state storage microservice`

Modules participating in the 'multi-tenant memory/state storage microservice' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/memory`

**Capabilities (1):**

- **memory** — Provides a standalone FastAPI-based memory service, containerized via Docker and served through uvicorn on port 8081, that accepts and stores tenant-scoped actions and payloads in an in-memory database via a REST API. The module is isolated with no intra-repo dependencies, functioning as a self-contained microservice.

## `multi-tenant workflow orchestration infrastructure (temporal on kubernetes)`

Modules participating in the 'multi-tenant workflow orchestration infrastructure (temporal on kubernetes)' domain.

**Modules in this context:**

- `spikes/HUB-001/k8s`

**Capabilities (1):**

- **k8s** — Provides Kubernetes deployment manifests for the HUB-001 spike, defining per-tenant Temporal worker Deployments across three namespaces (acme, contoso, default) with resource limits, health checks, and environment configuration to validate multi-tenant workflow execution. This module is isolated in the dependency graph and is consumed directly by cluster tooling (kubectl/CI) rather than by other code modules.

## `request/observability header validation for an execution service api`

Modules participating in the 'request/observability header validation for an execution service api' domain.

**Modules in this context:**

- `src/execution_service/utils`

**Capabilities (1):**

- **utils** — Provides shared utility helpers for the `execution_service`, currently focused on validating HTTP tracing and transaction-related headers (trace-id, transaction-id, product-caller) for incoming FastAPI requests. The module is isolated in the dependency graph, exposing helpers that callers within the service can import ad hoc rather than being wired into a broader import chain.

## `security / authentication and threat mediation layer for an integration hub`

Modules participating in the 'security / authentication and threat mediation layer for an integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/shim`

**Capabilities (1):**

- **shim** — Provides a security shim layer that mediates between external requests and backend connectors within the HUB-006 spike. It performs pre-flight threat validation (SQL injection, XSS, path traversal, rate limiting, behavioral anomalies via `ThreatValidator`), dispatches authentication strategies (OAuth password/JWT, API key) via `AuthStrategyHandler`, applies configurable PII/sensitive data filtering to responses through `ConfigurableResponseFilter`, and emits audit events at security boundaries. It composes configuration from the `config` module to drive filtering and auth strategy selection.

## `security, compliance, and integration testing for an enterprise saas connector hub (salesforce/servicenow/zendesk)`

Modules participating in the 'security, compliance, and integration testing for an enterprise saas connector hub (salesforce/servicenow/zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006/tests`

**Capabilities (1):**

- **tests** — Provides the unittest-based test suite for the HUB-006 security/compliance spike, exercising token exchange, OPA policy enforcement, PII filtering, audit trail completeness, data residency rules, threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection), and connector integrations for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The graph block indicates this module is isolated in the inter-module dependency graph, meaning it is not imported by other modules and consumes the spike's internal components (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) directly as a top-level test harness.

## `service dependency/environment configuration for a shared spike prototype`

Modules participating in the 'service dependency/environment configuration for a shared spike prototype' domain.

**Modules in this context:**

- `spikes/SHARED-002/services`

**Capabilities (1):**

- **services** — Declares the Python runtime dependencies for the SHARED-002 spike's services module, pinning versions for the FastAPI web framework stack (FastAPI, Uvicorn), the HTTPX HTTP client, and Pydantic for data validation. This module appears isolated in the dependency graph, serving as an environment/configuration artifact rather than importable code.

## `spike/prototype output artifacts for a hub feature (hub-003), likely involving branching workflows and human-in-the-loop processes`

Modules participating in the 'spike/prototype output artifacts for a hub feature (hub-003), likely involving branching workflows and human-in-the-loop processes' domain.

**Modules in this context:**

- `spikes/HUB-003/compiled_outputs`

**Capabilities (1):**

- **compiled_outputs** — Holds compiled JSON output artifacts for the HUB-003 spike, including general compiled results (`compiled.json`), branching-flow output (`branching_compiled.json`), and human-in-the-loop workflow output (`compiled_hitl.json`). This module is isolated in the dependency graph — it contains no code and is consumed neither by nor from other modules; it serves purely as a storage location for spike experiment output data.

## `test fixtures for llm-based transcript/conversation processing`

Modules participating in the 'test fixtures for llm-based transcript/conversation processing' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

**Capabilities (1):**

- **data** — Provides static test fixture data (sample transcripts) used by the litellm_service test suite. Contains a Q1 planning meeting transcript (`sample_transcript.txt`) and a customer service PIN-change dialogue (`testdata1.txt`) that serve as realistic input for exercising transcript processing, summarization, or conversation analysis functionality in the LiteLLM service. This module is isolated with no code dependencies and is consumed only by test files reading these fixtures from disk.

## `test fixtures for workflow orchestration and agent-matching`

Modules participating in the 'test fixtures for workflow orchestration and agent-matching' domain.

**Modules in this context:**

- `tests/data`

**Capabilities (1):**

- **data** — Holds static JSON fixtures used by the test suite to simulate various workflow and agent-matching scenarios, including journey creation payloads, collect-to-cash phases, proposal development workflows, negative/medical-device workflows, mainframe modernization prompt-builder configs, and hybrid LLM agent matching results. The module is isolated in the dependency graph and serves purely as test data assets consumed by test files at runtime.

## `uncategorised`

Modules grouped by inferred domain hint.

**Modules in this context:**

- `skills/subskills`
- `src/reinvention_ai_integration_hub/services`

**Capabilities (2):**

- **(no responsibility returned)** — (no responsibility returned)
- **subskills** — This module is the subskill catalog for Ask Mode's dynamic skill-composition system. It contains a large library of markdown skill specifications (one file per subskill) covering readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), writers (email, memo, report, summary, proposal, meeting notes, press release, presentation, job description), analyzers (contract, financial, spreadsheet, feedback, survey, meeting, policy, resume, RFP, competitor, financial statement), researchers (company, competitor, market, news, person, regulation, topic), advisors (architecture, buy-vs-build, capability, methodology, prioritization, risk, vendor, rollout), transformers (format, jargon, length, style, language), planners (project, meeting, event, onboarding, travel, rollout), auditors (bias, PII, compliance, citation, claim), communicators (announcement, crisis, stakeholder, status), and domain-specific specs (KYC, healthcare claim, clinical trial, insurance underwriting, legal discovery, tax, audit workpaper, CRM/ticket/email/document/update posting). Alongside these specs, `_config.json`, `_classifier_prompt.md`, and `README.md` define the discovery, fast-path trigger matching, and LLM classifier fallback used to dynamically compose the appropriate subskill onto the base Ask Mode skill at runtime.

## `workflow execution planning and event observability`

Modules participating in the 'workflow execution planning and event observability' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/schemas`

**Capabilities (1):**

- **schemas** — Defines and centralizes Pydantic schema models used for data validation and serialization across the backend application. It provides two schema families: execution plan structures (`Plan`, `Step`, `PlanMetadata`) in a Kafka-ready format, and observability event structures (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) with factory methods for lifecycle events (started, completed, failed). The package `__init__` re-exports these to offer a single import surface. The graph indicates this module is currently isolated with no tracked internal collaborators.

## `workflow orchestration / customer journey execution (temporal-driven backend spike)`

Modules participating in the 'workflow orchestration / customer journey execution (temporal-driven backend spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend`

**Capabilities (1):**

- **backend** — Backend container and operational entrypoints for a Temporal-based journey execution system. Defines the Docker image (Python 3.12-slim with Temporal SDK and Confluent Kafka/Avro clients) and provides CLI scripts to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`) and to inspect running workflows and task queues on the Temporal server (`check_workflows.py`). This directory appears to be an isolated spike/prototype module with no tracked inter-module dependencies.

## `workflow orchestration / distributed system reliability testing (temporal-based data processing hub)`

Modules participating in the 'workflow orchestration / distributed system reliability testing (temporal-based data processing hub)' domain.

**Modules in this context:**

- `spikes/HUB-001/tests`

**Capabilities (1):**

- **tests** — Integration test suite for the HUB-001 spike, validating Temporal workflow behavior across three concerns: end-to-end plan execution from templates, resilience to worker pod (Docker container) failures with correct recovery, and multi-tenant isolation via separate task queues. Tests exercise the `app.services.temporal_client` and related workflow services, orchestrating Docker container lifecycle to simulate real failure scenarios. This module is isolated in the dependency graph and has no internal consumers.

## `workflow orchestration / durable execution for journey planning and execution`

Modules participating in the 'workflow orchestration / durable execution for journey planning and execution' domain.

**Modules in this context:**

- `src/execution_service/core`

**Capabilities (1):**

- **core** — Provides the core Temporal-based orchestration layer for the Execution Service, hosting the `JourneyStoreWorkflow` (a durable workflow tracking journey lifecycle from planning through approval to execution and step results), a client facade (`ExecutionServiceTemporalClient`) for managing journey and execution workflows including lifecycle and control operations, and a worker manager (`ExecutionServiceWorker`) that runs sandboxed workers across journey store and per-tenant execution task queues. Uses lazy loading in `__init__.py` to keep the Temporal workflow sandbox deterministic and minimal.

## `workflow orchestration / journey execution engine (hub-003 spike) with human-in-the-loop support built on temporal`

Modules participating in the 'workflow orchestration / journey execution engine (hub-003 spike) with human-in-the-loop support built on temporal' domain.

**Modules in this context:**

- `spikes/HUB-003/temporal_executor`

**Capabilities (1):**

- **temporal_executor** — This module implements a Temporal-based workflow executor for running compiled journey manifests as distributed workflows. It provides a `JourneyWorkflow` that recursively processes journey steps (tasks, loops, human approvals) via Temporal activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`), a `JourneyExecutor` client for starting workflows and workers against a Temporal server, configuration management via `TemporalConfig`, and CLI entry points (`run_executor.py`, `example_usage.py`) for launching workers or executing journeys from JSON manifest files. It also documents human-in-the-loop (HITL) approval signaling via Temporal's Web UI/CLI. Although it references a `compiler.compiler` module in example usage to produce manifests, the graph shows it is isolated (a standalone spike prototype).

## `workflow orchestration / temporal-based workflow execution context retrieval for ai integration`

Modules participating in the 'workflow orchestration / temporal-based workflow execution context retrieval for ai integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/workflow_context_source`

**Capabilities (1):**

- **workflow_context_source** — Defines an abstraction layer for fetching workflow execution context data used in Workflow Ask Mode. It provides an abstract `WorkflowContextSource` interface, a factory function to instantiate concrete sources by string type, and a Temporal-backed implementation that adapts the execution service client to the interface. The module is currently isolated in the dependency graph, indicating it is either a standalone utility or not yet wired into consumers.

## `workflow orchestration and execution (temporal-based) for ai/agent journey and plan execution, with observability event streaming`

Modules participating in the 'workflow orchestration and execution (temporal-based) for ai/agent journey and plan execution, with observability event streaming' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/services`

**Capabilities (1):**

- **services** — Provides the service layer for the HUB-001 backend spike, primarily implementing Temporal-based workflow orchestration for two distinct use cases: multi-step plan execution (via `PlanExecutionWorkflow` and related activities) and journey execution (via `JourneyWorkflow` handling task, human-approval, and loop step types). It includes Temporal client and worker infrastructure for connecting to the Temporal server, registering workflows/activities, and dispatching per-tenant task queues. Additionally, it provides mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for simulating external service integrations and a manifest event emitter that publishes observability events to Kafka (with logging fallback) via Temporal activity adapters. The module appears self-contained within this spike (isolated in the dependency graph).

## `workflow orchestration infrastructure / multi-tenant temporal cluster spike`

Modules participating in the 'workflow orchestration infrastructure / multi-tenant temporal cluster spike' domain.

**Modules in this context:**

- `spikes/HUB-001`

**Capabilities (1):**

- **HUB-001** — Provides the HUB-001 spike environment for validating Temporal Cluster Deployment & Multi-Tenancy. It bundles a local Docker Compose stack (Temporal server, UI, PostgreSQL, and per-tenant workers) alongside a PowerShell script to register tenant namespaces, plus README and verification documentation that record acceptance-criteria evidence. This module is isolated (no code-graph fan-in/out) and functions as a standalone research/proof-of-concept artifact rather than a runtime dependency of other modules.

## `workflow/journey execution and orchestration api testing`

Modules participating in the 'workflow/journey execution and orchestration api testing' domain.

**Modules in this context:**

- `bruno-collection/Execution Service`

**Capabilities (1):**

- **Execution Service** — Provides a Bruno API testing collection for the Execution Service, defining HTTP request configurations to manage the full lifecycle of journey executions — creating, updating, approving plans, streaming execution events (full journey, single phase, single step) via Server-Sent Events, sending input signals, querying journey/step state and payloads, cancelling journeys, and health checking. This module is isolated (no fan-in/fan-out in the graph) and serves as a standalone API client/testing artifact for exercising the Execution Service's REST endpoints.

## `workflow/journey execution orchestration (temporal-backed)`

Modules participating in the 'workflow/journey execution orchestration (temporal-backed)' domain.

**Modules in this context:**

- `src/execution_service/services`

**Capabilities (1):**

- **services** — Provides a service layer for journey lifecycle management, exposing operations to create, update, cancel, and rerun journeys, as well as query journey/execution state and step results. Delegates the actual orchestration to a Temporal workflow client from `execution_service.core.temporal_client`. Currently isolated in the module dependency graph (no fan-in/fan-out recorded), suggesting it is either a newly introduced service layer or consumed via runtime wiring not captured statically.

## `workflow/journey execution orchestration api layer`

Modules participating in the 'workflow/journey execution orchestration api layer' domain.

**Modules in this context:**

- `src/execution_service/routers`

**Capabilities (1):**

- **routers** — Defines the HTTP/SSE API surface of the Execution Service via FastAPI routers, exposing endpoints for the full journey lifecycle: creation and state management (`journeys.py`), execution with streaming (`execute.py`, `stream.py`), input/approval signaling (`input.py`), planning state transitions (`planning.py`), step result retrieval and mutation (`steps.py`), workflow context aggregation for Ask Mode Q&A (`context.py`), and health checks (`health.py`). Routers validate incoming requests, enforce auth via token claims, delegate persistence to `JourneyStoreService`, and coordinate Temporal workflow execution through the execution client, streaming formatted events back to clients as SSE.

## `workflow/journey execution orchestration service (temporal-based)`

Modules participating in the 'workflow/journey execution orchestration service (temporal-based)' domain.

**Modules in this context:**

- `src/execution_service`

**Capabilities (1):**

- **Bootstraps and exposes the execution service as a FastAPI application** — Bootstraps and exposes the execution service as a FastAPI application. Initializes the shared Temporal SDK client and worker, wires up the journey store service, and aggregates all API routers (health, journeys, steps, execute, stream, input, planning, context) that expose the service's HTTP surface. Provides lifecycle hooks for startup and shutdown of the execution service infrastructure. This module is currently isolated in the dependency graph, indicating it functions as a standalone service entry point.

## `workflow/journey execution service api contracts`

Modules participating in the 'workflow/journey execution service api contracts' domain.

**Modules in this context:**

- `src/execution_service/models`

**Capabilities (1):**

- **models** — Defines the Pydantic request and response schemas that constitute the wire-level API contract for the execution service. Covers journey lifecycle operations (create, update, execute, cancel), human-in-the-loop input submission, journey state/payload retrieval, and step output updates/results. This module is isolated in the dependency graph, serving as a standalone schema layer intended to be consumed by API route handlers.

## `workflow/journey orchestration (ci/cd pipeline manifests)`

Modules participating in the 'workflow/journey orchestration (ci/cd pipeline manifests)' domain.

**Modules in this context:**

- `spikes/HUB-003/manifests`

**Capabilities (1):**

- **manifests** — Provides example JSON journey manifests for the HUB-003 spike, illustrating four canonical workflow topologies: linear pipelines (`linear_example.json`), conditional branching (`branching_example.json`), human-in-the-loop approvals (`hitl_example.json`), and retry/looping constructs (`looping_example.json`). These manifests serve as reference fixtures or specification samples for a journey/workflow orchestration engine, defining step sequences, error handling, timeouts, artifacts, and control-flow patterns. As an isolated module with no code dependencies, it acts purely as declarative test/demo data.

## `workflow/journey orchestration schema definitions`

Modules participating in the 'workflow/journey orchestration schema definitions' domain.

**Modules in this context:**

- `spikes/HUB-003/schemas`

**Capabilities (1):**

- **schemas** — Provides JSON Schema definitions for validating journey configuration files in the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining the core journey structure — id, name, version, type, steps with task/condition/loop/human semantics — plus four specialized schemas that extend the base for specific journey topologies: `linear` (task-only sequential), `branching` (conditional, no loops), `looping` (iterative with loop configs), and `hitl` (human-in-the-loop with role and approvalType). This module is isolated in the dependency graph and serves purely as a declarative validation contract for journey definitions.

## `workflow/journey orchestration — manifest compilation and validation pipeline`

Modules participating in the 'workflow/journey orchestration — manifest compilation and validation pipeline' domain.

**Modules in this context:**

- `spikes/HUB-003/compiler`

**Capabilities (1):**

- **compiler** — Implements a self-contained journey manifest compilation toolchain for the HUB-003 spike. Loads JSON journey manifests from disk, detects their type and validates them against JSON schemas, then performs semantic checks (unique step IDs, reference integrity, entry-step determination, loop and human-approval constraints, reachability) to produce a normalized `CompiledJourney` graph with explicit edges. Exposes this functionality through a `cli` entry point for validating or compiling manifests from the command line. The module is isolated with no inter-module dependencies in the graph.

## `workflow/plan template generation for data processing pipelines`

Modules participating in the 'workflow/plan template generation for data processing pipelines' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/templates`

**Capabilities (1):**

- **templates** — Provides predefined plan structure templates for generating standardized workflow definitions. Currently exposes ETL-style data processing plan templates with sequential steps (initialization, loading, transformation, validation, saving). This module is isolated in the dependency graph, suggesting it is a self-contained utility not yet wired into other backend components.
