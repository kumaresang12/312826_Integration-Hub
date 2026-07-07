# Multi-tenant agentic AI orchestration / integration hub — LLM chat completions, journey (workflow) planning and durable execution, MCP tool and A2A agent invocation, with ITSM and marketplace agent integrations Documentation — Bounded contexts

A bounded context is a self-consistent area of the domain — its own language, its own rules, its own model boundaries. Modules within a context speak the same dialect; modules across contexts may use the same word for different concepts (e.g. `Customer` in Billing vs Support). Sourced from the business-semantics agent's domain rollup; descriptions are LLM-derived against the modules it groups.

## `access control / policy enforcement for multi-tenant connector governance`

Modules participating in the 'access control / policy enforcement for multi-tenant connector governance' domain.

**Modules in this context:**

- `spikes/HUB-006/policy`

**Capabilities (1):**

- **policy** — Implements the policy evaluation subsystem for the HUB-006 spike, providing an OPA-style (Open Policy Agent) policy engine that enforces deny-by-default access control for tenant connector invocations. It performs allowlist checks, restriction enforcement, and data residency validation, exposing its API via the package `__init__.py`. The module is currently isolated in the dependency graph, meaning it stands alone without importing from or being imported by other tracked modules.

## `agent registry / execution orchestration data layer`

Modules participating in the 'agent registry / execution orchestration data layer' domain.

**Modules in this context:**

- `src/execution_service/repositories`

**Capabilities (1):**

- **repositories** — Provides data access repositories for the execution service, currently exposing `AgentRegistryRepository` which manages persistence of agent registry records. Supports dual-mode storage: PostgreSQL via `tenantconfig.database` for production and a JSON file-backed mock mode for local/testing, offering CRUD and lookup operations by ID, tenant, type, provider, and tags. This module appears isolated in the dependency graph, suggesting it is a standalone data layer not yet wired into other modules or consumed via dynamic loading.

## `agentic ai orchestration and model context protocol (mcp) tool integration platform`

Modules participating in the 'agentic ai orchestration and model context protocol (mcp) tool integration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/core`

**Capabilities (1):**

- **core** — This module is the core execution engine of the Reinvention AI Integration Hub, orchestrating agentic AI workflows end-to-end. It provides the `AgenticOrchestrator` for multi-turn LLM decision loops, `MCPConnector` for HTTP-based communication with Model Context Protocol backends via LiteLLM (including tool discovery, caching, and streaming), `MCPExecutor` for routing and executing MCP tool calls, and `ToolCallHandler` for managing tool approval and execution workflows. It also includes planning infrastructure (`PlanValidator`, `PlanningOrchestrator` with SSE event emission, `WorkflowStateMachine` for state transitions), an `A2ACaller` for Agent-to-Agent protocol communication, and a `SkillsLoader` for dynamically loading markdown-based AI prompts/skills. Together these components form the runtime that mediates between user requests, LLMs, MCP tool servers, and remote agents.

## `agentic workflow/journey execution — orchestrating multi-step ai agent plans with mcp tool invocation, authenticated agent-to-agent calls, human-in-the-loop approval, and sse event streaming`

Modules participating in the 'agentic workflow/journey execution — orchestrating multi-step ai agent plans with mcp tool invocation, authenticated agent-to-agent calls, human-in-the-loop approval, and sse event streaming' domain.

**Modules in this context:**

- `src/execution_service/executor`

**Capabilities (1):**

- **Implements the core journey/plan execution engine for the execution service** — Implements the core journey/plan execution engine for the execution service. It normalizes raw agent-matching payloads into ordered executable plans, resolves each step to an execution target (MCP tool, registered agent API, or LLM fallback), performs authenticated tool/agent invocations (including OAuth, marketplace token exchange, and caller-token propagation via Redis), detects Human-In-The-Loop (HITL) scenarios, and streams step-level lifecycle events as SSE to consumers. The layered design (validation via `normalizer`, preparation via `mcp_tool_matcher`/`agent_auth_provider`/`marketplace_auth`, execution via `activity` + `step_executor` orchestrated by `execution_orchestrator`) supports both hardcoded demo flows and dynamic LLM-driven tool matching. Per its `__init__.py`, symbols are lazily imported to remain safe inside Temporal workflow sandboxes. The module is currently graph-isolated (no recorded fan-in/out), so external consumers aren't identified from the graph.

## `ai agent orchestration / workflow (journey builder) api testing`

Modules participating in the 'ai agent orchestration / workflow (journey builder) api testing' domain.

**Modules in this context:**

- `bruno-collection/jounery builder service`

**Capabilities (1):**

- **jounery builder service** — Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definitions for agent lifecycle management (register, get, list, update status, delete), workflow execution (streaming), chat completions (streaming and non-streaming), model listing, and health checks. Serves as a manual/scripted API testing harness for developers interacting with the Journey Builder service endpoints. This module is isolated with no code-level dependencies on other modules in the repository.

## `ai agent orchestration and workflow-to-agent assignment`

Modules participating in the 'ai agent orchestration and workflow-to-agent assignment' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching`

**Capabilities (1):**

- **agent_matching** — Provides agent matching strategies that assign the most suitable AI agents to workflow steps. It defines shared data models (WorkflowStep, RankedAgent, StepAgentMatch, HybridAgentMatcherResult) and offers two matcher implementations: HybridAgentMatcher, which combines LLM-based skill inference with A2A capability-based matching, and SingleShotAgentMatcher, which performs skill inference and agent ranking for all steps in a single LLM call. Both matchers validate against an agent registry, resolve step dependencies, and provide error handling and fallback behavior.

## `ai workflow orchestration / mcp (model context protocol) tool integration`

Modules participating in the 'ai workflow orchestration / mcp (model context protocol) tool integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/executor`

**Capabilities (1):**

- **executor** — Provides tool-matching logic that maps abstract workflow steps to concrete MCP tools during workflow execution. Exposes a hardcoded `MCPToolMatcher` for scripted market-research demo flows and a `DynamicMCPToolMatcher` that leverages LLM-based semantic matching to resolve steps against tools discovered at runtime. The package `__init__` uses lazy loading via module-level attribute access to defer imports until the matchers are actually used. Currently isolated in the module dependency graph (no fan-in/fan-out), suggesting it is either standalone or wired in at runtime rather than through static imports.

## `ai-driven integration/journey orchestration platform (multi-tenant chat completions api with workflow execution via temporal, backing itsm and document integrations)`

Modules participating in the 'ai-driven integration/journey orchestration platform (multi-tenant chat completions api with workflow execution via temporal, backing itsm and document integrations)' domain.

**Modules in this context:**

- `.`

**Capabilities (1):**

- **.** — Root of the reinvention-ai-integration-hub repository (aka Journey Builder / Integration Hub API). This module holds project-level configuration, packaging, deployment, and process-entry concerns rather than business logic: Python packaging (`pyproject.toml`, `requirements.txt`), Nx workspace wiring (`project.json`), environment templating (`.env.example`), database migration config (`alembic.ini`), container and multi-service orchestration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), the public API contract (`openapi.yaml`), code ownership (`CODEOWNERS`), documentation (`README.md`), a browser-based streaming smoke-test page (`test-chat.html`), and two runtime entry points — `start_server.py` for the main FastAPI Integration Hub app and `start_execution_service.py` for the workflow execution service — both of which perform Temporal reachability checks before launching Uvicorn.

## `ai/llm integration hub — http api layer for multi-tenant chat completions, agent management, and model orchestration`

Modules participating in the 'ai/llm integration hub — http api layer for multi-tenant chat completions, agent management, and model orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub service, exposing endpoints for chat completions (streaming, non-streaming, journey reconnection, and cache invalidation), agent registry CRUD operations, evaluation result retrieval, tenant-scoped model listing, and health/root service metadata. Acts as the entry-point boundary that wires incoming HTTP requests to underlying services (journey builder, agent registry, evaluation, semantic cache) with tenant-based authentication via `auth` dependencies.

## `ai/llm integration hub — shared domain models for multi-tenant agent orchestration, chat completion, workflow planning, and agent-to-agent protocol`

Modules participating in the 'ai/llm integration hub — shared domain models for multi-tenant agent orchestration, chat completion, workflow planning, and agent-to-agent protocol' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/models`

**Capabilities (1):**

- **models** — This module defines the Pydantic data models and enumerations that form the shared schema layer for the AI integration hub. It covers tenant configuration, chat completion requests/responses, agent registry lifecycle, Agent-to-Agent (A2A) protocol messaging and discovery, context builder retrieval configuration, workflow planning and execution, and evaluation results. As an isolated module in the graph, it acts as a foundational contracts library defining the vocabulary of the system without importing from other internal modules.

## `ai/llm integration infrastructure — shared utilities for streaming responses, agent skill loading, event lifecycle tracking, and journey-building orchestration`

Modules participating in the 'ai/llm integration infrastructure — shared utilities for streaming responses, agent skill loading, event lifecycle tracking, and journey-building orchestration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/helpers`

**Capabilities (1):**

- **helpers** — Provides a collection of cross-cutting helper utilities for the AI integration hub, including Claude Agent Skill loading with YAML front-matter parsing and hot-reload (`ClaudeSkillLoader`), standardized event lifecycle construction and mapping (`EventBuilder`, `EventMapper`), stateless journey/step context parsing from conversation history (`JourneyContextTracker`), consistent metadata dictionary generation (`MetadataBuilder`), SSE stream response construction and enrichment for LLM outputs (`StreamResponseBuilder`), and a CLI tool for populating marketplace info in the agent registry database (`MarketplaceInfoPopulator`). The package's `__init__` primarily re-exports `stream_response_builder` as its headline public surface, while the other helpers are imported directly by consumers.

## `ai/llm integration platform — a multi-tenant hub orchestrating chat, model evaluation, and agent execution services`

Modules participating in the 'ai/llm integration platform — a multi-tenant hub orchestrating chat, model evaluation, and agent execution services' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub`

**Capabilities (1):**

- **reinvention_ai_integration_hub** — Serves as the top-level package for the Reinvention AI Integration Hub, providing the FastAPI application entry point (`app.py`) that wires together the web server: registering routers for chat, evaluation, health, models, and agents; mounting a nested `execution_service.app`; configuring CORS middleware, static files, and exception handlers; and managing startup/shutdown lifecycle including Alembic database migrations and initialization of the execution service client, agent registry, and Redis LLM cache. The module is listed as isolated in the dependency graph, so it acts as the standalone composition root that assembles routers, services, and tenant database configuration into a runnable web service.

## `ai/llm prompt engineering for an integration hub covering agent selection, user journey synthesis, skill inference, and content summarization`

Modules participating in the 'ai/llm prompt engineering for an integration hub covering agent selection, user journey synthesis, skill inference, and content summarization' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/prompts`

**Capabilities (1):**

- **prompts** — This module centralizes prompt templates and prompt-generation utilities for the Reinvention AI Integration Hub, organizing them by functional area: agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. It acts as a namespace package exposing these submodules via its `__init__.py`, though most submodules are currently placeholders awaiting implementation. The module is isolated in the dependency graph (no fan-in or fan-out), suggesting it is either not yet wired into consumers or is intended to be imported ad-hoc by higher-level AI orchestration components.

## `api gateway / connector governance and policy enforcement`

Modules participating in the 'api gateway / connector governance and policy enforcement' domain.

**Modules in this context:**

- `spikes/HUB-006/gateway`

**Capabilities (1):**

- **gateway** — Provides a governed entry point for connector invocations, orchestrating the request lifecycle including residency and authorization policy checks, authentication shim integration, connector execution, response filtering, and audit logging. This module is isolated in the dependency graph and serves as the top-level gateway composition point within the HUB-006 spike.

## `api testing / marketplace integration and secrets management`

Modules participating in the 'api testing / marketplace integration and secrets management' domain.

**Modules in this context:**

- `bruno-collection/Marketplace API`

**Capabilities (1):**

- **Marketplace API** — Provides a Postman collection for testing the Marketplace API, specifically a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details from AWS Secrets Manager via MCP (Model Context Protocol). This module is isolated from the rest of the codebase and serves as a standalone API testing artifact for developers or QA to exercise marketplace secret-fetching endpoints.

## `api testing / workflow execution service configuration`

Modules participating in the 'api testing / workflow execution service configuration' domain.

**Modules in this context:**

- `bruno-collection/Execution Service/environments`

**Capabilities (1):**

- **environments** — Provides Bruno environment configuration for local development of the Execution Service, defining variables like `BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `token`, and `journey_id` that are referenced by Bruno API request collections when targeting a local environment. This module is isolated with no inter-module dependencies in the graph.

## `authorization / policy enforcement (development configuration)`

Modules participating in the 'authorization / policy enforcement (development configuration)' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs/opa`

**Capabilities (1):**

- **opa** — Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike environment. Contains a permissive `policy.rego` that unconditionally sets `allow` to true, intended for local development where authorization enforcement is bypassed. This module is isolated in the dependency graph and is consumed at runtime by an OPA agent rather than through code imports.

## `backend application package scaffolding`

Modules participating in the 'backend application package scaffolding' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app`

**Capabilities (1):**

- **Marks the backend `app` directory as a Python package for the HUB-001 spike** — Marks the backend `app` directory as a Python package for the HUB-001 spike. Currently an empty initializer with no exported symbols, package-level initialization logic, or dependency relationships to other modules in the graph.

## `backend service configuration for an mcp/kafka-based integration hub (hub-001 spike)`

Modules participating in the 'backend service configuration for an mcp/kafka-based integration hub (hub-001 spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/core`

**Capabilities (1):**

- **core** — Provides core application configuration for the backend service by exposing a `Settings` class that reads environment variables to configure MCP server URLs (ART, GenWizard, SynOps), Kafka bootstrap servers, schema registry, and feature flags. Serves as the centralized configuration layer for the backend app, though currently isolated with no tracked intra-project consumers in the dependency graph.

## `ci/cd infrastructure for integration hub deployment`

Modules participating in the 'ci/cd infrastructure for integration hub deployment' domain.

**Modules in this context:**

- `.github/workflows`

**Capabilities (1):**

- **workflows** — Defines GitHub Actions CI/CD workflow configuration for the Integration Hub application. The active workflow (`build-integration-hub.yml`) delegates to a reusable external Python build/publish workflow (`Accenture-NEU/312826_ci-cd/.github/workflows/py-build-publish.yml@dev`) to build Docker images, package Kubernetes manifests, and publish artifacts to AWS ECR and S3. An archived legacy workflow (`integrationhub.yml.old`) previously handled combined build-and-deploy to EKS but has been superseded. This module is isolated with no in-repo code dependencies.

## `compliance/audit logging for a distributed integration hub`

Modules participating in the 'compliance/audit logging for a distributed integration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/audit`

**Capabilities (1):**

- **audit** — Provides a centralized audit logging service for the HUB-006 spike, capturing and categorizing events across multiple system boundaries (hub, gateway, policy, shim, connector, secrets, residency) to support regulatory compliance, distributed tracing, and evidence generation. This module is currently isolated with no intra-project dependencies or consumers in the graph.

## `connector configuration / authentication and access-control management (hub-006 spike)`

Modules participating in the 'connector configuration / authentication and access-control management (hub-006 spike)' domain.

**Modules in this context:**

- `spikes/HUB-006/config`

**Capabilities (1):**

- **config** — Provides centralized configuration management for connectors, loading and exposing connector configurations, filtering rules, and JWKS data from JSON files. Acts as a single source of truth for authentication strategies, filtering rules, rate limits, and operational permissions. The module is currently isolated with no intra-project fan-in or fan-out, suggesting it is a self-contained spike component.

## `data persistence / repository layer for an ai agent integration hub (multi-tenant agent registry, tenant configuration, and workflow orchestration state)`

Modules participating in the 'data persistence / repository layer for an ai agent integration hub (multi-tenant agent registry, tenant configuration, and workflow orchestration state)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/repositories`

**Capabilities (1):**

- **repositories** — Provides the data-access layer for the integration hub, implementing the repository pattern over domain entities (agent registry, tenant configuration, and workflows). It abstracts persistence concerns behind clean interfaces, supporting multiple backends: JSON-file mock mode and PostgreSQL for agents, pluggable adapters via a factory for tenant configs, and SQLAlchemy ORM for workflows. The `WorkflowRepository` protocol defines the contract for workflow storage, while concrete classes handle CRUD operations, filtering, and mapping between records and domain models.

## `database migration tooling / devops`

Modules participating in the 'database migration tooling / devops' domain.

**Modules in this context:**

- `scripts`

**Capabilities (1):**

- **Provides standalone operational/maintenance scripts for the project** — Provides standalone operational/maintenance scripts for the project. Currently contains a single utility, `check_migration_state.py`, which validates that the database's current Alembic migration revision matches the latest head revision defined in the migration scripts, useful for deployment health checks and CI verification. The module is isolated in the dependency graph, indicating it is invoked directly (e.g., via CLI or CI) rather than imported by other application modules.

## `database migrations / environment bootstrap seed data for a multi-tenant ai agent platform`

Modules participating in the 'database migrations / environment bootstrap seed data for a multi-tenant ai agent platform' domain.

**Modules in this context:**

- `migrations/seed_data/demo01`

**Capabilities (1):**

- **demo01** — Provides static JSON seed data for the demo01 environment, defining initial agent specifications (orchestrator, architect, and other specialized agents with URLs, capabilities, runtime configs, and auth settings) and tenant-specific configurations (LLM cache, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models). This module is isolated in the dependency graph, serving as input data consumed by migration or bootstrap tooling to populate a demo environment.

## `database migrations / environment seeding for a multi-tenant agentic ai platform`

Modules participating in the 'database migrations / environment seeding for a multi-tenant agentic ai platform' domain.

**Modules in this context:**

- `migrations/seed_data/demo02`

**Capabilities (1):**

- **demo02** — Provides static JSON seed data for the demo02 environment, defining initial agent configurations (capabilities, endpoints, runtime parameters, credentials) and tenant configurations (LLM cache options, MCP server endpoints, fallback behavior, agentic mode, allowed models) used to bootstrap the system during migrations. This module is isolated with no code-level dependencies and is consumed by migration/seeding tooling at runtime.

## `database schema and seed-data migrations for a multi-tenant llm integration hub`

Modules participating in the 'database schema and seed-data migrations for a multi-tenant llm integration hub' domain.

**Modules in this context:**

- `migrations/versions`

**Capabilities (1):**

- **Contains the Alembic migration revision chain for the Integration Hub database** — Contains the Alembic migration revision chain for the Integration Hub database. The baseline migration (`0001`) creates the core `ih_tenant_configs` and `agent_registry` tables with their indexes, and `0002` seeds them from JSON seed files with environment-variable placeholder expansion. Subsequent revisions incrementally evolve tenant configuration (Redis URL, `llm_cache_config` semantic cache/rerank/embedding settings, semantic cache tuning thresholds, allowed_models pruning) and agent registry entries (input/output schemas and HTTP timeout/enabled flags for `codebuilder-009`, `deployer-010`, and the reverse-engineering agent). This module is graph-isolated and is executed by the Alembic CLI rather than imported by application code.

## `database schema management / devops tooling`

Modules participating in the 'database schema management / devops tooling' domain.

**Modules in this context:**

- `migrations`

**Capabilities (1):**

- **migrations** — Provides the Alembic database migration infrastructure for the project, including the migration environment configuration (`env.py`) that supports both offline SQL script generation and online direct-connection migration modes, a Mako template (`script.py.mako`) for scaffolding new revision scripts, and developer documentation (`README.md`) describing migration workflows, seed data management, and common Alembic commands. This module is a standalone operational/tooling component isolated from the runtime application graph, though its `env.py` pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database` to align migrations with the app's schema.

## `deployment / infrastructure configuration for integration-hub`

Modules participating in the 'deployment / infrastructure configuration for integration-hub' domain.

**Modules in this context:**

- `deploy`

**Capabilities (1):**

- **Provides the Kubernetes deployment configuration (`values** — Provides the Kubernetes deployment configuration (`values.yaml`) for the integration-hub application, mapping environment variables from environment configs, AWS SSM Parameter Store, and local defaults for development. This module is isolated in the dependency graph and serves as deployment/infrastructure configuration rather than application code.

## `developer tooling / contributor guidelines`

Modules participating in the 'developer tooling / contributor guidelines' domain.

**Modules in this context:**

- `.github/instructions`

**Capabilities (1):**

- **Holds project-level coding instruction files (e** — Holds project-level coding instruction files (e.g., `coding.instructions.md`) that guide contributor and AI-assistant behavior, such as discouraging unsolicited documentation creation and requiring changes to be driven by explicit requirements. This module is isolated in the dependency graph and functions purely as human/AI-facing guidance rather than executable code.

## `developer tooling / local environment orchestration`

Modules participating in the 'developer tooling / local environment orchestration' domain.

**Modules in this context:**

- `spikes/SHARED-002`
- `spikes/SHARED-002/scripts`

**Capabilities (2):**

- **Provides cross-platform convenience scripts (`run_local** — Provides cross-platform convenience scripts (`run_local.ps1` for Windows PowerShell and `run_local.sh` for Unix shells) that bootstrap the SHARED-002 spike's local development environment by navigating to the project root and invoking `docker compose up --build` to build and start the containerized stack. The module is isolated in the dependency graph, serving purely as developer-facing tooling with no code-level consumers.
- **SHARED-002** — Provides a self-contained local development environment spike (SHARED-002) that orchestrates the full application stack via Docker Compose. It stands up the Hub and Memory services alongside supporting infrastructure — PostgreSQL, Redis, Kafka, Temporal, Qdrant, OPA, and Keycloak — configuring networking, volumes, and inter-service dependencies so developers can run integrated workflows locally. This module is isolated in the dependency graph, functioning as tooling/scaffolding rather than production code consumed by other modules.

## `devops environment provisioning / multi-tenant agent platform seed data`

Modules participating in the 'devops environment provisioning / multi-tenant agent platform seed data' domain.

**Modules in this context:**

- `migrations/seed_data/devops11`

**Capabilities (1):**

- **Provides static JSON seed data for initializing the `devops11` environment** — Provides static JSON seed data for initializing the `devops11` environment. Contains bootstrap definitions for specialized agents (orchestrator, architect, developer, tester, ops) with their capabilities, endpoints, and runtime settings, along with tenant-level configurations covering LLM caching, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. This module is isolated in the dependency graph and is consumed by external migration or seeding tooling rather than importing from other modules.

## `distributed agent-to-agent (a2a) protocol communication and agent discovery/matching`

Modules participating in the 'distributed agent-to-agent (a2a) protocol communication and agent discovery/matching' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching/a2a`

**Capabilities (1):**

- **a2a** — Implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem, providing three cooperating components: a `discovery_service` that exposes FastAPI endpoints for advertising and discovering agent cards from the registry, an `A2AClientAgent` that delegates tasks to remote agents based on requirements and tracks their lifecycle, and an `A2ASDKAdapter` that bridges the project's internal A2A protocol types with the official `a2a-sdk` types for interoperability. The module appears isolated in the current dependency graph but internally composes registry lookups, HTTP-based task delegation, and SDK type conversion into a unified agent-to-agent communication layer.

## `durable workflow orchestration for ai journey/plan execution with human-in-the-loop review`

Modules participating in the 'durable workflow orchestration for ai journey/plan execution with human-in-the-loop review' domain.

**Modules in this context:**

- `src/execution_service/executor/temporal`

**Capabilities (1):**

- **temporal** — This module implements the Temporal-based execution backend for the execution service, orchestrating durable, long-running journey plan executions via Temporal workflows and activities. It provides the main `JourneyExecutionWorkflow` for DAG-based, parallel step execution with human-in-the-loop (HITL) gates, a `PlanningWorkflow` for managing multi-stage planning lifecycles (THINKING → PLAN_READY → APPROVED → COMPLETE), and the `resolve_and_execute_step` activity that resolves agents from a registry and executes steps with tool-result streaming back to the parent workflow via signals. Supporting components include a domain-specific `ExecutorTemporalClient` (extending a generic Temporal service client) for starting/signaling/querying workflows, an `EmbeddedTemporalWorker` providing per-tenant task-queue isolation inside the ih-server process, a `TemporalExecutionStreamHelper` that bridges workflow events to SSE streams, and internal helpers for DAG construction/cycle detection (`dag_utils`), HITL signal handling (`HITLHandler`), tool/step execution orchestration with retries and cascade-skip (`ToolExecutionHandler`), and retryability classification (`errors`). The package uses lazy imports in `__init__.py` to avoid pulling problematic dependencies during worker validation.

## `enterprise ai assistant / agent orchestration — integration hub journey builder, itsm automation, and enterprise transformation planning`

Modules participating in the 'enterprise ai assistant / agent orchestration — integration hub journey builder, itsm automation, and enterprise transformation planning' domain.

**Modules in this context:**

- `skills`

**Capabilities (1):**

- **skills** — This module contains markdown-based skill specification and prompt documents that define the behavior, rules, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder platform. It houses declarative specs for multiple assistant personas including ASK MODE (enterprise Q&A), ITSM Engineering (ServiceNow incident resolution), Journey Builder variants (deterministic, non-deterministic, UMP/Reinvention), a planning orchestrator SSE protocol reference, and general skills documentation. Each file prescribes conversation rules, intent classification, MCP tool usage, execution modes (plan-only vs execute), phase/step formatting, EXECUTION_PAYLOAD JSON contracts, and human-in-the-loop approval gates. The module is isolated in the dependency graph — it provides prompt/skill assets rather than importable code, likely consumed at runtime by an external agent framework not represented in the graph.

## `enterprise integration / api gateway (integration hub connecting salesforce, servicenow, zendesk with policy, auth, and pii controls)`

Modules participating in the 'enterprise integration / api gateway (integration hub connecting salesforce, servicenow, zendesk with policy, auth, and pii controls)' domain.

**Modules in this context:**

- `spikes/HUB-006`

**Capabilities (1):**

- **HUB-006** — Provides a Docker-based deployment and testing harness for the HUB-006 Integration Hub spike. It packages the `hub.integration_hub` service via `Dockerfile` and orchestrates it alongside a test service through `docker-compose.yml`, with `.env.example`, `.dockerignore`, and `.gitignore` supporting configuration and hygiene. The `run_tests.py` script drives integration test suites for Salesforce, ServiceNow, and Zendesk connectors (composing the `tests` module) and emits audit reports, while `sequencediagram.md` and `shim.drawio` document the end-to-end request flow across the Integration Hub, Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

## `enterprise integration security / api gateway testing for saas connectors (salesforce, servicenow, zendesk)`

Modules participating in the 'enterprise integration security / api gateway testing for saas connectors (salesforce, servicenow, zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006/tests`

**Capabilities (1):**

- **tests** — Provides the unittest-based test suite for the HUB-006 spike, validating the security architecture across the Hub/Gateway/Shim layers. Covers token exchange isolation, OPA policy enforcement, PII/sensitive data filtering, audit trail logging, data residency enforcement, threat detection (SQL injection, XSS, path traversal, rate limiting), and connector-specific integrations for Salesforce (OAuth password), ServiceNow (API key), and Zendesk (OAuth 2.0 JWT Bearer). The module is isolated in the dependency graph, standalone verification for the spike.

## `enterprise saas integration hub / third-party connector framework (crm, itsm, customer support)`

Modules participating in the 'enterprise saas integration hub / third-party connector framework (crm, itsm, customer support)' domain.

**Modules in this context:**

- `spikes/HUB-006/connectors`

**Capabilities (1):**

- **connectors** — This module packages three mock enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk) for the HUB-006 spike, providing a unified entry point for simulated third-party integrations. Each connector emulates its respective platform's API surface (CRM operations, ITSM incidents/change requests, support tickets/users) with hardcoded test data including PII, and enforces token-based authentication while emitting audit events for every operation. The module is isolated in the dependency graph, indicating it is a self-contained proof-of-concept scaffolding not yet wired into other components.

## `environment seed data / configuration for multi-agent tenant platform (dev01)`

Modules participating in the 'environment seed data / configuration for multi-agent tenant platform (dev01)' domain.

**Modules in this context:**

- `migrations/seed_data/dev01`

**Capabilities (1):**

- **dev01** — Holds JSON seed data for the dev01 development environment, providing initial configuration for agents (orchestrator, architect, implementation, testing, deployment, monitoring) and tenant setup (ihtenant1) including LLM cache, MCP server endpoints, and allowed models. This module is isolated in the dependency graph and is consumed externally by migration/seeding tooling rather than imported by other code modules.

## `environment seeding / multi-tenant agent platform configuration (uat deployment)`

Modules participating in the 'environment seeding / multi-tenant agent platform configuration (uat deployment)' domain.

**Modules in this context:**

- `migrations/seed_data/uat01`

**Capabilities (1):**

- **uat01** — Provides environment-specific seed data (JSON fixtures) for the `uat01` deployment, defining initial agent registrations (orchestrator, architect, developer, tester, devops) with their capabilities, endpoints, runtime parameters, and credentials, along with tenant configuration defaults such as LLM cache settings, MCP server endpoints, fallback agent behavior, agentic mode, and allowed AI models. This module is a data-only artifact consumed by migration/seeding tooling to bootstrap the uat01 environment.

## `event streaming / kafka infrastructure provisioning for a manifest-events pipeline`

Modules participating in the 'event streaming / kafka infrastructure provisioning for a manifest-events pipeline' domain.

**Modules in this context:**

- `spikes/HUB-004/scripts`

**Capabilities (1):**

- **scripts** — Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure: `create_topics.sh` creates and lists the `skyhigh.manifest.events.v1` Kafka topic (via `docker exec` or local `kafka-topics`), and `register_schemas.sh` registers the Avro schema `manifest_event.avsc` under the subject `skyhigh.manifest.events.v1-value` in a Schema Registry via curl. This module is isolated in the dependency graph and functions as a standalone setup/tooling directory.

## `event streaming / message publishing for a manifest-tracking domain (journey and step lifecycle events)`

Modules participating in the 'event streaming / message publishing for a manifest-tracking domain (journey and step lifecycle events)' domain.

**Modules in this context:**

- `spikes/HUB-004/producer`

**Capabilities (1):**

- **producer** — Provides a Kafka producer component for emitting manifest events (journey and step events) to a Kafka topic using Avro serialization with schema registry integration. It handles Avro schema loading, message key generation, payload normalization, and delivery callbacks. This module appears isolated in the dependency graph (no fan-in/fan-out captured), suggesting it is a standalone spike component that internally references a `kafka.config` module for configuration.

## `event-driven messaging / control tower manifest event pipeline`

Modules participating in the 'event-driven messaging / control tower manifest event pipeline' domain.

**Modules in this context:**

- `spikes/HUB-004/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-004 Kafka spike, verifying that the manifest event producer and Control Tower consumer correctly publish, consume, preserve correlation IDs, and meet latency SLAs. This module is isolated in the dependency graph and exists purely as a test harness for the spike's Kafka components.

## `event-driven messaging / kafka event publishing infrastructure`

Modules participating in the 'event-driven messaging / kafka event publishing infrastructure' domain.

**Modules in this context:**

- `event-library/src/event_library`

**Capabilities (1):**

- **event_library** — Provides a Kafka-based event publishing library that emits CloudEvents-compliant, contextually enriched events to Kafka topics. It exposes a high-level `send_event` helper that composes an `EventContext` (with tenant/user info from JWT and OpenTelemetry tracing metadata) with a payload, wraps them into a `KafkaEvent`, and dispatches through a singleton `KafkaPublishService` that manages producer lifecycle, topic derivation from event types, and asynchronous publishing. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. As an isolated module, it is intended to be imported by other services needing standardized event emission.

## `event-driven messaging / kafka infrastructure spike for manifest event streaming`

Modules participating in the 'event-driven messaging / kafka infrastructure spike for manifest event streaming' domain.

**Modules in this context:**

- `spikes/HUB-004`

**Capabilities (1):**

- **HUB-004** — Isolated spike (HUB-004) exploring integration of a Kafka event backbone for manifest-based event streaming. Provides local infrastructure via Docker Compose (Kafka, Zookeeper, Schema Registry, Kafka UI), a centralized `KafkaConfig` for environment-driven settings, Python dependencies for Avro-serialized producers, and design documentation (`README.md`, `TOPIC_DESIGN.md`) covering topic layout, partitioning by manifest ID, correlation ID tracking, and migration away from plan-based topics. Not imported by other modules — serves as a prototyping and reference sandbox.

## `event-driven messaging / observability testing`

Modules participating in the 'event-driven messaging / observability testing' domain.

**Modules in this context:**

- `event-library/tests`

**Capabilities (1):**

- **tests** — Provides the unit test suite for the `event_library` module, exercising the `send_event` functionality end-to-end. Tests cover event emission, envelope schema validation, JWT-based context enrichment, OpenTelemetry trace propagation, and `EventContext` sanitization. The module is isolated in the dependency graph (no fan-in or fan-out to other internal modules), consistent with a test-only package that imports `event_library` as its subject under test.

## `event-driven orchestration / control tower manifest event consumption (kafka + avro messaging)`

Modules participating in the 'event-driven orchestration / control tower manifest event consumption (kafka + avro messaging)' domain.

**Modules in this context:**

- `spikes/HUB-004/consumer`

**Capabilities (1):**

- **consumer** — Provides a standalone Kafka consumer for the Control Tower spike (HUB-004) that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches journey and step events from compiled manifests through configurable handlers. This module is isolated in the dependency graph (no internal fan-in or fan-out), indicating it operates as a self-contained spike/prototype for consuming manifest events.

## `event-driven workflow / journey orchestration and tracking`

Modules participating in the 'event-driven workflow / journey orchestration and tracking' domain.

**Modules in this context:**

- `spikes/HUB-004/schemas`

**Capabilities (1):**

- **schemas** — Defines Avro schema contracts for event records used in the HUB-004 spike, including journey-level events (`JourneyEvent`), step-level workflow events (`StepEvent`), and a unified `ManifestEvent` schema that combines both journey and step event data. These schemas establish the data structure and serialization format for correlated event tracking across a workflow/journey system. The module is isolated in the dependency graph, functioning as a standalone contract definition consumed externally (e.g., by producers/consumers or code generators).

## `identity & access management (authentication/authorization via keycloak/oidc)`

Modules participating in the 'identity & access management (authentication/authorization via keycloak/oidc)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/auth`

**Capabilities (1):**

- **auth** — Provides authentication and authorization services for the integration hub, centered on Keycloak/OIDC integration. Handles JWT token validation (RS256 with JWKS caching), OAuth 2.0 Token Exchange (RFC 8693), role-based access control decisions, and exposes a FastAPI dependency (`get_token_claims`) that extracts `TokenClaims` (realm, user info) from bearer tokens and seeds request context for event emission/tracing. The `__init__.py` aggregates the submodules into a unified `auth` namespace for consumers.

## `infrastructure / deployment configuration for workflow orchestration`

Modules participating in the 'infrastructure / deployment configuration for workflow orchestration' domain.

**Modules in this context:**

- `spikes/HUB-001/helm`

**Capabilities (1):**

- **helm** — Provides Helm chart values configuration for deploying a Temporal workflow engine instance backed by Cassandra persistence, including UI setup and multi-tenant namespace configuration. This is an isolated infrastructure/deployment module scoped to the HUB-001 spike, intended to be consumed by Helm at deploy time rather than by other code modules.

## `infrastructure/dependency management for a web services spike`

Modules participating in the 'infrastructure/dependency management for a web services spike' domain.

**Modules in this context:**

- `spikes/SHARED-002/services`

**Capabilities (1):**

- **services** — Declares Python runtime dependencies for the SHARED-002 spike's services component, pinning minimum versions of `fastapi`, `uvicorn`, `httpx`, and `pydantic`. This module currently contains only a requirements manifest and is isolated in the dependency graph, serving as environment/setup scaffolding rather than executable code.

## `integration hub — internal developer/qa documentation`

Modules participating in the 'integration hub — internal developer/qa documentation' domain.

**Modules in this context:**

- `docs`

**Capabilities (1):**

- **docs** — Houses project documentation and architectural references for the Integration Hub system, including a DrawIO architecture diagram, a comprehensive architecture overview covering request processing and streaming flows, Marketplace agent authentication (OBO token exchange) documentation, and a QA handover guide for the reverse-engineering repo-analysis flow. This module is isolated in the dependency graph and serves purely as human-readable reference material rather than executable code.

## `journey compilation and execution orchestration (rest api benchmark spike vs. mcp)`

Modules participating in the 'journey compilation and execution orchestration (rest api benchmark spike vs. mcp)' domain.

**Modules in this context:**

- `spikes/HUB-002/rest-api`

**Capabilities (1):**

- **rest-api** — Implements a standalone FastAPI-based REST API server for the HUB-002 spike, exposing endpoints to compile journey definitions and run/monitor their asynchronous execution. It exists as a latency benchmark counterpart to an MCP server implementation, sharing components like `schemas` and `session_manager` with the MCP variant. The module is isolated in the dependency graph, indicating it's a self-contained spike/prototype rather than a component consumed by other modules.

## `journey manifest compilation and validation testing (workflow/dsl compiler tooling)`

Modules participating in the 'journey manifest compilation and validation testing (workflow/dsl compiler tooling)' domain.

**Modules in this context:**

- `spikes/HUB-003/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the HUB-003 spike's journey manifest compiler, validating both positive cases (compiling and validating all example manifests) and negative cases (rejecting invalid manifests with duplicate step IDs, invalid references, missing fields, etc.). Also includes a CLI tool (`test_manifest.py`) for ad-hoc validation and compilation of manifests with text or JSON output. The module is isolated in the dependency graph and exercises the `compiler.validator` and `compiler.compiler` components.

## `journey/workflow orchestration exposed via mcp tooling`

Modules participating in the 'journey/workflow orchestration exposed via mcp tooling' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-server`

**Capabilities (1):**

- **mcp-server** — Implements a standalone MCP (Model Context Protocol) server that compiles, executes, and tracks journey scripts. The module exposes tools for validating journey definitions (`journey_compile`), running them with progress streaming (`journey_run`), and querying execution state (`journey_status`), with an in-memory `SessionManager` maintaining thread-safe lifecycle state for journeys and runs. Packaged as a Dockerized Python 3.12 service on port 8126, it is isolated with no intra-repo dependencies per the graph.

## `journey/workflow request configuration fixtures for a multi-tenant system`

Modules participating in the 'journey/workflow request configuration fixtures for a multi-tenant system' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs`

**Capabilities (1):**

- **configs** — Holds sample JSON configuration files used as fixtures for the SHARED-002 spike, illustrating the expected shape of a journey request (tenant identifier, action type, and payload). This module is isolated in the dependency graph and serves purely as static input data for local testing or demonstration.

## `kafka-based event streaming infrastructure for ai services`

Modules participating in the 'kafka-based event streaming infrastructure for ai services' domain.

**Modules in this context:**

- `event-library`

**Capabilities (1):**

- **event-library** — Packages and documents the `reinvention-ai-kafka` library, which provides Kafka producer and consumer functionality for AI event-driven workflows. This directory contains only project-level metadata (pyproject.toml) and documentation (README.md) describing installation, usage, configuration via environment variables, and the overall structure of the Kafka event library. It is an isolated module with no in-repo dependents or dependencies according to the graph.

## `kubernetes deployment / devops configuration for the integration-hub service`

Modules participating in the 'kubernetes deployment / devops configuration for the integration-hub service' domain.

**Modules in this context:**

- `k8s`

**Capabilities (1):**

- **k8s** — Provides the top-level Kustomize configuration for deploying the integration-hub application to Kubernetes. It aggregates resources from a `base` overlay and pins the container image (`reinvention-ai/integration-hub:latest`) used by the deployment. This module is isolated in the code dependency graph — it is consumed by Kubernetes tooling (kubectl/kustomize) rather than by other code modules.

## `kubernetes deployment / infrastructure configuration`

Modules participating in the 'kubernetes deployment / infrastructure configuration' domain.

**Modules in this context:**

- `k8s/overlays/development`

**Capabilities (1):**

- **development** — Provides the Kustomize overlay for the development environment of the integration-hub service, layering environment-specific patches (reduced replica counts, development-appropriate resource limits, and HPA scaling parameters) on top of the base Kubernetes manifests. It is an isolated deployment configuration module with no code-level dependencies.

## `kubernetes deployment / infrastructure-as-code for an integration-hub api service`

Modules participating in the 'kubernetes deployment / infrastructure-as-code for an integration-hub api service' domain.

**Modules in this context:**

- `k8s/base`

**Capabilities (1):**

- **base** — Provides the base Kustomize manifest set for deploying the integration-hub application to Kubernetes. It bundles all core resources — Namespace, ServiceAccount, ConfigMap, Secret, Deployment, Service, Ingress, HorizontalPodAutoscaler, and PodDisruptionBudget — under a single `kustomization.yaml` so downstream overlays can compose environment-specific deployments. It defines runtime configuration (env vars, secrets), workload topology (replicas, resource limits, pod anti-affinity), external exposure via nginx Ingress, autoscaling between 2–10 replicas on CPU/memory, availability guarantees during voluntary disruptions, and Prometheus scrape annotations for observability. As an isolated module (no fan-in/fan-out in the graph), it is consumed by Kustomize overlays rather than by other source modules.

## `kubernetes deployment / infrastructure-as-code for the integration-hub service`

Modules participating in the 'kubernetes deployment / infrastructure-as-code for the integration-hub service' domain.

**Modules in this context:**

- `k8s/overlays/performance`

**Capabilities (1):**

- **performance** — Provides a Kustomize overlay for performance/production-tier deployment of the `integration-hub` service, layering environment-specific patches on top of the base Kubernetes manifests. It scales the deployment to 3 replicas with elevated CPU/memory limits, configures a HorizontalPodAutoscaler with 3-10 replica bounds and utilization targets, and enforces a PodDisruptionBudget to maintain availability during voluntary disruptions. This overlay is self-contained (no inter-module dependencies in the graph) and is consumed directly by `kubectl`/`kustomize` tooling rather than other code modules.

## `kubernetes deployment / production infrastructure configuration for integration-hub`

Modules participating in the 'kubernetes deployment / production infrastructure configuration for integration-hub' domain.

**Modules in this context:**

- `k8s/overlays/production`

**Capabilities (1):**

- **production** — Provides the Kustomize production overlay for the integration-hub Kubernetes deployment, layering environment-specific patches over the base manifests. It scales the deployment to 4 replicas with increased CPU/memory limits, configures the HorizontalPodAutoscaler to scale between 4 and 10 replicas, and enforces a PodDisruptionBudget requiring at least 2 available pods to guarantee high availability during voluntary disruptions.

## `kubernetes deployment configuration / devops for the integration-hub service test environment`

Modules participating in the 'kubernetes deployment configuration / devops for the integration-hub service test environment' domain.

**Modules in this context:**

- `k8s/overlays/test`

**Capabilities (1):**

- **test** — Provides the Kustomize overlay for the test environment of the integration-hub service, layering environment-specific patches onto the base Kubernetes manifests. It scales the Deployment to 2 replicas with moderate resource limits and constrains the HorizontalPodAutoscaler to a 2–5 pod range suitable for test workloads. This overlay is isolated in the module graph and is consumed directly by Kustomize/CD tooling rather than other code modules.

## `kubernetes deployment configuration / sandbox environment provisioning for integration-hub`

Modules participating in the 'kubernetes deployment configuration / sandbox environment provisioning for integration-hub' domain.

**Modules in this context:**

- `k8s/overlays/sandbox`

**Capabilities (1):**

- **sandbox** — Provides the Kustomize sandbox overlay for the integration-hub Kubernetes deployment, patching base resources with sandbox-appropriate settings such as a single replica, reduced resource limits, and constrained HPA scaling (1-3 replicas) with specific CPU/memory utilization targets. This module is isolated in the dependency graph and consumes only base Kubernetes resources referenced by its `kustomization.yaml`.

## `litellm service test result artifacts (performance, tenant access control, and throttling validation)`

Modules participating in the 'litellm service test result artifacts (performance, tenant access control, and throttling validation)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/output`

**Capabilities (1):**

- **output** — Stores JSON test output artifacts produced by the LiteLLM service test suite, capturing historical results from benchmark and validation runs — including SDK-vs-proxy performance comparisons, multi-model summarization metrics, tenant-based access restriction validations, and rate limiting/throttling tests. This module is isolated in the dependency graph, serving purely as a persisted results directory for post-hoc inspection and regression tracking rather than exposing any code API.

## `llm inference / ai model integration`

Modules participating in the 'llm inference / ai model integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/client`

**Capabilities (1):**

- **client** — Provides a unified client facade for LiteLLM model inference within the integration hub, exposing a single entry point that can route requests through either an SDK-based or proxy-based connector. Supports completion, streaming, model discovery, and runtime connector switching. Currently isolated in the dependency graph (no intra-project fan-in or fan-out), so it operates as a standalone client module intended to be consumed by higher-level services.

## `llm proxy / multi-provider ai model gateway infrastructure`

Modules participating in the 'llm proxy / multi-provider ai model gateway infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/server`

**Capabilities (1):**

- **server** — This module packages the runtime for a local LiteLLM proxy server used by the integration hub. It bundles a `config.yaml` describing the `model_list` of supported providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI) and a `start_server.py` script that ensures dependencies are installed, loads environment variables from a `.env` file, and launches the LiteLLM proxy with CLI-configurable parameters. It is currently isolated in the dependency graph (no fan-in/fan-out), functioning as a standalone entrypoint for spinning up the proxy independently of the rest of the hub.

## `llm service integration testing and benchmarking (multi-tenant ai gateway qa)`

Modules participating in the 'llm service integration testing and benchmarking (multi-tenant ai gateway qa)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test`

**Capabilities (1):**

- **test** — Provides a test/benchmark suite for the LiteLLM service, exercising the `LiteLLMClient` through both SDK and Proxy connectors. It contains scripts that compare SDK-vs-Proxy performance, validate multi-model routing via the proxy, verify per-tenant access restrictions, stress-test rate limiting/throttling, and drive transcript summarization workflows. Tests load configuration via `dotenv` and the shared `config` module (its sole graph collaborator) and emit JSON reports capturing metrics, tenant access matrices, and summary outputs.

## `llm/ai integration infrastructure`

Modules participating in the 'llm/ai integration infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

**Capabilities (1):**

- **connectors** — Provides connector implementations for the LiteLLM service, offering two integration modes: direct SDK-based inference via `SDKConnector` (using the `litellm` library with per-provider API key configuration) and remote LiteLLM Proxy Server communication via `ProxyConnector` (using HTTP requests). Both connectors expose chat completion (standard and streaming), model listing, and health/availability operations, giving the parent litellm_service a pluggable choice between local SDK calls and proxy-mediated calls. This module is currently isolated in the dependency graph, so it is a self-contained connector layer awaiting consumers.

## `mcp (model context protocol) server integration testing for journey orchestration`

Modules participating in the 'mcp (model context protocol) server integration testing for journey orchestration' domain.

**Modules in this context:**

- `spikes/HUB-002/tests`

**Capabilities (1):**

- **tests** — Provides an isolated integration test suite for the HUB-002 spike's FastMCP server, exercising journey workflows (compile/run/status), session management (persistence, concurrency, isolation), server connectivity health checks, and comparative latency benchmarking between MCP and REST API implementations. Tests connect to a running MCP server via the fastmcp client, load journey manifests from disk, and report timing statistics including percentiles and overhead calculations.

## `mcp-based journey orchestration / workflow execution client`

Modules participating in the 'mcp-based journey orchestration / workflow execution client' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-client`

**Capabilities (1):**

- **mcp-client** — Provides a standalone MCP (Model Context Protocol) client for loading, compiling, and executing journey manifests with real-time progress streaming. The module reads journey definitions from JSON files, invokes MCP server tools via `fastmcp`, and streams execution updates back to the caller. Packaged as a Dockerized Python 3.12 application, it operates as an isolated spike/prototype (HUB-002) with no in-repo module dependencies, intended to be run against an external MCP server.

## `microservice orchestration / journey request routing`

Modules participating in the 'microservice orchestration / journey request routing' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/hub`

**Capabilities (1):**

- **hub** — Provides a containerized FastAPI-based Hub service that acts as an orchestration layer, receiving journey requests from clients and forwarding them via HTTP to a downstream memory service for persistence. Runs as an isolated microservice (per the graph, no in-repo module dependencies) exposing a REST endpoint on port 8000, deployable via the included Dockerfile with uvicorn hot-reload.

## `model context protocol (mcp) server prototyping / infrastructure spike`

Modules participating in the 'model context protocol (mcp) server prototyping / infrastructure spike' domain.

**Modules in this context:**

- `spikes/HUB-002`

**Capabilities (1):**

- **HUB-002** — Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server, packaged with Docker. Provides container build exclusion rules (`.dockerignore`), a `docker-compose.yml` orchestrating MCP server and client services with health checks, port mappings, and volume mounts, and a README documenting validation results, setup, configuration, testing, deployment, and API reference. This module is isolated in the dependency graph and serves as a standalone exploratory spike rather than a production dependency.

## `multi-region data residency and geographic compliance for user data storage`

Modules participating in the 'multi-region data residency and geographic compliance for user data storage' domain.

**Modules in this context:**

- `spikes/SHARED-001`

**Capabilities (1):**

- **SHARED-001** — This module is a spike prototype (SHARED-001) investigating the Multi-Region Data Residency Pattern, exploring how to architect user data storage across specific geographic regions to satisfy regulatory requirements. It provides project scaffolding including dependency declarations (`requirements.txt`), environment/configuration loading (`config.py`), and a test orchestration entry point (`run_all_tests.py`) that executes region routing, data residency, global metadata, and end-to-end test suites from the `tests` module.

## `multi-region multi-tenant request routing / infrastructure`

Modules participating in the 'multi-region multi-tenant request routing / infrastructure' domain.

**Modules in this context:**

- `spikes/SHARED-001/router`

**Capabilities (1):**

- **router** — Provides tenant-to-region routing logic for a multi-region tenant management system, mapping tenant IDs to their corresponding AWS regions and validating routing configurations. It composes tenant/region configuration data from the `config` module to expose lookup and validation helpers used to route requests across regions.

## `multi-region tenant data management with data residency / sovereignty enforcement`

Modules participating in the 'multi-region tenant data management with data residency / sovereignty enforcement' domain.

**Modules in this context:**

- `spikes/SHARED-001/api`

**Capabilities (1):**

- **api** — Exposes the FastAPI HTTP layer for a multi-region tenant data platform, wiring together region routing, region-specific data stores, residency/enforcement checks, and global metadata lookups into REST endpoints. It composes services from sibling modules (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) and reads runtime settings from the shared `config` module (its sole graph-confirmed dependency) to serve tenant data routing, metadata retrieval, per-region tenant listings, and cross-region access-control tests.

## `multi-region tenant data residency and routing (compliance/infrastructure)`

Modules participating in the 'multi-region tenant data residency and routing (compliance/infrastructure)' domain.

**Modules in this context:**

- `spikes/SHARED-001/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the SHARED-001 spike, validating region-based tenant routing, data residency enforcement, global metadata access, and full end-to-end integration flows. This module is isolated in the dependency graph and exercises the spike's internal components (`router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, `metadata.global_metadata`) via standalone test scripts.

## `multi-tenant / multi-region metadata management`

Modules participating in the 'multi-tenant / multi-region metadata management' domain.

**Modules in this context:**

- `spikes/SHARED-001/metadata`

**Capabilities (1):**

- **metadata** — Provides a global metadata store package for managing tenant configurations across regions. It initializes tenant metadata from configuration data (sourced from the `config` module) and exposes operations for tenant existence checks, region lookups, and configuration updates.

## `multi-tenant agent registry / database infrastructure`

Modules participating in the 'multi-tenant agent registry / database infrastructure' domain.

**Modules in this context:**

- `db_configration`

**Capabilities (1):**

- **db_configration** — Provides database bootstrap and schema definition for a multi-tenant agent orchestration system. Contains the SQL schema defining `ih_tenant_configs` (tenant-specific configuration including caching and workflow settings) and `agent_registry` (agent information with A2A protocol support) tables along with performance indexes, plus a Python setup script that loads environment configuration, creates the PostgreSQL database if missing, applies the schema, and optionally seeds sample data. Operates as an isolated administrative/DevOps module with no runtime dependencies on other modules in the codebase; typically invoked as a standalone CLI utility during deployment or local development setup.

## `multi-tenant ai agent integration hub — configuration and seed data for llm routing, tenant provisioning, and agent marketplace`

Modules participating in the 'multi-tenant ai agent integration hub — configuration and seed data for llm routing, tenant provisioning, and agent marketplace' domain.

**Modules in this context:**

- `config`

**Capabilities (1):**

- **config** — Central repository of static JSON configuration and documentation for the Integration Hub. Holds sample seed data for tenants and agents, LiteLLM per-model parameter compatibility rules, context builder retrieval settings, and an example marketplace agent manifest. These files are consumed by downstream services and spikes — notably the `litellm_service` (for `model_config.json` routing rules), the HUB-006 shim, and multiple SHARED-001 spikes (api, enforcement, metadata, router) — to bootstrap database records, drive LLM routing behavior, and validate agent/tenant schemas.

## `multi-tenant data residency / regional data partitioning`

Modules participating in the 'multi-tenant data residency / regional data partitioning' domain.

**Modules in this context:**

- `spikes/SHARED-001/regions`

**Capabilities (1):**

- **regions** — Provides region-specific mock data stores for a multi-tenant system, with per-region implementations for EU (eu-west-1), US (us-east-1), and AP (ap-south-1) that support storing, retrieving, checking, and listing tenant data. A factory function maps region identifiers to the appropriate store instance, enabling region-based tenant data isolation. This module is isolated in the dependency graph and appears to be a self-contained spike/prototype.

## `multi-tenant data residency and regional access compliance`

Modules participating in the 'multi-tenant data residency and regional access compliance' domain.

**Modules in this context:**

- `spikes/SHARED-001/enforcement`

**Capabilities (1):**

- **enforcement** — Provides region-based access control enforcement for a multi-tenant system, validating that tenants are only accessed from their assigned regions and blocking unauthorized cross-region access attempts. Consumes region configuration via the `config` module and integrates with `router.region_router` to perform tenant-region validation checks.

## `multi-tenant llm proxy / ai integration gateway infrastructure`

Modules participating in the 'multi-tenant llm proxy / ai integration gateway infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service`

**Capabilities (1):**

- **litellm_service** — Packages and deploys a self-contained LiteLLM proxy server as a multi-tenant LLM gateway. Provides Docker-based orchestration (Postgres + LiteLLM proxy + MCP sync sidecar) via `docker-compose.yml` and `Dockerfile.sync`, exposes a Python `Config` class for SDK/Proxy connector settings driven by environment variables, and includes operational tooling such as `healthcheck.py` for liveness probing and `sync_config_to_db.py` (via `entrypoint-sync.sh`) to reconcile MCP server definitions from YAML into the LiteLLM database. This module is isolated in the dependency graph — it functions as a standalone deployable service rather than an imported Python package.

## `multi-tenant memory/state storage for agent or action-based systems (spike prototype)`

Modules participating in the 'multi-tenant memory/state storage for agent or action-based systems (spike prototype)' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/memory`

**Capabilities (1):**

- **memory** — Provides a standalone in-memory storage microservice built with FastAPI, exposing a REST endpoint that accepts tenant-scoped action payloads and persists them in a process-local dictionary keyed by tenant ID and action name. Packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no intra-repo dependencies or consumers, suggesting it functions as a self-contained spike/prototype service likely invoked over HTTP by external clients.

## `multi-tenant saas configuration management / tenant onboarding for an ai integration platform`

Modules participating in the 'multi-tenant saas configuration management / tenant onboarding for an ai integration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/tenantconfig`

**Capabilities (1):**

- **tenantconfig** — Provides tenant configuration persistence for the integration hub, defining an abstract `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL (production) and JSON-file-backed storage (testing/development). Manages SQLAlchemy ORM models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory that selects the appropriate adapter based on environment configuration. Handles CRUD operations for tenant configs and agent registry entries with JSON serialization and backwards compatibility handling.

## `multi-tenant workflow orchestration infrastructure (temporal workers on kubernetes)`

Modules participating in the 'multi-tenant workflow orchestration infrastructure (temporal workers on kubernetes)' domain.

**Modules in this context:**

- `spikes/HUB-001/k8s`

**Capabilities (1):**

- **k8s** — Provides Kubernetes Deployment manifests for the HUB-001 spike's Temporal worker fleet, defining per-tenant worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) with tenant-scoped namespaces, environment configuration for Temporal server connectivity, PostgreSQL access, and MCP service endpoints (fetch, time, filesystem). This is an isolated infrastructure/deployment module with no code-level fan-in or fan-out; it declaratively wires runtime workers running `app.services.temporal_worker` to their supporting services in each tenant environment.

## `observability and event-driven integration infrastructure for ai orchestration workflows`

Modules participating in the 'observability and event-driven integration infrastructure for ai orchestration workflows' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/utils`

**Capabilities (1):**

- **utils** — Provides shared utility functionality for the Integration Hub, primarily focused on two cross-cutting concerns: (1) emitting Control Team lifecycle events (stream, journey, and step execution start/complete/fail/retry) to Kafka via the `event_library`, with JWT token caching, trace ID propagation through `contextvars`, and standardized envelope/payload construction; and (2) validating and sanitizing HTTP headers such as trace IDs, transaction IDs, and product caller identifiers. Also includes reference documentation (`CT_Events_README.md`) describing the Control Team event bridge schemas. The module is currently isolated in the dependency graph but is designed as reusable infrastructure for HTTP handlers and service layers within the hub.

## `plan/workflow templating for a data processing pipeline hub`

Modules participating in the 'plan/workflow templating for a data processing pipeline hub' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/templates`

**Capabilities (1):**

- **templates** — Provides pre-configured plan template factories that generate standard plan structures conforming to the application's plan schema. Currently offers a data processing template with sequential steps (initialize, load, transform, validate, save). This module is isolated in the dependency graph — it has no internal collaborators and is not yet consumed by other backend modules within the analyzed scope.

## `request tracing / api infrastructure for an execution service`

Modules participating in the 'request tracing / api infrastructure for an execution service' domain.

**Modules in this context:**

- `src/execution_service/utils`

**Capabilities (1):**

- **utils** — Provides shared utility helpers for the execution service, currently focused on HTTP header validation. It exposes FastAPI-compatible validators for tracing metadata (`trace-id`, `transaction-id`, `product-caller`) using UUID and alphanumeric pattern checks, and aggregates them into a single dependency function for optional request headers. The module is isolated in the dependency graph, indicating it is a leaf utility package with no current internal consumers registered.

## `schema validation and compilation proof-of-concept (hub configuration/data schema spike)`

Modules participating in the 'schema validation and compilation proof-of-concept (hub configuration/data schema spike)' domain.

**Modules in this context:**

- `spikes/HUB-003`

**Capabilities (1):**

- **HUB-003** — Contains the HUB-003 spike: a proof-of-concept implementation with a top-level test runner (`run_tests.py`) that orchestrates validation, compilation, and negative-case test suites from the `tests` submodule. Provides project documentation (README), dependency declarations (`jsonschema`, `pydantic`), and Git ignore rules for the spike environment.

## `security / authentication and threat mitigation gateway for connector integrations`

Modules participating in the 'security / authentication and threat mitigation gateway for connector integrations' domain.

**Modules in this context:**

- `spikes/HUB-006/shim`

**Capabilities (1):**

- **shim** — Provides an authentication shim layer that sits between connectors and external services, mediating requests through pluggable auth strategies (OAuth password, API key, OAuth JWT), filtering sensitive data from responses via configurable rules, and validating incoming requests for security threats (SQL injection, XSS, path traversal, rate limiting, payload size, anomalies) before they reach downstream systems. It emits audit events at security boundaries and consumes configuration from the `config` module.

## `spike/experimental compilation artifacts (hub-003 investigation)`

Modules participating in the 'spike/experimental compilation artifacts (hub-003 investigation)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiled_outputs`

**Capabilities (1):**

- **compiled_outputs** — Stores compiled JSON output artifacts for the HUB-003 spike, including placeholder files for branching (`branching_compiled.json`), general compilation (`compiled.json`), and Human-in-the-Loop results (`compiled_hitl.json`). This module is isolated in the dependency graph and serves purely as a data/artifact directory rather than executable code, holding the outputs of a compilation process explored in the spike.

## `temporal workflow orchestration spike / multi-tenant durability validation`

Modules participating in the 'temporal workflow orchestration spike / multi-tenant durability validation' domain.

**Modules in this context:**

- `spikes/HUB-001`

**Capabilities (1):**

- **HUB-001** — This module is an isolated spike/proof-of-concept (HUB-001) that validates Temporal workflow engine capabilities, specifically durability across pod restarts and multi-tenant isolation. It provides a self-contained development environment via Docker Compose (Temporal server, PostgreSQL, web UI, tenant workers), namespace registration tooling for Kubernetes deployments, documentation (README, IMPLEMENTATION_VERIFICATION), and integration guidance for running multi-tenant workflows and journey workers alongside Kafka. Since the graph shows no fan-in or fan-out, this is an experimental sandbox not consumed by other modules in the codebase.

## `test fixtures for llm-based transcript/conversation processing`

Modules participating in the 'test fixtures for llm-based transcript/conversation processing' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

**Capabilities (1):**

- **data** — Provides static test fixture data (sample transcripts) for the litellm_service test suite. Contains a Q1 planning meeting transcript (`sample_transcript.txt`) and an ABC Bank customer service PIN-change conversation (`testdata1.txt`) used to exercise transcript processing, summarization, and other NLP operations against realistic conversational inputs. This module is isolated in the dependency graph and has no code-level collaborators.

## `test fixtures for workflow/journey automation and agent-matching systems`

Modules participating in the 'test fixtures for workflow/journey automation and agent-matching systems' domain.

**Modules in this context:**

- `tests/data`

**Capabilities (1):**

- **data** — Holds static JSON test fixtures used by the test suite to simulate workflows, journeys, and API payloads across diverse domains (mainframe migration, collect-to-cash, proposal development, medical device development, agent matching). These fixtures provide realistic multi-phase, multi-step workflow data — including agent assignments, model specifications, and skill mappings — for exercising journey creation, prompt building, workflow processing, and agent-matching logic. The module is isolated in the dependency graph (no imports in or out), serving purely as test data consumed at runtime by test files via file I/O.

## `uncategorised`

Modules grouped by inferred domain hint.

**Modules in this context:**

- `backend/src/app/models`
- `skills/subskills`
- `src/reinvention_ai_integration_hub/services`
- `tests`

**Capabilities (4):**

- **(no responsibility returned)** — (no responsibility returned)
- **(no responsibility returned)** — (no responsibility returned)
- **Package initialization marker for the application's models directory** — Package initialization marker for the application's models directory. Currently contains only empty `__init__.py` files with no exported symbols or dependencies, serving as a placeholder namespace for future data model definitions. The module is isolated in the dependency graph with no fan-in or fan-out relationships.
- **subskills** — Defines the catalog of domain-specific subskills that are dynamically composed on top of the base `ask_mode.md` skill by a classifier-driven loader. Each markdown file specifies a self-contained subskill (research, analysis, writing, reading/parsing, planning, compliance, communication, transformation, etc.) with its purpose, inputs/outputs, and cross-references to sibling subskills it may delegate to. The module also contains the loader's supporting artifacts: `_classifier_prompt.md` (LLM prompt template for intent-to-subskill classification) and `_config.json` (confidence thresholds, fast-path triggers, composition rules, and per-base-skill allow lists). The `README.md` documents the overall architecture — how a `SubskillClassifier` picks a subskill and appends its body to the composed system prompt.

## `workflow execution context retrieval for ai integration / workflow ask mode`

Modules participating in the 'workflow execution context retrieval for ai integration / workflow ask mode' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/workflow_context_source`

**Capabilities (1):**

- **workflow_context_source** — Defines a pluggable abstraction for fetching workflow execution context used in Workflow Ask Mode. It exposes an abstract `WorkflowContextSource` base class with a `get_workflow_context` contract, a registry-backed factory `get_workflow_context_source` that resolves source types to concrete implementations, and a `TemporalWorkflowContextSource` implementation that pulls context from a Temporal-backed execution service. The module currently supports the 'temporal' source type but is structured to allow additional workflow backends to be registered.

## `workflow integration and orchestration`

Modules participating in the 'workflow integration and orchestration' domain.

**Modules in this context:**

- `spikes/HUB-006/hub`

**Capabilities (1):**

- **hub** — Provides the `IntegrationHub` orchestration layer that manages workflow runs, executes connector steps via a gateway, and coordinates with audit services to record operations. The package's `__init__.py` re-exports the integration_hub submodule to expose the API at the package level. Currently isolated in the dependency graph (no fan-in or fan-out modules tracked), suggesting a standalone spike implementation.

## `workflow orchestration / journey execution engine (temporal-based)`

Modules participating in the 'workflow orchestration / journey execution engine (temporal-based)' domain.

**Modules in this context:**

- `src/execution_service/core`

**Capabilities (1):**

- **core** — Provides the core Temporal-based infrastructure for the execution service, orchestrating durable journey state and workflow execution. It defines the `JourneyStoreWorkflow` for persisting per-journey planning data, execution progress, and human-in-the-loop approvals; the `ExecutionServiceTemporalClient` for managing journey lifecycles (creation, plan approval/rejection, execution start/pause/resume, step syncing) by bridging journey-store and execution workflows; and the `ExecutionServiceWorker` for running Temporal workers across default and tenant-specific task queues with sandboxed workflow runners. This module is isolated in the current graph (no fan-in or fan-out edges) and serves as a self-contained entry point exposing lazy-loaded exports.

## `workflow orchestration / journey execution runtime (agentic workflow engine spike)`

Modules participating in the 'workflow orchestration / journey execution runtime (agentic workflow engine spike)' domain.

**Modules in this context:**

- `spikes/HUB-003/temporal_executor`

**Capabilities (1):**

- **temporal_executor** — Provides a Temporal-based execution engine for compiled journey manifests, converting them into runnable Temporal workflows. It exposes a `JourneyWorkflow` that orchestrates step execution — including task/tool invocation, human-in-the-loop approvals, branching, and looping — backed by activities like `execute_tool_activity`, `wait_for_human_approval_activity`, and `handle_step_error_activity`. A `JourneyExecutor` client plus a CLI (`run_executor.py`) handle worker startup, workflow submission, and lifecycle management, with configuration loaded via `TemporalConfig` from environment variables. This module is an isolated spike (HUB-003) with no fan-in or fan-out in the graph; it stands alone as a proof-of-concept for executing journey manifests on Temporal.

## `workflow orchestration / journey execution runtime (hub-001 spike)`

Modules participating in the 'workflow orchestration / journey execution runtime (hub-001 spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend`

**Capabilities (1):**

- **backend** — Provides the backend runtime scaffolding for executing Temporal-based journey workflows integrated with Kafka. Contains the Docker build definition for a Python 3.12 worker image (installing `temporalio` and `confluent-kafka[avro]`), a CLI entrypoint (`run_journey.py`) that loads a compiled journey JSON and starts a `JourneyWorkflow` on the Temporal server, and a diagnostic utility (`check_workflows.py`) for listing and inspecting open workflow executions. This module is isolated in the dependency graph and serves as the operational/deployment layer for kicking off and monitoring journey workflows defined elsewhere in the application.

## `workflow orchestration / journey manifest configuration`

Modules participating in the 'workflow orchestration / journey manifest configuration' domain.

**Modules in this context:**

- `spikes/HUB-003/manifests`

**Capabilities (1):**

- **manifests** — Provides example journey manifest configurations (JSON) demonstrating four workflow orchestration patterns: linear sequential pipelines, branching based on conditions, human-in-the-loop approvals, and looping/retry logic. These manifests serve as reference specifications or fixtures for the HUB-003 spike, illustrating how workflows can be declaratively described. The module is isolated in the dependency graph, indicating it is standalone example/reference data rather than imported by other modules.

## `workflow orchestration and journey/plan execution platform (temporal-based automation hub)`

Modules participating in the 'workflow orchestration and journey/plan execution platform (temporal-based automation hub)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/services`

**Capabilities (1):**

- **services** — Provides the service layer for the HUB-001 backend, primarily orchestrating Temporal-based workflow execution for two distinct flows: dynamic plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and legacy ART/GenWizard/SynOps activities) and multi-step journey execution (`JourneyWorkflow` with tool execution, human approval, and error-handling activities). It also exposes clients (`TemporalWorkflowClient`) and workers (`TemporalWorker`, `run_journey_worker`) for connecting to Temporal, mock MCP clients for external service simulation, and a Kafka-backed manifest event emitter (wrapped as a Temporal activity) for lifecycle observability. This module appears isolated in the dependency graph, suggesting it is either a self-contained spike or consumed via runtime entry points not captured by static imports.

## `workflow orchestration infrastructure (temporal-based durable execution)`

Modules participating in the 'workflow orchestration infrastructure (temporal-based durable execution)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/temporal_service`

**Capabilities (1):**

- **temporal_service** — Provides the foundational Temporal workflow service infrastructure for the integration hub, wrapping the Temporal SDK client with connection lifecycle management and exposing global singleton setters for sharing the Temporal client and worker across the application. Includes Docker Compose configuration for running Temporal Server, UI, and PostgreSQL backend, along with environment variable templates for configuring connection, task queues, concurrency, retries, and SSE polling. This module appears isolated in the dependency graph, functioning as a standalone service scaffold intended to be consumed by workflow-specific modules (such as `services.temporal_planning.worker` referenced internally).

## `workflow orchestration testing (temporal-based multi-tenant plan execution spike)`

Modules participating in the 'workflow orchestration testing (temporal-based multi-tenant plan execution spike)' domain.

**Modules in this context:**

- `spikes/HUB-001/tests`

**Capabilities (1):**

- **tests** — Provides integration/spike tests for the HUB-001 Temporal-based workflow system, validating end-to-end plan execution, pod failure recovery via Docker container manipulation, and multi-tenant isolation across separate task queues. This module is isolated in the dependency graph (no fan-in/out) and serves as a standalone validation harness for the spike's Temporal client and workflow services.

## `workflow/journey execution api contracts`

Modules participating in the 'workflow/journey execution api contracts' domain.

**Modules in this context:**

- `src/execution_service/models`

**Capabilities (1):**

- **models** — Defines the Pydantic request and response schemas for the execution service's REST API, providing typed data contracts for operations such as creating, updating, executing, and canceling journeys, sending input signals, retrieving journey state and payloads, and updating step outputs. This module is isolated in the dependency graph, serving as a standalone schema layer likely imported by API route handlers.

## `workflow/journey execution orchestration (temporal-backed execution service)`

Modules participating in the 'workflow/journey execution orchestration (temporal-backed execution service)' domain.

**Modules in this context:**

- `src/execution_service`

**Capabilities (1):**

- **Bootstraps and exposes the execution service as a runnable application module** — Bootstraps and exposes the execution service as a runnable application module. It initializes the Temporal SDK client and worker, wires the journey store, aggregates all FastAPI routers (context, execute, health, input, journeys, planning, steps, stream), and manages the service's startup/shutdown lifecycle. Acts as the composition root that ties together core Temporal infrastructure, service-layer stores, and HTTP routing for downstream consumers to mount.

## `workflow/journey execution orchestration (temporal-based)`

Modules participating in the 'workflow/journey execution orchestration (temporal-based)' domain.

**Modules in this context:**

- `src/execution_service/services`

**Capabilities (1):**

- **services** — Provides the service layer for journey lifecycle management within the execution service, exposing a facade (`JourneyStoreService`) over the underlying Temporal client to create, update, retrieve, cancel, and rerun journeys, and to query execution state, step results, and plan steps.

## `workflow/journey execution orchestration api (agentic workflow execution service)`

Modules participating in the 'workflow/journey execution orchestration api (agentic workflow execution service)' domain.

**Modules in this context:**

- `src/execution_service/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP layer for the Execution Service, exposing routers for the full journey execution lifecycle: creating and querying journeys (`journeys.py`), initiating streamed executions over SSE (`execute.py`, `stream.py`), sending input signals such as resume/pause/approval/HITL (`input.py`), managing planning phases including attach/approve/reject/replan (`planning.py`), retrieving and updating individual step results (`steps.py`), fetching aggregated execution context for Workflow Ask Mode (`context.py`), and health checks (`health.py`). Endpoints validate requests, authenticate via token claims, and delegate to the `JourneyStoreService` and Temporal workflow client to orchestrate execution, streaming events formatted via the executor's event formatter.

## `workflow/journey orchestration and execution testing`

Modules participating in the 'workflow/journey orchestration and execution testing' domain.

**Modules in this context:**

- `bruno-collection/Execution Service`

**Capabilities (1):**

- **Execution Service** — Provides a Bruno API client collection for manually testing and documenting the Execution Service's HTTP endpoints. It covers the full journey lifecycle: creating, updating, and canceling journeys; executing full journeys, single phases, or single steps with Server-Sent Events (SSE) streaming; retrieving journey payloads, state, and step results; approving human-in-the-loop plans; sending resume/pause input signals; streaming live journey events; and checking service health. As an isolated collection with no code-level fan-in or fan-out, it serves as developer tooling and executable API documentation for the Execution Service.

## `workflow/journey orchestration schema validation`

Modules participating in the 'workflow/journey orchestration schema validation' domain.

**Modules in this context:**

- `spikes/HUB-003/schemas`

**Capabilities (1):**

- **schemas** — Provides JSON Schema definitions for journey manifests in the HUB-003 spike, establishing a base schema (`journey.base.schema.json`) that defines core journey structure (id, name, version, steps with type/config validation) and four specialized variants that extend it: linear (sequential task-only flows), branching (entry-point required, no loops), looping (supports iterative loop configurations), and HITL (human-in-the-loop steps requiring role and approvalType). This module is isolated with no code-level dependencies, serving as a self-contained schema contract library for validating different journey topology types.

## `workflow/journey orchestration — manifest compilation and validation pipeline`

Modules participating in the 'workflow/journey orchestration — manifest compilation and validation pipeline' domain.

**Modules in this context:**

- `spikes/HUB-003/compiler`

**Capabilities (1):**

- **This module implements a journey manifest compiler for the HUB-003 spike** — This module implements a journey manifest compiler for the HUB-003 spike. It loads JSON journey manifest files, validates them against JSON schemas, performs semantic checks (unique step IDs, reference integrity, entry-point identification, loop and human-approval constraints, reachability), and compiles them into a normalized `CompiledJourney` graph with explicit edges. It exposes both a programmatic API and a CLI entry point for end-to-end compilation and error reporting. The module is currently isolated with no in-graph consumers.

## `workflow/journey processing test fixtures`

Modules participating in the 'workflow/journey processing test fixtures' domain.

**Modules in this context:**

- `spikes/HUB-002/inputs`

**Capabilities (1):**

- **inputs** — Provides sample JSON fixture files used as test inputs for a journey/workflow processing spike (HUB-002). Contains an `example_journey_correct.json` defining a successful five-step data pipeline (initialize, load, transform, validate, save) and `example_journey_with_error.json` defining a three-step journey with an intentionally failing step for error-handling validation. This module is isolated with no code dependencies and serves purely as static test data.

## `workflow/plan orchestration with event-driven tracing`

Modules participating in the 'workflow/plan orchestration with event-driven tracing' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/schemas`

**Capabilities (1):**

- **schemas** — Defines the Pydantic data models used across the application for validation and serialization. It provides two schema families: `plan_schema` for hierarchical plan structures (steps, metadata, plans) and `events` for workflow event tracking with distributed-tracing correlation IDs. The package `__init__` re-exports these to offer a unified schema import surface. The graph block reports this module as isolated, so no other analyzed modules currently import from it within the captured graph.
