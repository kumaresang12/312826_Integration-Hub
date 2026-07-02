# Multi-tenant AI/LLM agent orchestration and workflow (journey) execution platform for enterprise automation (ITSM, integration hub) Documentation — Bounded contexts

A bounded context is a self-consistent area of the domain — its own language, its own rules, its own model boundaries. Modules within a context speak the same dialect; modules across contexts may use the same word for different concepts (e.g. `Customer` in Billing vs Support). Sourced from the business-semantics agent's domain rollup; descriptions are LLM-derived against the modules it groups.

## `access control / policy enforcement for connector invocations in a data hub / integration platform`

Modules participating in the 'access control / policy enforcement for connector invocations in a data hub / integration platform' domain.

**Modules in this context:**

- `spikes/HUB-006/policy`

**Capabilities (1):**

- **policy** — Provides an OPA (Open Policy Agent) style policy engine for the HUB-006 spike, enforcing deny-by-default access control on connector invocations. It manages per-tenant allowlists and evaluates policy checks such as data residency verification before permitting operations. This module appears isolated within the spike and is exposed via the package's `__init__.py` for consumption by other spike components.

## `agent-to-agent (a2a) protocol interoperability and agent discovery/task delegation within an ai integration hub`

Modules participating in the 'agent-to-agent (a2a) protocol interoperability and agent discovery/task delegation within an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching/a2a`

**Capabilities (1):**

- **a2a** — This module implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` that builds and serves A2A-compliant Agent Cards via FastAPI endpoints and supports skill-based agent matching, (2) an `A2AClientAgent` that delegates tasks to remote agents by discovering matches, managing task lifecycle/state, and communicating over HTTP, and (3) an `A2ASDKAdapter` that bridges the project's internal A2A protocol models with the official `a2a-sdk` types for interoperability. The module appears isolated in the current graph, but internally it composes over `models.a2a_protocol`, `models.agent_registry`, and `services.agent_registry_service`.

## `agentic ai orchestration and tool integration (mcp/a2a protocols)`

Modules participating in the 'agentic ai orchestration and tool integration (mcp/a2a protocols)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/core`

**Capabilities (1):**

- **core** — Provides the core orchestration and execution engine for the Reinvention AI Integration Hub, coordinating agentic workflows that combine LLM reasoning (via LiteLLM) with MCP (Model Context Protocol) tool execution and A2A (Agent-to-Agent) protocol calls. It houses the `AgenticOrchestrator` decision loop, the `MCPConnector` for LiteLLM/MCP integration with tool discovery and streaming chat completions, the `MCPExecutor` for tenant-scoped tool invocation, the `ToolCallHandler` for approval workflows, and supporting infrastructure for multi-phase planning (`PlanningOrchestrator`, `PlanValidator`, `WorkflowStateMachine`) and skill loading (`SkillsLoader`). This module is isolated in the current dependency graph, exposing its primary components through the package's `__init__` for consumption by higher-level API/service layers.

## `ai agent integration hub / multi-tenant workflow orchestration persistence`

Modules participating in the 'ai agent integration hub / multi-tenant workflow orchestration persistence' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/repositories`

**Capabilities (1):**

- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence of agent registrations, tenant configurations, and workflow entities. Supports both mock/JSON-file storage and production database backends (PostgreSQL via direct queries and SQLAlchemy ORM), and defines a `WorkflowRepository` protocol to decouple storage implementations from callers. This module is currently isolated in the dependency graph but is intended to be consumed by service and orchestration layers needing CRUD on agents, tenants, and workflows.

## `ai agent orchestration / journey (workflow) builder api testing`

Modules participating in the 'ai agent orchestration / journey (workflow) builder api testing' domain.

**Modules in this context:**

- `bruno-collection/jounery builder service`

**Capabilities (1):**

- **jounery builder service** — This module is a Bruno API test collection for the Journey Builder service, providing pre-configured HTTP request definitions that exercise the service's endpoints. It covers agent lifecycle management (register standard/marketplace agents, get, list, update status, delete), model discovery, health checks, chat completions in both streaming and non-streaming modes, and workflow execution via streaming. It functions as an API contract/testing artifact rather than runtime code, and per the graph is isolated from other modules in the repository.

## `ai agent orchestration and streaming response infrastructure for a journey-building integration hub`

Modules participating in the 'ai agent orchestration and streaming response infrastructure for a journey-building integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/helpers`

**Capabilities (1):**

- **helpers** — Provides shared helper utilities for the reinvention_ai_integration_hub, centered on streaming response construction and event lifecycle management. It builds Server-Sent Event (SSE) streams from LLM outputs via `StreamResponseBuilder`, enriches them with structured metadata (`MetadataBuilder`) and journey/step lifecycle events (`EventBuilder`, `EventMapper`), and tracks conversational context through `JourneyContextTracker`. It also loads Claude Agent Skills with hot-reloading (`ClaudeSkillLoader`) and includes a standalone database utility (`MarketplaceInfoPopulator`) for populating agent marketplace metadata. The package exposes `stream_response_builder` as its primary public surface.

## `ai agent orchestration and workflow routing`

Modules participating in the 'ai agent orchestration and workflow routing' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching`

**Capabilities (1):**

- **agent_matching** — Provides agent-to-workflow-step matching strategies for orchestrating multi-agent workflows. It defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and offers two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based matching per step, and `SingleShotAgentMatcher`, which uses a single LLM call to infer skills and rank agents across all workflow steps simultaneously. Both matchers integrate with the agent registry, tenant configuration, MCP connectors, and chat completion services to select and rank suitable agents, with fallback logic for robustness.

## `ai agent workflow orchestration and execution (multi-agent journey/plan runtime with hitl)`

Modules participating in the 'ai agent workflow orchestration and execution (multi-agent journey/plan runtime with hitl)' domain.

**Modules in this context:**

- `src/execution_service/executor`

**Capabilities (1):**

- **executor** — This module implements the Journey Executor subsystem responsible for taking agent-matched plans and executing them end-to-end. It normalizes heterogeneous plan payloads into ordered steps (`PlanNormalizer`), orchestrates the full execution lifecycle including SSE event streaming and HITL response handling (`ExecutionOrchestrator`), sequentially runs each step by resolving agents/tools through a 3-tier cascade of MCP tools, registered agents, and LLM fallback (`StepExecutor`), and performs the actual agent invocation over multiple protocols — MCP, A2A, and direct HTTP — with tool-chain orchestration and LLM-driven payload construction (`Activity`/`ExecuteStepActivity`). Supporting concerns include authentication token management for agents and marketplace calls (`AgentAuthProvider`, `marketplace_auth`, `caller_token_store`), human-in-the-loop scenario detection (`HITLDetector`), MCP tool matching (`MCPToolMatcher`, `DynamicMCPToolMatcher`), presigned URL fetching, and SSE event formatting. The package is marked isolated in the graph and exposes its API lazily via `__init__.py` to remain safe inside Temporal workflow sandboxes.

## `ai integration hub / journey builder — orchestration platform for chat completions and workflow execution (temporal-based) in an itsm / enterprise automation domain`

Modules participating in the 'ai integration hub / journey builder — orchestration platform for chat completions and workflow execution (temporal-based) in an itsm / enterprise automation domain' domain.

**Modules in this context:**

- `.`

**Capabilities (1):**

- **.** — Root project directory for the Reinvention AI Integration Hub / Journey Builder API. It holds top-level configuration (`pyproject.toml`, `requirements.txt`, `alembic.ini`, `.env.example`, `project.json`), container and orchestration definitions (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), API contract documentation (`openapi.yaml`, `README.md`), a manual chat testing harness (`test-chat.html`), and the two Python entry-point scripts `start_server.py` and `start_execution_service.py` which bootstrap the main FastAPI app and the Temporal-backed execution service respectively (validating Temporal reachability, loading `.env`, configuring CORS, and launching uvicorn). Together these files define how the application is packaged, configured, migrated (via Alembic), containerized, and started in local/dev/prod environments.

## `ai workflow orchestration / mcp tool routing for integration hub`

Modules participating in the 'ai workflow orchestration / mcp tool routing for integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/executor`

**Capabilities (1):**

- **executor** — Provides tool-matching logic that maps workflow steps to appropriate MCP (Model Context Protocol) tools. Exposes a domain-specific `MCPToolMatcher` for market-research workflows and a generic `DynamicMCPToolMatcher` that performs LLM-based semantic matching with lexical fallback to dynamically route arbitrary workflow steps to available MCP tools. The module uses lazy loading via `__init__.py` to defer imports until needed. It appears isolated in the dependency graph, suggesting it is either a leaf utility or accessed via dynamic/runtime resolution rather than static imports.

## `ai/llm integration and orchestration platform (multi-tenant ai service hub)`

Modules participating in the 'ai/llm integration and orchestration platform (multi-tenant ai service hub)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub`

**Capabilities (1):**

- **reinvention_ai_integration_hub** — Serves as the top-level FastAPI application package for the AI Integration Hub, wiring together HTTP routers (chat, evaluation, health, models, agents), backing services (execution service, agent registry, Redis LLM cache), tenant database configuration and Alembic migrations, and orchestrating startup/shutdown lifecycle events for the web server. The package initializer is currently empty; `app.py` is the actual composition root.

## `ai/llm integration platform api layer (multi-tenant chat, agent registry, and model orchestration)`

Modules participating in the 'ai/llm integration platform api layer (multi-tenant chat, agent registry, and model orchestration)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/routers`

**Capabilities (1):**

- **routers** — This module defines the FastAPI routing layer for the reinvention AI integration hub, exposing HTTP endpoints for the application's core capabilities. It aggregates routers for chat completions (with Redis semantic caching and streaming support), agent registry CRUD operations, evaluation result retrieval, model listing (with tenant allowlist and LiteLLM proxy fallback), and service health/metadata checks. Handlers delegate business logic to service and repository layers while enforcing tenant-scoped authentication via the `auth` dependency.

## `ai/llm integration platform — multi-tenant orchestration of agents, chat completions, workflows, and agent-to-agent protocol interoperability`

Modules participating in the 'ai/llm integration platform — multi-tenant orchestration of agents, chat completions, workflows, and agent-to-agent protocol interoperability' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/models`

**Capabilities (1):**

- **models** — This module defines the core Pydantic data models and enumerations for the Reinvention AI Integration Hub, providing schemas for tenant configuration, chat completion requests/responses, agent registry and lifecycle management, A2A (Agent-to-Agent) Protocol v1.0 communication, context building and retrieval from Enterprise Memory, workflow planning and execution, and evaluation results. It acts as the canonical schema layer shared across the application, exposing a curated subset (`TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, `AgentRegistry`, `A2AProtocol`) via its package `__init__` while making additional models available through direct submodule imports.

## `ai/llm integration test fixtures (meeting and call transcripts)`

Modules participating in the 'ai/llm integration test fixtures (meeting and call transcripts)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

**Capabilities (1):**

- **data** — Provides static test fixture data (sample transcripts) used by the LiteLLM service's test suite. Contains realistic textual inputs — a Q1 planning meeting transcript and a banking customer service call transcript — that back tests exercising transcript-processing behavior. This directory is isolated in the dependency graph and is consumed only via file reads by neighboring test code in the `litellm_service` test package.

## `ai/llm integration testing (multi-tenant llm proxy validation and performance benchmarking)`

Modules participating in the 'ai/llm integration testing (multi-tenant llm proxy validation and performance benchmarking)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test`

**Capabilities (1):**

- **test** — Provides an integration/performance test suite for the `litellm_service`, exercising the LiteLLM client via both SDK and proxy connectors. Tests cover transcript summarization across multiple models, tenant-based access restrictions in a multi-tenant setup, rate-limiting/throttling behavior, and comparative performance metrics (execution time, token usage, success rates). Relies on the sibling `config` module for tenant and model configuration and drives the `client.client` interface to validate end-to-end service behavior.

## `ai/llm integration testing artifacts`

Modules participating in the 'ai/llm integration testing artifacts' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/output`

**Capabilities (1):**

- **Stores JSON test output artifacts produced by the LiteLLM service test suite** — Stores JSON test output artifacts produced by the LiteLLM service test suite. These files serve as historical records of test runs, capturing results for SDK-vs-proxy connector comparisons, multi-model performance metrics, tenant-based model access restrictions, and rate-limiting/throttling validations. The module is isolated (no code dependencies) and functions purely as a results archive for test verification and regression analysis.

## `ai/llm prompt engineering for an ai integration hub`

Modules participating in the 'ai/llm prompt engineering for an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/prompts`

**Capabilities (1):**

- **prompts** — This module is intended to house prompt templates and prompt-related logic for the reinvention AI integration hub, organized by functional area: `agent_ranking`, `journey_synthesizer`, `skill_inference`, `summarization`, `ask_mode_intent`, and `evaluation_prompts`. The package `__init__.py` aggregates these submodules as the central access point for prompt definitions. Currently the submodules are placeholders with no implementations, and the module is isolated in the dependency graph with no fan-in or fan-out, suggesting it is reserved scaffolding for future prompt engineering work.

## `api gateway / journey orchestration microservice`

Modules participating in the 'api gateway / journey orchestration microservice' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/hub`

**Capabilities (1):**

- **hub** — Provides the Hub FastAPI service that acts as an API gateway/orchestrator for journey requests, forwarding them via HTTP to a downstream memory service. Packaged as a Docker container running uvicorn with hot-reload for development. This module is currently isolated in the dependency graph (no in-repo fan-in or fan-out), interacting with other services only over HTTP at runtime.

## `api gateway / policy-enforced connector governance`

Modules participating in the 'api gateway / policy-enforced connector governance' domain.

**Modules in this context:**

- `spikes/HUB-006/gateway`

**Capabilities (1):**

- **gateway** — Provides a governance gateway layer that mediates connector invocations by orchestrating OPA policy checks, authentication token exchange, response filtering, and audit trail recording. The `ConnectorGateway` composes services from sibling modules (`audit`, `policy`, `shim`, `connectors`) to enforce policy-driven access control around external connector calls.

## `api security / authentication gateway (auth mediation and threat validation for a connector hub)`

Modules participating in the 'api security / authentication gateway (auth mediation and threat validation for a connector hub)' domain.

**Modules in this context:**

- `spikes/HUB-006/shim`

**Capabilities (1):**

- **shim** — Provides a security shim layer for the HUB-006 spike that sits between clients and backend connectors, mediating authentication (OAuth, API keys, JWT via `AuthStrategyHandler`), filtering sensitive fields from responses (`ConfigurableResponseFilter`), and validating incoming requests against threats such as SQL/XSS injection, path traversal, rate abuse, and anomalies (`ThreatValidator`). It composes configuration from the `config` module and emits audit events plus retrieves secrets through `audit` and `vault` collaborators to enforce defense-in-depth at the security boundary.

## `authorization / policy enforcement (dev environment configuration)`

Modules participating in the 'authorization / policy enforcement (dev environment configuration)' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs/opa`

**Capabilities (1):**

- **opa** — Provides an Open Policy Agent (OPA) configuration for local development, defining a permissive Rego policy that unconditionally allows all requests. This module isolates authorization policy configuration from application code so OPA can enforce access decisions externally, with the current policy intentionally bypassing checks for dev environments.

## `backend application configuration / infrastructure`

Modules participating in the 'backend application configuration / infrastructure' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/core`

**Capabilities (1):**

- **core** — Provides the core configuration package for the backend application, centralizing environment-driven settings (service URLs for ART/GenWizard/SynOps MCPs and Kafka connection parameters) via a `Settings` class. Currently isolated in the dependency graph with no known internal consumers or dependencies.

## `ci/cd automation and deployment orchestration for the integration hub`

Modules participating in the 'ci/cd automation and deployment orchestration for the integration hub' domain.

**Modules in this context:**

- `.github/workflows`

**Capabilities (1):**

- **workflows** — Defines the GitHub Actions CI/CD workflow for the Integration Hub application by delegating to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the `Accenture-NEU/312826_ci-cd` repository, which handles building, testing, and deploying the app to AWS ECR and EKS. This module is isolated in the code dependency graph as it consists solely of workflow configuration rather than importable code.

## `compiler/schema validation spike (proof-of-concept research)`

Modules participating in the 'compiler/schema validation spike (proof-of-concept research)' domain.

**Modules in this context:**

- `spikes/HUB-003`

**Capabilities (1):**

- **HUB-003** — Contains the HUB-003 spike project — a proof-of-concept exploring compiler validation, compilation, and negative test scenarios. Provides project scaffolding (gitignore, README documenting POC results and acceptance criteria, `requirements.txt` pinning `jsonschema` and `pydantic`) and a top-level `run_tests.py` script that orchestrates the full test suite by invoking test modules from `tests` (validation, compilation, negative cases) and reporting aggregate pass/fail status.

## `compliance / audit logging for an integration hub`

Modules participating in the 'compliance / audit logging for an integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/audit`

**Capabilities (1):**

- **audit** — Provides a centralized audit logging capability for the HUB-006 spike, capturing and persisting compliance-relevant events (hub, gateway, policy, shim, connector, secret access, residency) at system integration boundaries. Exposes querying, reporting, and verification functions to support regulatory compliance. The module is self-contained (isolated in the dependency graph) and re-exports its service through the package initializer as the public entry point.

## `configuration management for a connector/integration hub`

Modules participating in the 'configuration management for a connector/integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/config`

**Capabilities (1):**

- **config** — Provides centralized configuration management for the HUB-006 spike, loading and querying JSON configuration files (connectors, filtering rules, authentication strategies, rate limits) from a directory. The package exposes `config_manager` via its `__init__.py` for consumers, though per the graph block it currently has no in-repo dependents or dependencies (isolated module).

## `database migration seed data for multi-tenant ai agent platform (demo environment)`

Modules participating in the 'database migration seed data for multi-tenant ai agent platform (demo environment)' domain.

**Modules in this context:**

- `migrations/seed_data/demo01`

**Capabilities (1):**

- **demo01** — Contains static seed data (JSON) for the `demo01` demo environment, used by database migrations to populate initial rows for agents and tenant configuration. `agents.json` defines a roster of agents (orchestrator, architect, and specialized agents) with their endpoints, capabilities, provider details, and runtime configuration for the `ih_agents` table, while `tenant_configs.json` supplies tenant-scoped settings for LiteLLM proxy integration, LLM caching, MCP server endpoints, and agent operational parameters. The module is isolated in the dependency graph — it exposes no code, only data assets consumed by migration tooling elsewhere.

## `database migration tooling / devops`

Modules participating in the 'database migration tooling / devops' domain.

**Modules in this context:**

- `scripts`

**Capabilities (1):**

- **scripts** — Provides operational scripts for the project; currently contains a single utility `check_migration_state.py` that validates whether the database's current Alembic migration revision matches the expected head revision, loading environment variables and using SQLAlchemy plus Alembic's config and script APIs to perform the comparison. The module is isolated in the dependency graph, indicating it is intended for standalone execution (e.g., CI checks or deployment gating) rather than being imported by other modules.

## `database migrations / environment seed data for a multi-tenant agent orchestration platform`

Modules participating in the 'database migrations / environment seed data for a multi-tenant agent orchestration platform' domain.

**Modules in this context:**

- `migrations/seed_data/dev01`

**Capabilities (1):**

- **dev01** — Provides static JSON seed data for initializing the dev01 development environment database. Contains agent configurations (orchestrator and specialized agents with capabilities, endpoints, skills, and runtime settings) and tenant configurations (LiteLLM proxy settings, LLM cache with semantic reranking, MCP server URLs, and agent behavior parameters). This module is a leaf data artifact consumed by migration/seeding tooling rather than by other code modules.

## `database schema management / infrastructure`

Modules participating in the 'database schema management / infrastructure' domain.

**Modules in this context:**

- `migrations`

**Capabilities (1):**

- **migrations** — Provides the Alembic database migration infrastructure for the project, including the environment bootstrap (`env.py`) that configures online/offline migration execution against the application's SQLAlchemy metadata, the Mako template used to scaffold new revision files, and README documentation describing the migration workflow. This module is isolated in the dependency graph — it is invoked via the Alembic CLI rather than imported by application code — and integrates with the app's database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

## `database schema migrations and configuration seeding for a multi-tenant integration hub / agent registry platform`

Modules participating in the 'database schema migrations and configuration seeding for a multi-tenant integration hub / agent registry platform' domain.

**Modules in this context:**

- `migrations/versions`

**Capabilities (1):**

- **versions** — Contains the Alembic migration revision scripts that define and evolve the Integration Hub database schema. The baseline migration (0001) creates the core `ih_tenant_configs` and `agent_registry` tables with their indexes, while 0002 seeds them from environment-specific JSON seed files (with env-var placeholder expansion). Subsequent revisions incrementally patch seeded rows: adjusting Redis URLs per environment, tuning semantic cache/rerank/embedding configuration (distance_threshold, debug_top_k, rerank_top_k, rerank model), updating agent input/output schemas and HTTP timeouts for `codebuilder-009`, `deployer-010`, and `reverseeng`, and pruning the `qwen` model from `allowed_models`. The module is isolated in the dependency graph (no fan-in/fan-out) — it is executed by the Alembic CLI rather than imported by application code.

## `demo/seed data for a multi-agent orchestration platform (tenant provisioning)`

Modules participating in the 'demo/seed data for a multi-agent orchestration platform (tenant provisioning)' domain.

**Modules in this context:**

- `migrations/seed_data/demo02`

**Capabilities (1):**

- **demo02** — Provides static JSON seed data for the 'demo02' demonstration environment, containing agent configurations (an orchestrator plus specialized research, data analysis, and content creation agents) and tenant-level settings (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior). This module is isolated in the dependency graph and is consumed at migration/seeding time to bootstrap a demo tenant with a preconfigured multi-agent setup.

## `developer documentation / architectural reference for an integration hub platform`

Modules participating in the 'developer documentation / architectural reference for an integration hub platform' domain.

**Modules in this context:**

- `docs`

**Capabilities (1):**

- **docs** — Provides human-readable documentation and architectural diagrams for the Integration Hub system, covering overall system architecture, request/plan orchestration flows, Marketplace agent authentication (including OBO token exchange), and QA handover procedures for features like Reverse Engineering documentation generation. This module is isolated in the dependency graph and serves as reference material for developers and QA rather than being imported by code.

## `developer tooling / contributor guidelines`

Modules participating in the 'developer tooling / contributor guidelines' domain.

**Modules in this context:**

- `.github/instructions`

**Capabilities (1):**

- **instructions** — Holds project-level coding instructions for contributors and AI assistants, specifying practices such as avoiding unsolicited documentation file creation and requiring clarification before making implementation assumptions. This module is isolated with no code dependencies and functions purely as a guidance document.

## `developer tooling / local environment orchestration`

Modules participating in the 'developer tooling / local environment orchestration' domain.

**Modules in this context:**

- `spikes/SHARED-002/scripts`

**Capabilities (1):**

- **scripts** — Provides cross-platform launcher scripts (PowerShell and Bash) that bootstrap the local development environment for the SHARED-002 spike by invoking `docker compose up --build -d` from the project root. The module is isolated in the dependency graph and serves purely as an operator-facing entry point for spinning up the Dockerized dev stack.

## `devops tenant provisioning / agent orchestration seed data`

Modules participating in the 'devops tenant provisioning / agent orchestration seed data' domain.

**Modules in this context:**

- `migrations/seed_data/devops11`

**Capabilities (1):**

- **devops11** — Provides static JSON seed data for the `devops11` tenant environment, supplying initial agent definitions (an orchestrator plus specialized agents with capabilities, endpoints, skills, and runtime settings) and tenant configuration (LiteLLM proxy settings, LLM cache, MCP server endpoints, agent behavior parameters). This module is isolated in the dependency graph and is consumed by database migration/seeding processes rather than imported as code.

## `durable workflow orchestration for ai agent journey execution (multi-tenant, hitl-aware)`

Modules participating in the 'durable workflow orchestration for ai agent journey execution (multi-tenant, hitl-aware)' domain.

**Modules in this context:**

- `src/execution_service/executor/temporal`

**Capabilities (1):**

- **temporal** — Implements the Temporal-based durable execution backend for journey workflows in the execution service. It provides workflow definitions (`JourneyExecutionWorkflow`, `PlanningWorkflow`) that orchestrate DAG-based parallel step execution with dependency resolution, concurrency throttling, human-in-the-loop (HITL) approval gates, and real-time SSE event streaming. The module includes a Temporal client wrapper (`ExecutorTemporalClient`) for starting workflows and sending signals/queries with tenant isolation, an embedded worker manager (`EmbeddedTemporalWorker`) that runs per-tenant task queues in-process, activities for resolving agents and executing steps, and helper components for DAG manipulation, error classification, HITL coordination, tool execution, and streaming adaptation. This module is currently isolated in the dependency graph but is designed to be consumed by higher-level execution service components that require durable, resumable workflow execution.

## `durable workflow orchestration for ai/agent journey execution (hub-003 spike)`

Modules participating in the 'durable workflow orchestration for ai/agent journey execution (hub-003 spike)' domain.

**Modules in this context:**

- `spikes/HUB-003/temporal_executor`

**Capabilities (1):**

- **temporal_executor** — Provides a Temporal-based durable execution runtime for compiled journey manifests. It defines the `JourneyWorkflow` that interprets manifest steps (tasks, human approvals, loops, branching edges with conditions) and delegates side-effectful work to activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`). Around this core it offers a `JourneyExecutor` client for submitting workflows and running workers, a `TemporalConfig` for server connection settings loaded from environment variables, and CLI/example entry points (`run_executor.py`, `example_usage.py`) that wire a compiled journey into a running Temporal cluster. Documentation files describe how to start the server/worker and how to approve HITL steps via signals. This module is isolated in the dependency graph (no fan-in/fan-out to other tracked modules), functioning as a standalone spike for journey execution on Temporal.

## `durable workflow orchestration for journey planning and execution (temporal-backed execution service)`

Modules participating in the 'durable workflow orchestration for journey planning and execution (temporal-backed execution service)' domain.

**Modules in this context:**

- `src/execution_service/core`

**Capabilities (1):**

- **core** — Provides the core Temporal-based orchestration primitives for the execution service, including the `JourneyStoreWorkflow` that durably stores journey state and lifecycle transitions, the `ExecutionServiceTemporalClient` which is the central façade for creating, querying, and controlling both journey-store and execution workflows, and the `ExecutionServiceWorker` which runs Temporal workers on the journey-store and per-tenant execution task queues. Together these define the namespace, task queue conventions (`EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`) and runtime plumbing that the rest of the execution service builds on.

## `enterprise integration / workflow orchestration`

Modules participating in the 'enterprise integration / workflow orchestration' domain.

**Modules in this context:**

- `spikes/HUB-006/hub`

**Capabilities (1):**

- **hub** — Provides the Integration Hub package, which orchestrates workflow execution by creating workflow runs, routing connector invocations through a gateway, and emitting audit events for lifecycle tracking. It serves as the top-level entry point that exposes the `IntegrationHub` orchestrator, coordinating between audit logging and gateway routing subsystems (referenced via internal `audit` and `gateway` imports). This module is currently isolated in the dependency graph and appears to be a self-contained spike implementation (HUB-006).

## `enterprise integration hub / connector platform (salesforce, servicenow, zendesk integrations)`

Modules participating in the 'enterprise integration hub / connector platform (salesforce, servicenow, zendesk integrations)' domain.

**Modules in this context:**

- `spikes/HUB-006`

**Capabilities (1):**

- **HUB-006** — Contains the HUB-006 spike—an exploratory Integration Hub prototype packaged for container-based deployment. It provides Docker/Docker Compose configuration, dependency manifests, environment templates, architectural diagrams (Mermaid sequence diagrams, drawio), and a top-level test runner (`run_tests.py`) that orchestrates connector test suites from the `tests` module (Salesforce, ServiceNow, Zendesk) and emits JSON audit output. The module serves as a self-contained proof-of-concept for validating third-party integration connectors with threat validation and PII filtering workflows.

## `enterprise saas integration / connector hub (crm, itsm, customer support) — likely for data governance or pii-handling proof-of-concept`

Modules participating in the 'enterprise saas integration / connector hub (crm, itsm, customer support) — likely for data governance or pii-handling proof-of-concept' domain.

**Modules in this context:**

- `spikes/HUB-006/connectors`

**Capabilities (1):**

- **connectors** — Provides a unified package of mock external service connectors (Salesforce, ServiceNow, Zendesk) for a HUB-006 spike/proof-of-concept. Each connector simulates third-party API interactions — CRM operations, ITSM incidents/change requests, and support tickets — with token/JWT-based authentication, audit logging, and intentionally embedded PII/sensitive test data. The `__init__.py` aggregates the three connectors into a single import surface. The module is currently isolated in the dependency graph, suggesting it is a self-contained spike not yet wired into broader systems.

## `enterprise transformation journey planning / ai assistant skill definitions for an integration hub`

Modules participating in the 'enterprise transformation journey planning / ai assistant skill definitions for an integration hub' domain.

**Modules in this context:**

- `skills`

**Capabilities (1):**

- **skills** — This module is a collection of Markdown skill specification documents that define the behavioral prompts, protocols, and execution contracts for an Integration Hub Journey Builder AI assistant. It covers multiple operating modes — direct Q&A (`ask_mode`), deterministic MCP-orchestrated journey planning (`journey_builder`, `ump_journey_builder`), non-deterministic planning (`nond_journey_builder`), and domain-specific automation like ITSM incident resolution (`itsm_engineering`) — along with reference documentation for available MCP tools (`nond_skills`, `ump_skills`, `skills`) and the Server-Sent Events streaming protocol (`planning_orchestrator`) used to surface agent activity to the frontend. The module is isolated in the code graph (no imports in/out), functioning as a prompt/configuration asset library consumed at runtime by the assistant.

## `environment-specific database seed data for multi-agent/multi-tenant platform provisioning (uat01)`

Modules participating in the 'environment-specific database seed data for multi-agent/multi-tenant platform provisioning (uat01)' domain.

**Modules in this context:**

- `migrations/seed_data/uat01`

**Capabilities (1):**

- **uat01** — Provides static JSON seed data for the UAT01 environment, defining agent configurations (an orchestrator plus specialized research, data analysis, creative, and technical agents with their capabilities, endpoints, and skills) and tenant configurations (LiteLLM proxy endpoints, LLM cache settings, MCP server URLs, and agent behavior parameters). These files are consumed by migration/seeding tooling to populate the database for the UAT01 environment.

## `event publishing / observability testing`

Modules participating in the 'event publishing / observability testing' domain.

**Modules in this context:**

- `event-library/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the `event_library` module, verifying `send_event` behavior, `EventContext` initialization, JWT-based field enrichment, OpenTelemetry trace propagation, Pydantic validation error handling, and context sanitization. Runs in isolation with no intra-project dependencies according to the graph.

## `event streaming / manifest event publishing (kafka-based messaging spike)`

Modules participating in the 'event streaming / manifest event publishing (kafka-based messaging spike)' domain.

**Modules in this context:**

- `spikes/HUB-004/producer`

**Capabilities (1):**

- **producer** — Provides a Kafka producer package for the HUB-004 spike, responsible for emitting manifest events (journey and step events) to a Kafka topic with Avro serialization. It handles Avro schema loading, message serialization via the schema registry, partition key generation, and payload normalization to conform to the ManifestEventPayload schema. The module is currently isolated in the dependency graph, indicating it functions as a standalone producer component within the spike.

## `event streaming / messaging infrastructure spike (kafka event backbone for journey and step manifest events)`

Modules participating in the 'event streaming / messaging infrastructure spike (kafka event backbone for journey and step manifest events)' domain.

**Modules in this context:**

- `spikes/HUB-004`

**Capabilities (1):**

- **HUB-004** — Standalone spike (HUB-004) that validates Kafka as the event backbone for the platform. It provides the local infrastructure (Zookeeper, Kafka broker, Schema Registry, Kafka UI via `docker-compose-kafka.yaml`), Python client dependencies (`confluent-kafka`, `avro`), centralized connection settings (`KafkaConfig`), and design documentation (`README.md`, `TOPIC_DESIGN.md`) describing the unified manifest topic for journey and step events, partitioning by journey ID, Avro event schemas, and deprecated topic consolidation. The graph shows this module is isolated — it is an exploratory spike not yet integrated with or imported by other modules.

## `event streaming / observability integration testing for a manifest-driven journey orchestration system`

Modules participating in the 'event streaming / observability integration testing for a manifest-driven journey orchestration system' domain.

**Modules in this context:**

- `spikes/HUB-004/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-004 spike's Kafka event pipeline, validating end-to-end producer/consumer behavior including manifest event emission for journey and step types, correlation ID preservation across messages, and message latency characteristics. This test module is isolated in the dependency graph and exercises the `kafka` submodules (`kafka_producer`, `control_tower_consumer`, `config`) directly via pytest.

## `event-driven messaging / kafka consumer for a control tower manifest-event system`

Modules participating in the 'event-driven messaging / kafka consumer for a control tower manifest-event system' domain.

**Modules in this context:**

- `spikes/HUB-004/consumer`

**Capabilities (1):**

- **consumer** — Provides a Kafka consumer package for Control Tower that subscribes to manifest event topics, deserializes Avro-encoded messages via Schema Registry, validates correlation IDs, and dispatches events to pluggable handlers. Manages consumer lifecycle including graceful shutdown through signal handling. This module is isolated (no intra-project imports or importers in the graph), suggesting it is a standalone spike/prototype under HUB-004.

## `event-driven messaging / kafka event publishing infrastructure`

Modules participating in the 'event-driven messaging / kafka event publishing infrastructure' domain.

**Modules in this context:**

- `event-library/src/event_library`

**Capabilities (1):**

- **event_library** — Provides a self-contained Kafka event publishing library that offers a high-level API (`send_event`) for emitting CloudEvents-compatible structured events. It manages Kafka connections, serializes payloads, routes events to topics derived from event type, and enriches messages with OpenTelemetry trace context and JWT-derived event context. Configuration is driven by environment variables via `Settings`. As an isolated module (no fan-in/fan-out in the graph block), it acts as a standalone reusable utility intended to be consumed by external services needing event emission.

## `event-driven workflow/journey orchestration and observability`

Modules participating in the 'event-driven workflow/journey orchestration and observability' domain.

**Modules in this context:**

- `spikes/HUB-004/schemas`

**Capabilities (1):**

- **schemas** — Defines Avro schema specifications for event records used within the HUB-004 spike, providing serialization contracts for journey-level events (`JourneyEvent`), step-level execution events (`StepEvent`), and a unified `ManifestEvent` that encompasses both with extended observability payload fields. These schemas establish the data structure for correlation identifiers, lifecycle tracking, and metadata exchange across distributed journey/step coordination systems. The module is isolated with no code dependencies, serving as a standalone schema definition layer intended for consumption by producers and consumers of these event types.

## `identity and access management (authentication/authorization) for an ai integration hub`

Modules participating in the 'identity and access management (authentication/authorization) for an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/auth`

**Capabilities (1):**

- **auth** — Provides authentication and authorization infrastructure for the Reinvention AI Integration Hub, centered on Keycloak-based JWT validation. Exposes a FastAPI dependency (`get_token_claims`) that extracts Bearer tokens, validates signatures against JWKS, and produces `TokenClaims` while seeding downstream telemetry context. Also offers OAuth 2.0 token exchange (RFC 8693), role-based access decisions, and a bypass mode when Keycloak is disabled. This module appears isolated in the current dependency graph but is designed to be consumed as a FastAPI security dependency by API route modules.

## `infrastructure/deployment configuration for workflow orchestration (temporal)`

Modules participating in the 'infrastructure/deployment configuration for workflow orchestration (temporal)' domain.

**Modules in this context:**

- `spikes/HUB-001/helm`

**Capabilities (1):**

- **helm** — Provides Helm chart configuration values for deploying a Temporal server instance to Kubernetes as part of the HUB-001 spike, specifying Cassandra as the persistence backend, enabling the Temporal UI, and configuring multi-tenant namespace settings. This module is an isolated deployment configuration artifact with no code-level dependencies on other modules in the repository.

## `journey orchestration / mcp tooling spike (hub-002)`

Modules participating in the 'journey orchestration / mcp tooling spike (hub-002)' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-server`

**Capabilities (1):**

- **mcp-server** — Standalone spike implementation of a Model Context Protocol (MCP) server that compiles, executes, and monitors multi-step journeys. Exposes three MCP tools — `journey_compile`, `journey_run`, and `journey_status` — backed by a thread-safe `SessionManager` that tracks journey definitions and run state, with Pydantic schemas defining the request/response contract. Packaged with a Dockerfile and requirements for isolated deployment; per the graph, this module is isolated with no in-repo consumers or dependencies.

## `journey orchestration / workflow execution api (spike prototype)`

Modules participating in the 'journey orchestration / workflow execution api (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-002/rest-api`

**Capabilities (1):**

- **rest-api** — Implements a standalone FastAPI-based REST API server spike (HUB-002) for compiling, executing, and monitoring journey definitions. Exposes HTTP endpoints for journey compilation, asynchronous background execution with simulated delays and failures, status polling, and health checks. This module is isolated (no intra-repo graph edges) and serves as an experimental alternative to an MCP server approach for journey operations.

## `journey/workflow execution test fixtures for the hub-002 spike`

Modules participating in the 'journey/workflow execution test fixtures for the hub-002 spike' domain.

**Modules in this context:**

- `spikes/HUB-002/inputs`

**Capabilities (1):**

- **inputs** — Provides static JSON test fixtures for the HUB-002 spike, defining example journey configurations used as inputs for journey processing workflows. Includes both a happy-path journey (`example_journey_correct.json`) with sequential initialize/load/transform/validate/save steps, and an error-scenario journey (`example_journey_with_error.json`) that triggers a failure at step 2 to exercise error-handling paths. This module is isolated in the dependency graph — it exposes no code symbols and is consumed as data files by whichever harness or runner drives the spike.

## `kafka/event-streaming infrastructure provisioning for a manifest-events pipeline (skyhigh hub spike)`

Modules participating in the 'kafka/event-streaming infrastructure provisioning for a manifest-events pipeline (skyhigh hub spike)' domain.

**Modules in this context:**

- `spikes/HUB-004/scripts`

**Capabilities (1):**

- **scripts** — Provides shell-based provisioning scripts for the HUB-004 spike's Kafka infrastructure, handling the creation and configuration of the `skyhigh.manifest.events.v1` topic (with defined partitioning, replication, and retention) via Dockerized `kafka-topics.sh`, and registering the corresponding Avro schema from `manifest_event.avsc` under the `skyhigh.manifest.events.v1-value` subject in the Schema Registry via its REST API. This module is isolated in the dependency graph, functioning as standalone operational tooling for spike setup.

## `kubernetes deployment / infrastructure-as-code for the integration-hub service`

Modules participating in the 'kubernetes deployment / infrastructure-as-code for the integration-hub service' domain.

**Modules in this context:**

- `k8s`

**Capabilities (1):**

- **k8s** — Provides the Kubernetes deployment manifests for the `integration-hub` application, packaged as a Kustomize bundle. It defines the full runtime topology in the `integration-hub` namespace: a `Deployment` running 4 replicas of the `reinvention-ai/integration-hub` container (with Temporal worker configuration), a `ClusterIP` `Service` exposing port 8000 with Prometheus scrape annotations, an nginx `Ingress` for external HTTP/HTTPS routing, a `ServiceAccount` for pod identity, a `ConfigMap` for non-sensitive environment configuration, and a `Secret` holding the database connection string, Keycloak OAuth client secret, and LiteLLM API key. The `kustomization.yml` aggregates all these resources for a single-command apply. This module is isolated in the dependency graph (infrastructure-as-config, not imported by code).

## `llm (large language model) inference integration / ai service abstraction layer`

Modules participating in the 'llm (large language model) inference integration / ai service abstraction layer' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/client`

**Capabilities (1):**

- **client** — Provides a unified client facade for LiteLLM model inference, abstracting over multiple connector backends (SDK-based or Proxy-based) via a `ConnectorType` enum and delegating completion, streaming, and model availability operations to the appropriate underlying connector. The `client/__init__.py` re-exports the client for convenient access from the parent `litellm_service` package. The module is currently isolated in the dependency graph (no recorded fan-in or fan-out to other internal modules).

## `llm proxy / ai gateway infrastructure (multi-tenant litellm deployment with mcp configuration sync)`

Modules participating in the 'llm proxy / ai gateway infrastructure (multi-tenant litellm deployment with mcp configuration sync)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service`

**Capabilities (1):**

- **litellm_service** — Packages and operates a self-contained LiteLLM proxy deployment for the integration hub, providing a Dockerized proxy server backed by PostgreSQL with multi-tenant LLM provider access (OpenAI, Anthropic, Vertex AI, Azure OpenAI). It centralizes configuration via environment variables (`Config`), orchestrates services through `docker-compose.yml`, performs health checks against the proxy endpoint, and synchronizes MCP (Model Context Protocol) server definitions from YAML into the LiteLLM database via HTTP API (`sync_mcp_servers_to_db`). Per the graph block, this module is currently isolated — it has no in-repo importers or dependencies and functions as a standalone deployable service consumed operationally rather than via Python imports.

## `llm proxy / ai model gateway infrastructure`

Modules participating in the 'llm proxy / ai model gateway infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/server`

**Capabilities (1):**

- **server** — Bootstraps and configures a self-hosted LiteLLM proxy server that exposes a unified API surface over 50+ AI models from multiple providers (OpenAI, Anthropic, AWS Bedrock, Google Gemini, Groq, Cohere, Azure OpenAI, Mistral, Replicate, Perplexity, Together AI). It provides a startup script that verifies dependencies, loads environment credentials, and launches the litellm CLI against a declarative `config.yaml` describing the model roster and provider settings. The module is isolated in the dependency graph — it operates as a standalone runnable service rather than being imported by other modules in the hub.

## `llm/ai model integration and inference routing`

Modules participating in the 'llm/ai model integration and inference routing' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

**Capabilities (1):**

- **connectors** — Provides connector implementations for interfacing with LiteLLM in two distinct modes: direct SDK-based invocation and HTTP-based proxy server communication. Exposes a unified entry point via the package initializer, enabling upstream services to choose between in-process model inference (`SDKConnector`) or remote proxy-mediated inference (`ProxyConnector`) for completions, streaming, model listing, and health checks. This module is currently isolated in the dependency graph, indicating it acts as a self-contained integration layer awaiting consumption.

## `local development infrastructure / devops orchestration for a microservices platform`

Modules participating in the 'local development infrastructure / devops orchestration for a microservices platform' domain.

**Modules in this context:**

- `spikes/SHARED-002`

**Capabilities (1):**

- **SHARED-002** — Provides the local development infrastructure for the SHARED-002 spike by declaring a Docker Compose-based microservices stack. It serves as an isolated environment blueprint documenting and provisioning the supporting services (hub, memory, database, cache, messaging, workflow, vector store, policy, auth) needed for developers to run the system locally.

## `marketplace api integration / secrets management (developer tooling)`

Modules participating in the 'marketplace api integration / secrets management (developer tooling)' domain.

**Modules in this context:**

- `bruno-collection/Marketplace API`

**Capabilities (1):**

- **Marketplace API** — Provides a Postman/Bruno collection artifact for the Marketplace API, defining a GraphQL request (`fetchSecretDetails`) used to retrieve OAuth credentials and configuration from AWS Secrets Manager. This module is a standalone API testing/documentation resource with no code-level dependencies on other modules in the project.

## `mcp (model context protocol) client tooling for journey/workflow orchestration, likely in the canvas api integration domain`

Modules participating in the 'mcp (model context protocol) client tooling for journey/workflow orchestration, likely in the canvas api integration domain' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-client`

**Capabilities (1):**

- **mcp-client** — Provides a standalone command-line MCP (Model Context Protocol) client that loads journey definitions from JSON manifest files, compiles them via remote MCP tools, and executes them while streaming real-time progress updates. Packaged as a Docker container running Python 3.12-slim, it acts as a driver/orchestrator for journey execution workflows against an MCP server. Per the graph, this module is isolated (no fan-in or fan-out to other internal modules), functioning as an independent spike/prototype client.

## `mcp (model context protocol) server spike / exploratory prototype`

Modules participating in the 'mcp (model context protocol) server spike / exploratory prototype' domain.

**Modules in this context:**

- `spikes/HUB-002`

**Capabilities (1):**

- **HUB-002** — Contains the HUB-002 spike: a self-contained proof-of-concept for a Minimal Journey MCP Server, packaging its own Docker build/runtime configuration (`.dockerignore`, `docker-compose.yml`) and validation documentation (`README.md`). It is isolated from the rest of the codebase (no fan-in or fan-out in the module graph) and exists as an exploratory deliverable orchestrating an MCP server and client via Docker Compose.

## `mcp server testing / journey workflow orchestration spike (hub-002)`

Modules participating in the 'mcp server testing / journey workflow orchestration spike (hub-002)' domain.

**Modules in this context:**

- `spikes/HUB-002/tests`

**Capabilities (1):**

- **tests** — Provides an isolated integration and benchmarking test suite for the HUB-002 spike's MCP (Model Context Protocol) server. Tests exercise journey compilation, execution, and status-polling tools over a FastMCP client, verifying end-to-end workflow correctness, session persistence/isolation/concurrency, server connectivity and tool discovery, error handling, and comparative latency between the MCP interface and an equivalent REST API. The module is self-contained (no in-repo fan-in/fan-out) and serves as a standalone validation harness for the spike.

## `multi-region / multi-tenant request routing infrastructure`

Modules participating in the 'multi-region / multi-tenant request routing infrastructure' domain.

**Modules in this context:**

- `spikes/SHARED-001/router`

**Capabilities (1):**

- **router** — Provides tenant-to-region routing logic for multi-region request dispatch, mapping tenant IDs to their designated geographic regions and validating region identifiers. Composes tenant/region mapping data sourced from the `config` module to implement lookup and reverse-lookup operations.

## `multi-region data residency / geographic data sovereignty for multi-tenant systems`

Modules participating in the 'multi-region data residency / geographic data sovereignty for multi-tenant systems' domain.

**Modules in this context:**

- `spikes/SHARED-001`

**Capabilities (1):**

- **SHARED-001** — Top-level scaffolding for the SHARED-001 Multi-Region Data Residency Pattern spike. Provides project configuration (`config.py` loading env vars via dotenv), dependency declarations (`requirements.txt` for Flask, boto3, psycopg2, etc.), documentation (`README.md` describing the residency architecture), Git hygiene (`.gitignore`), and a `run_all_tests.py` orchestrator that sequentially executes region routing, data residency, global metadata, and end-to-end test suites from the `tests` module, timing them and producing a consolidated pass/fail report.

## `multi-region data residency / tenant data access api`

Modules participating in the 'multi-region data residency / tenant data access api' domain.

**Modules in this context:**

- `spikes/SHARED-001/api`

**Capabilities (1):**

- **api** — Exposes the HTTP surface for the Multi-Region Data Residency spike as a FastAPI application. Defines request/response models and endpoints for fetching tenant data, retrieving tenant metadata, listing tenants per region, and testing cross-region access enforcement. It composes the region routing (`router.region_router`), regional data adapters (`regions.region_factory`), residency enforcement (`enforcement.region_enforcement`), and the global metadata store (`metadata.global_metadata`), pulling runtime settings from `config`.

## `multi-region tenant data residency and routing (spike prototype)`

Modules participating in the 'multi-region tenant data residency and routing (spike prototype)' domain.

**Modules in this context:**

- `spikes/SHARED-001/tests`

**Capabilities (1):**

- **tests** — Contains the test suite for the SHARED-001 spike, validating multi-region tenant data isolation and routing. Tests cover region routing (tenant-to-region mapping), data residency enforcement (blocking cross-region access), global metadata lookups, and end-to-end integration flows across the router, regions, enforcement, and metadata modules of the spike.

## `multi-region tenant data storage / data residency`

Modules participating in the 'multi-region tenant data storage / data residency' domain.

**Modules in this context:**

- `spikes/SHARED-001/regions`

**Capabilities (1):**

- **regions** — Provides region-specific mock data stores for tenant data across multiple geographic regions (EU, US, Asia Pacific), along with a factory function for instantiating the appropriate regional store based on a region identifier. Each regional class offers CRUD-style operations for tenant data management with pre-populated test data. This module is isolated in the dependency graph, suggesting it functions as a self-contained spike/prototype for exploring multi-region data storage patterns.

## `multi-tenant agent execution and configuration management`

Modules participating in the 'multi-tenant agent execution and configuration management' domain.

**Modules in this context:**

- `src/execution_service/repositories`

**Capabilities (1):**

- **repositories** — Provides the data access layer for the execution_service, encapsulating persistence operations for agent registry entries and tenant configurations. Supports dual-mode storage (PostgreSQL via database adapters and mock JSON file-based storage) for agent configurations, and delegates tenant config CRUD to a database adapter obtained through a factory. Acts as an isolated module with no direct intra-project dependencies in the graph, exposing repository classes that higher-level services can consume.

## `multi-tenant data residency / regional access control`

Modules participating in the 'multi-tenant data residency / regional access control' domain.

**Modules in this context:**

- `spikes/SHARED-001/enforcement`

**Capabilities (1):**

- **enforcement** — Enforces data residency and cross-region access rules for tenants, validating that a tenant can only access data belonging to their assigned region and blocking unauthorized cross-region operations. It composes region configuration from the `config` module (per the graph) and references `router.region_router` for region resolution.

## `multi-tenant database provisioning / infrastructure setup for an agent registry system`

Modules participating in the 'multi-tenant database provisioning / infrastructure setup for an agent registry system' domain.

**Modules in this context:**

- `db_configration`

**Capabilities (1):**

- **db_configration** — Provides database initialization and schema definition for a multi-tenant agent system. Contains the SQL schema defining `ih_tenant_configs` and `agent_registry` tables with their indexes, and a Python setup utility that bootstraps a PostgreSQL database — creating it if missing, executing schema DDL, and loading sample configuration data from JSON. This module is isolated (no fan-in/fan-out in the graph), functioning as a standalone provisioning/setup step run outside the main application flow.

## `multi-tenant infrastructure / tenant metadata and region routing`

Modules participating in the 'multi-tenant infrastructure / tenant metadata and region routing' domain.

**Modules in this context:**

- `spikes/SHARED-001/metadata`

**Capabilities (1):**

- **metadata** — Provides a centralized metadata layer for a multi-tenant system, exposing tenant-to-region mappings and tenant configuration lookups. It composes tenant configuration data sourced from the `config` module to answer existence checks and region-assignment queries used elsewhere in the SHARED-001 spike.

## `multi-tenant journey/workflow orchestration (test fixtures)`

Modules participating in the 'multi-tenant journey/workflow orchestration (test fixtures)' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs`

**Capabilities (1):**

- **configs** — Holds sample JSON configuration data used to exercise a local development journey workflow. The lone file `sample_journey.json` supplies a tenant identifier, an `action` of `start_journey`, and a payload of journey parameters, serving as fixture input for testing a multi-tenant journey/workflow system. The module is isolated in the dependency graph — it has no code imports in or out and functions purely as static test/config data.

## `multi-tenant memory/storage service (likely part of a shared platform spike, shared-002)`

Modules participating in the 'multi-tenant memory/storage service (likely part of a shared platform spike, shared-002)' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/memory`

**Capabilities (1):**

- **memory** — Provides a standalone containerized memory microservice built with FastAPI that exposes an HTTP endpoint for storing tenant-specific action and payload data in an in-memory database. The module is isolated with no intra-repo dependencies, packaging its own Dockerfile to serve the application via uvicorn on port 8081.

## `multi-tenant saas configuration management / tenant provisioning`

Modules participating in the 'multi-tenant saas configuration management / tenant provisioning' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/tenantconfig`

**Capabilities (1):**

- **tenantconfig** — Provides the tenant configuration persistence layer for the integration hub, defining an abstract `DatabaseAdapter` contract and concrete implementations for both AWS RDS PostgreSQL (via SQLAlchemy ORM) and a file-based mock used in testing/development. Includes SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session management (`get_db`, `init_db`, `SessionLocal`, `Base`), and a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears to be isolated in the current dependency graph, exposing its adapter abstraction as the entry point for other modules that need to perform CRUD on tenant configs and agent registrations.

## `multi-tenant workflow orchestration infrastructure (temporal worker deployment)`

Modules participating in the 'multi-tenant workflow orchestration infrastructure (temporal worker deployment)' domain.

**Modules in this context:**

- `spikes/HUB-001/k8s`

**Capabilities (1):**

- **k8s** — Provides Kubernetes deployment manifests that run per-tenant Temporal worker pods (for `acme`, `contoso`, and `default` namespaces), each invoking the `app.services.temporal_worker` process to poll Temporal task queues and execute workflow/activity code that interacts with the MCP service. This module is an isolated infrastructure-as-code artifact used for spike HUB-001 to demonstrate tenant-isolated worker deployment topology.

## `observability and request-tracing utilities for an ai integration hub`

Modules participating in the 'observability and request-tracing utilities for an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/utils`

**Capabilities (1):**

- **utils** — Provides shared utility infrastructure for the Integration Hub, primarily focused on observability and request identity concerns. Emits Control Team lifecycle events (stream, journey, step execution, errors) to AWS EventBridge/Kafka via `event_library`, managing trace/session/JWT context propagation across async boundaries using `contextvars`. Also supplies header validation and sanitization helpers for trace IDs, transaction IDs, and product caller identifiers used across FastAPI routes. This module is isolated in the dependency graph (no fan-in/fan-out captured), suggesting it is either a leaf utility layer imported implicitly or standalone helpers.

## `platform configuration for a multi-tenant ai/llm integration hub (tenants, agents, model routing, context retrieval)`

Modules participating in the 'platform configuration for a multi-tenant ai/llm integration hub (tenants, agents, model routing, context retrieval)' domain.

**Modules in this context:**

- `config`

**Capabilities (1):**

- **config** — Holds static JSON and Markdown configuration assets that seed and parameterize the Integration Hub platform, including sample tenant settings (`sample_tenant_configs.json`), sample agent registry entries (`sample_agents.json`), context retrieval strategy (`context_builder_config.json`), LLM model parameter compatibility rules (`model_config.json`), an example marketplace agent template (`example_marketplace_agents.json`), and a README explaining usage. It has no code dependencies of its own but is consumed by downstream modules such as the LiteLLM service tests and several SHARED-001/HUB-006 spike components (`api`, `enforcement`, `metadata`, `router`, `shim`) that read these files to configure tenants, agents, routing, and model behavior.

## `request validation / distributed tracing infrastructure for an execution service`

Modules participating in the 'request validation / distributed tracing infrastructure for an execution service' domain.

**Modules in this context:**

- `src/execution_service/utils`

**Capabilities (1):**

- **utils** — Provides utility helpers for the execution service, currently focused on validating HTTP headers used for distributed tracing and request tracking (UUID-formatted trace and transaction IDs, alphanumeric product caller identifiers). Exposes a FastAPI dependency for optional header validation. The module is isolated in the dependency graph, suggesting it is a leaf utility package intended to be imported ad-hoc where header validation is needed.

## `security and compliance testing for enterprise integration hub (saas connectors: salesforce, servicenow, zendesk)`

Modules participating in the 'security and compliance testing for enterprise integration hub (saas connectors: salesforce, servicenow, zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006/tests`

**Capabilities (1):**

- **tests** — Provides the unit test suite for the HUB-006 security spike, validating secure token exchange, OPA policy enforcement, PII detection/redaction, audit logging at boundaries, data residency checks, and threat validation (SQL injection, XSS, path traversal, rate limiting, anomaly detection). Also covers connector-specific integration tests for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer), each verifying authentication, PII filtering, and audit trail emission. The module is isolated in the dependency graph with no fan-in/fan-out to other project modules — it consumes sibling spike components (`hub`, `gateway`, `audit`, `policy`, `vault`, `shim`) directly via imports.

## `service infrastructure / dependency management for a spike prototype`

Modules participating in the 'service infrastructure / dependency management for a spike prototype' domain.

**Modules in this context:**

- `spikes/SHARED-002/services`

**Capabilities (1):**

- **services** — Declares Python package dependencies for a FastAPI-based service prototype under the SHARED-002 spike. Pins the runtime stack (`fastapi`, `uvicorn`, `httpx`, `pydantic`) needed to build and run an async HTTP service with data validation. This module is isolated in the dependency graph and serves purely as environment/setup metadata rather than exporting code.

## `shared infrastructure library for kafka-based event streaming`

Modules participating in the 'shared infrastructure library for kafka-based event streaming' domain.

**Modules in this context:**

- `event-library`

**Capabilities (1):**

- **event-library** — Packages and distributes the `reinvention-ai-kafka` library — a reusable Kafka producer/event-handling utility intended to be consumed by other Reinvention AI modules. This directory contains only packaging and documentation artifacts (`README.md`, `pyproject.toml`) that declare metadata, dependencies (notably `kafka-python`), and installation/usage guidance. The module is isolated in the current dependency graph, meaning no in-repo modules currently import from or feed into it; it is meant to be published and consumed externally.

## `spike/experimental build artifacts (human-in-the-loop workflow compilation)`

Modules participating in the 'spike/experimental build artifacts (human-in-the-loop workflow compilation)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiled_outputs`

**Capabilities (1):**

- **compiled_outputs** — Holds compiled JSON output artifacts for the HUB-003 spike, including outputs for branching experiments (`branching_compiled.json`), a general compilation target (`compiled.json`), and human-in-the-loop results (`compiled_hitl.json`). These are generated/placeholder artifacts rather than executable code, and the module is isolated with no inbound or outbound code dependencies.

## `testing and qa harness for an ai integration hub (agent registry, chat/llm orchestration, itsm/servicenow integration, routing)`

Modules participating in the 'testing and qa harness for an ai integration hub (agent registry, chat/llm orchestration, itsm/servicenow integration, routing)' domain.

**Modules in this context:**

- `tests`

**Capabilities (1):**

- **tests** — Provides the pytest-based test suite and testing utilities for the reinvention AI integration hub, covering unit tests, integration tests, and standalone test harnesses. Includes tests for the agent registry service, chat completions endpoints (streaming, caching, Bedrock models, query behavior), routing and intent classification flows, workflow matching, manifest transformation, Redis LLM cache keying, control team event emitter, integration engine, ServiceNow client/knowledge base integration, ITSM agent responses, caller token store, and marketplace authentication. Also ships a `agent_registry_app.py` FastAPI application and `start_agent_registry_server.py` bootstrapper used as a live test harness for the agent registry. Consumed by the spike modules `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001`, which reuse or reference these test fixtures and harnesses.

## `testing for a journey manifest compilation/validation system (workflow orchestration dsl)`

Modules participating in the 'testing for a journey manifest compilation/validation system (workflow orchestration dsl)' domain.

**Modules in this context:**

- `spikes/HUB-003/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the HUB-003 journey manifest compiler spike, covering positive validation of example manifests, end-to-end compilation of all manifests, negative test cases for error detection (duplicate step IDs, invalid references, missing fields, invalid loop/entry configurations), and a CLI test harness for validating and compiling individual manifests with optional JSON output. This module is isolated in the dependency graph and exercises the sibling `compiler.validator` and `compiler.compiler` modules directly.

## `uncategorised`

Modules grouped by inferred domain hint.

**Modules in this context:**

- `skills/subskills`
- `spikes/HUB-001/backend/app`
- `src/reinvention_ai_integration_hub/services`

**Capabilities (3):**

- **(no responsibility returned)** — (no responsibility returned)
- **app** — Marks the `app` directory as a Python package for the HUB-001 spike backend, enabling its submodules to be imported. Currently isolated with no fan-in or fan-out module dependencies, serving purely as a package initialization marker.
- **subskills** — Defines the catalog of dynamic subskills for Ask Mode — domain-specific skill specifications that can be composed on top of a base skill when the classifier determines a user prompt matches a particular domain. Each markdown file is a self-contained subskill contract (system prompt, expected inputs/outputs, delegation graph) covering document readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), domain analyzers (contracts, financials, RFPs, resumes, compliance, security, PII, feedback), writers (memos, reports, emails, meeting notes, presentations, press releases, proposals), planners (project, rollout, event, meeting, travel, onboarding), researchers (company, competitor, market, person, topic, news, regulation), advisors (architecture, vendor, methodology, prioritization, risk, capability), transformers (style, length, format, jargon, language), and industry-specific skills (banking KYC, healthcare claims, clinical trials, insurance underwriting, tax, legal discovery, audit workpapers). Supporting files (`_config.json`, `_classifier_prompt.md`, `README.md`) configure the classifier, fast-path routing, composition templates, and per-mode allow/deny lists that orchestrate which subskills are loaded. The module is isolated in the dependency graph — subskills reference each other by name (e.g. `read-pdf`, `write-memo`) as delegation targets rather than through code imports.

## `workflow / journey orchestration schema definitions`

Modules participating in the 'workflow / journey orchestration schema definitions' domain.

**Modules in this context:**

- `spikes/HUB-003/schemas`

**Capabilities (1):**

- **schemas** — Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Establishes a base schema (`journey.base.schema.json`) defining core structure — steps, entry points, and journey types — and derives four specialized variants: linear (task-only, no conditionals), branching (conditional transitions, no loops), looping (with loop configurations), and human-in-the-loop (requiring role and approvalType on human steps). This module is isolated with no graph-level collaborators, serving as standalone contract definitions consumable by validators or manifest authors.

## `workflow execution context retrieval for ai-assisted workflow querying (ask mode)`

Modules participating in the 'workflow execution context retrieval for ai-assisted workflow querying (ask mode)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/workflow_context_source`

**Capabilities (1):**

- **workflow_context_source** — Defines an abstraction layer for retrieving workflow execution context (for Workflow Ask Mode) via a pluggable source pattern. Exposes an abstract `WorkflowContextSource` base class, a factory to instantiate concrete implementations by source type, and a Temporal-backed implementation `TemporalWorkflowContextSource` that fetches journey context through the execution service client.

## `workflow execution service — api testing environment`

Modules participating in the 'workflow execution service — api testing environment' domain.

**Modules in this context:**

- `bruno-collection/Execution Service/environments`

**Capabilities (1):**

- **environments** — Provides Bruno environment configuration for local development against the Execution Service API, supplying the `BASE_URL` endpoint and shared identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`, `token`) used by request definitions in the collection. This module is isolated in the dependency graph and functions purely as configuration data for the Bruno HTTP client.

## `workflow orchestration / distributed task execution infrastructure`

Modules participating in the 'workflow orchestration / distributed task execution infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/temporal_service`

**Capabilities (1):**

- **temporal_service** — Provides the foundational Temporal workflow orchestration infrastructure for the Integration Hub, including a `TemporalClientWrapper` that manages connection lifecycle to a Temporal server, singleton setters for the client and worker instances, and containerized deployment configuration (PostgreSQL + Temporal server + Web UI) via docker-compose. It also documents the pattern for building service-specific activities and workflows on top of this base. The module appears isolated in the current dependency graph, suggesting it acts as a low-level infrastructure primitive intended to be consumed by higher-level workflow modules (e.g., `temporal_planning`).

## `workflow orchestration / journey execution platform (temporal-based automation hub)`

Modules participating in the 'workflow orchestration / journey execution platform (temporal-based automation hub)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/services`

**Capabilities (1):**

- **services** — Provides the service layer for the HUB-001 backend, implementing Temporal-based workflow orchestration for journey and plan execution. It defines two parallel workflow tracks: a journey track (`JourneyWorkflow` with `journey_activities` for tool execution, human approvals, and step error handling) and a plan track (`PlanExecutionWorkflow` with `temporal_activities` for pipeline step execution). It also supplies worker entry points (`TemporalWorker`, `run_journey_worker`) and a client (`TemporalWorkflowClient`) for launching workflows, a manifest event emission subsystem (`manifest_event_emitter`, `manifest_event_activities`) that publishes lifecycle events to Kafka with logging fallback, and mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) used to simulate external tool/code-generation calls during workflow execution. The module is currently isolated in the dependency graph, suggesting it is a self-contained spike.

## `workflow orchestration / temporal-based data processing platform (tenant-isolated hub)`

Modules participating in the 'workflow orchestration / temporal-based data processing platform (tenant-isolated hub)' domain.

**Modules in this context:**

- `spikes/HUB-001/tests`

**Capabilities (1):**

- **tests** — Provides integration and resilience tests for the HUB-001 Temporal-based workflow spike. Exercises end-to-end plan execution from templates, validates workflow recovery after Docker worker container failures, and verifies multi-tenant isolation via separate task queues under concurrent load. This module is isolated in the dependency graph and consumes the spike's `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` internals directly.

## `workflow orchestration / temporal-based journey execution backend`

Modules participating in the 'workflow orchestration / temporal-based journey execution backend' domain.

**Modules in this context:**

- `spikes/HUB-001/backend`

**Capabilities (1):**

- **backend** — Provides the backend runtime for a Temporal-based journey/workflow orchestration spike (HUB-001). Packages a Temporal worker into a Docker image with Python, `temporalio`, and `confluent-kafka[avro]` dependencies, and ships operational CLI utilities: `run_journey.py` to compile and launch `JourneyWorkflow` executions from JSON journey definitions, and `check_workflows.py` to inspect `PlanExecutionWorkflow` instances on the Temporal server. Currently isolated in the dependency graph (self-contained spike deliverable).

## `workflow orchestration infrastructure spike (multi-tenant temporal deployment)`

Modules participating in the 'workflow orchestration infrastructure spike (multi-tenant temporal deployment)' domain.

**Modules in this context:**

- `spikes/HUB-001`

**Capabilities (1):**

- **HUB-001** — Standalone spike project (HUB-001) that prototypes a multi-tenant Temporal workflow orchestration environment, providing Docker Compose infrastructure (Temporal server, UI, Postgres, per-tenant workers), namespace registration tooling, and documentation/verification artifacts for acceptance criteria such as pod failure recovery, tenant isolation, and concurrent workflow performance. It is an isolated module with no code-level fan-in or fan-out to the rest of the repository.

## `workflow/journey execution and orchestration (api testing collection)`

Modules participating in the 'workflow/journey execution and orchestration (api testing collection)' domain.

**Modules in this context:**

- `bruno-collection/Execution Service`

**Capabilities (1):**

- **Execution Service** — Provides a Bruno API collection for manually testing and documenting the Execution Service HTTP API. It groups requests covering the full journey lifecycle: creation and update of journeys (`Create Journey`, `Update Journey`), plan approval (`Approve Plan`), execution at various granularities with SSE streaming (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), observability (`Get Journey Payload`, `Get Journey State`, `Get Step Result`, `Stream Journey Events`), and `Health Check`. The module is isolated (no code-level fan-in/out) and functions purely as a client-side testing artifact for the Execution Service backend.

## `workflow/journey execution orchestration`

Modules participating in the 'workflow/journey execution orchestration' domain.

**Modules in this context:**

- `src/execution_service/services`

**Capabilities (1):**

- **services** — Provides service-layer facades for the execution_service, primarily exposing `JourneyStoreService` which manages journey lifecycle operations (create, update, query, and control of journeys and their execution steps) by delegating state persistence to a Temporal workflow client. Currently an isolated module with no known intra-project consumers or dependencies per the graph.

## `workflow/journey execution orchestration api layer`

Modules participating in the 'workflow/journey execution orchestration api layer' domain.

**Modules in this context:**

- `src/execution_service/routers`

**Capabilities (1):**

- **routers** — Defines the HTTP API surface for the Execution Service via FastAPI routers, exposing endpoints for journey lifecycle management (create/read/update/cancel), plan attachment and approval, step result retrieval and updates, workflow context aggregation, human-in-the-loop input signaling, SSE-based execution streaming, and health checks. Coordinates with the JourneyStoreService for persistence, Temporal client for workflow orchestration, and executor components for event formatting and plan normalization, while enforcing authentication via an `auth` dependency across all endpoints.

## `workflow/journey execution orchestration via temporal`

Modules participating in the 'workflow/journey execution orchestration via temporal' domain.

**Modules in this context:**

- `src/execution_service`

**Capabilities (1):**

- **execution_service** — Initializes and exposes the execution service as a FastAPI application, managing the lifecycle of Temporal SDK client and worker connections along with journey store services. It aggregates and exposes execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) and provides bootstrap/shutdown hooks for orchestrating workflow execution.

## `workflow/journey execution service api contracts`

Modules participating in the 'workflow/journey execution service api contracts' domain.

**Modules in this context:**

- `src/execution_service/models`

**Capabilities (1):**

- **models** — Defines the Pydantic data models (request and response schemas) used by the execution_service API layer for journey lifecycle operations such as creation, updates, execution, cancellation, state/payload retrieval, step output updates, and input handling. This module is isolated in the dependency graph and serves purely as a schema definition package with no internal collaborators.

## `workflow/journey manifest compilation and validation (spike prototype)`

Modules participating in the 'workflow/journey manifest compilation and validation (spike prototype)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiler`

**Capabilities (1):**

- **compiler** — Provides a self-contained journey manifest compilation toolchain: it loads JSON manifests from disk, detects their type, validates them against JSON Schemas and semantic rules (unique IDs, valid references, reachability), and compiles them into a normalized `CompiledJourney` graph representation with steps and edges. Exposes both a programmatic API and a CLI (`validate`/`compile` modes) for use as a standalone spike prototype; per the graph block it is currently isolated with no in-repo consumers or dependencies.

## `workflow/journey orchestration and execution planning`

Modules participating in the 'workflow/journey orchestration and execution planning' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/schemas`

**Capabilities (1):**

- **schemas** — Defines and centralizes Pydantic data schemas for the backend, covering execution plan structures (steps, metadata, full plans) used for Kafka messaging and API contracts, as well as event schemas for journey/step lifecycle tracking and distributed tracing via correlation IDs. Currently isolated in the module graph, it serves as a standalone contract layer intended to be consumed by other backend modules.

## `workflow/journey orchestration manifests (ci/cd pipeline configuration)`

Modules participating in the 'workflow/journey orchestration manifests (ci/cd pipeline configuration)' domain.

**Modules in this context:**

- `spikes/HUB-003/manifests`

**Capabilities (1):**

- **manifests** — Provides example journey manifest JSON configurations for the HUB-003 spike, demonstrating four canonical workflow orchestration patterns: linear sequential pipelines (`linear_example.json`), conditional branching on success/failure (`branching_example.json`), retry loops for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These manifests serve as reference/fixture data describing declarative pipeline steps for code generation, testing, packaging, deployment, notifications, and manual approvals. The module is isolated in the dependency graph, indicating these are standalone configuration samples not directly imported by other code.

## `workflow/journey orchestration test fixtures`

Modules participating in the 'workflow/journey orchestration test fixtures' domain.

**Modules in this context:**

- `tests/data`

**Capabilities (1):**

- **data** — Provides static JSON test fixture data for the test suite, including mock workflow definitions (collect-to-cash, proposal creation, medical device development, mainframe-to-cloud migration), journey creation payloads, and model request/response payloads. These fixtures support testing of workflow processing, prompt building, agent assignment, and journey creation flows. The module is isolated in the dependency graph, consumed directly by test files at runtime via file I/O rather than through imports.

## `workflow/plan templating for data processing pipelines`

Modules participating in the 'workflow/plan templating for data processing pipelines' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/templates`

**Capabilities (1):**

- **templates** — Provides predefined plan template generators that produce structured, sequential step definitions for common workflows. Currently exposes a data processing pipeline template with initialize/load/transform/validate/save stages. This module is isolated in the dependency graph, suggesting it is a self-contained utility not yet wired into the rest of the backend.
