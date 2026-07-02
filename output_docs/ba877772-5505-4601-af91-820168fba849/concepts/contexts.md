# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Bounded contexts

A bounded context is a self-consistent area of the domain — its own language, its own rules, its own model boundaries. Modules within a context speak the same dialect; modules across contexts may use the same word for different concepts (e.g. `Customer` in Billing vs Support). Sourced from the business-semantics agent's domain rollup; descriptions are LLM-derived against the modules it groups.

## `agent-to-agent (a2a) protocol integration and agent discovery/matching within an ai agent orchestration hub`

Modules participating in the 'agent-to-agent (a2a) protocol integration and agent discovery/matching within an ai agent orchestration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching/a2a`

**Capabilities (1):**

- **a2a** — Implements the Agent-to-Agent (A2A) protocol integration layer for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` exposing FastAPI endpoints for publishing Agent Cards and matching agents by skills, (2) an `A2AClientAgent` for delegating tasks to and executing work on remote agents following the A2A protocol, and (3) an `A2ASDKAdapter` that bidirectionally converts between the project's internal `a2a_protocol` models and the official `a2a-sdk` types. Together these enable both inbound agent discovery and outbound task delegation over A2A while preserving compatibility with existing internal models. The graph reports this module as isolated, so no other modules in the tracked graph currently import from or into it.

## `agentic workflow/journey execution orchestration (plan-driven multi-agent execution with mcp tool integration and human-in-the-loop support)`

Modules participating in the 'agentic workflow/journey execution orchestration (plan-driven multi-agent execution with mcp tool integration and human-in-the-loop support)' domain.

**Modules in this context:**

- `src/execution_service/executor`

**Capabilities (1):**

- **executor** — This module implements the Journey Executor subsystem responsible for orchestrating the execution of normalized workflow plans within the execution service. It normalizes heterogeneous plan/agent-matching payloads into a canonical `NormalizedPlan`, sequentially executes each step through a three-tier resolution cascade (MCP tools → registered agents/direct API → LLM fallback), and streams lifecycle events as Server-Sent Events. It handles authentication for both agent-level (`AgentAuthProvider`) and marketplace agent (`marketplace_auth`) outbound calls, detects and manages Human-In-The-Loop scenarios (`HITLDetector`), matches workflow steps to concrete MCP tools (`MCPToolMatcher`/`DynamicMCPToolMatcher`), fetches presigned URL content, and persists caller tokens via Redis. The module is designed to be compatible with the Temporal workflow sandbox (via lazy loading in `__init__`) and exposes `ExecutionOrchestrator` as the primary entry point that composes `PlanNormalizer`, `StepExecutor`, and `Activity`/`ExecuteStepActivity` to bridge plans to streamed SSE output.

## `ai agent orchestration / multi-tenant integration hub persistence`

Modules participating in the 'ai agent orchestration / multi-tenant integration hub persistence' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/repositories`

**Capabilities (1):**

- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence operations for agent registry entries, tenant configurations, and workflows. It abstracts storage backends behind repository classes — supporting PostgreSQL via SQLAlchemy and a database adapter pattern, as well as a JSON-file mock mode for development — and defines a `WorkflowRepository` protocol that concrete implementations (e.g. `SQLAlchemyWorkflowRepository`) fulfill.

## `ai agent orchestration / workflow-to-agent matching`

Modules participating in the 'ai agent orchestration / workflow-to-agent matching' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/agent_matching`

**Capabilities (1):**

- **agent_matching** — Provides agent matching strategies that pair workflow steps with suitable agents from a registry. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and exposes two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based scoring, and `SingleShotAgentMatcher`, which uses a single LLM call to rank agents across all steps with validation, dependency resolution, and retry logic. The module appears to be currently isolated in the module dependency graph (no fan-in or fan-out recorded), though its files reference agent registry services, MCP connectors, tenant config repositories, A2A clients, and prompt templates.

## `ai agent orchestration and integration platform (llm tool-calling, mcp/a2a protocol integration)`

Modules participating in the 'ai agent orchestration and integration platform (llm tool-calling, mcp/a2a protocol integration)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/core`

**Capabilities (1):**

- **core** — Provides the core orchestration and execution layer for the Reinvention AI Integration Hub, encompassing agentic conversation loops with LLM tool calling, MCP (Model Context Protocol) tool discovery and execution, Agent-to-Agent (A2A) protocol communication, planning workflows with validation and state machines, and dynamic skill/prompt loading. It coordinates multi-turn LLM interactions, handles tool approval flows, sanitizes messages, routes tool calls to MCP servers with tenant-based filtering, and emits SSE events for real-time planning lifecycle updates.

## `ai assistant tooling / mcp server for journey workflow compilation and execution`

Modules participating in the 'ai assistant tooling / mcp server for journey workflow compilation and execution' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-server`

**Capabilities (1):**

- **mcp-server** — Standalone spike (HUB-002) implementing a Journey MCP server that lets AI assistants compile, execute, and monitor Journey scripts via the MCP protocol. It exposes tools (`journey.compile`, `journey.run`, `journey.status`) built on FastMCP, backed by a thread-safe `SessionManager` for tracking definitions, runs, and sessions, with Pydantic `schemas` defining the wire contracts. Packaged as a Docker container running on port 8126. The graph marks this module as isolated — it has no in-repo dependents or dependencies and functions as a self-contained prototype.

## `ai model gateway / multi-provider llm proxy infrastructure`

Modules participating in the 'ai model gateway / multi-provider llm proxy infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/server`

**Capabilities (1):**

- **server** — Provides the runtime configuration and launcher for a self-hosted LiteLLM proxy server that fronts multiple AI providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The `start_server.py` script bootstraps the process by verifying/installing dependencies, loading environment variables from `.env`, and spawning the LiteLLM proxy subprocess against `config.yaml`, which declares the `model_list` and per-model `litellm_params` routing. This module is isolated in the dependency graph, functioning as a standalone operational entrypoint rather than a library consumed by other modules.

## `ai workflow orchestration / mcp tool routing for market research`

Modules participating in the 'ai workflow orchestration / mcp tool routing for market research' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/executor`

**Capabilities (1):**

- **executor** — Provides the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context Protocol) tool invocations. It exposes two matching strategies: `MCPToolMatcher`, a lightweight heuristic matcher tailored for market-research workflows, and `DynamicMCPToolMatcher`, an LLM-driven semantic matcher that resolves steps against tools discovered at runtime. The package uses lazy `__getattr__` loading to defer heavy imports until accessed. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a standalone component intended to be wired in by higher-level orchestration code.

## `ai-powered enterprise workflow/journey orchestration and agent integration platform`

Modules participating in the 'ai-powered enterprise workflow/journey orchestration and agent integration platform' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services`

**Capabilities (1):**

- **services** — This module implements the service layer of the Reinvention AI Integration Hub, orchestrating business logic for AI-powered journey building, workflow planning, and conversational agent flows. It provides services for agent registry management with in-memory caching (`AgentRegistryService`), document retrieval and RAG-based context injection (`DocumentRetrievalService`, `ContextBuilderService`, `DocumentProcessor`), conversation handling (`ConversationIntentDetector`, `ConversationSummarizer`, `ConversationBuilderService`, `FormMetadataExtractor`), workflow planning and execution (`PlanningService`, `WorkflowMatchingService`, `WorkflowPlanParser`, `JourneyBuilderService`, `ExecutionServiceClient`), LLM response evaluation (`EvaluationService`), Redis-backed LLM caching (`RedisLlmCacheService`), skill classification (`SubskillClassifier`), and marketplace manifest transformation (`transform_marketplace_manifest`). The `JourneyBuilderService` acts as the central orchestrator composing most of the other services in this package with core orchestration, repositories, and helpers modules.

## `ai/llm integration and orchestration hub (multi-tenant ai service gateway)`

Modules participating in the 'ai/llm integration and orchestration hub (multi-tenant ai service gateway)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub`

**Capabilities (1):**

- **reinvention_ai_integration_hub** — Serves as the top-level package for the AI Integration Hub, providing a FastAPI application (`app.py`) that acts as the main web server entry point. It configures HTTP routes for chat, evaluation, health checks, models, and agents; wires up middleware, exception handlers, and application lifecycle hooks (startup/shutdown); runs Alembic database migrations; and initializes supporting services such as the execution service client, agent registry, Redis LLM cache, tenant database, and control team event emitter. The package is currently isolated in the dependency graph, indicating it is a standalone service.

## `ai/llm integration hub — streaming response orchestration, claude agent skills, and journey/step lifecycle management`

Modules participating in the 'ai/llm integration hub — streaming response orchestration, claude agent skills, and journey/step lifecycle management' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/helpers`

**Capabilities (1):**

- **helpers** — Provides shared helper utilities for the reinvention_ai_integration_hub, including SSE stream response building (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), metadata assembly (`MetadataBuilder`), Claude Agent Skill loading with hot-reload and YAML front-matter parsing (`ClaudeSkillLoader`), stateless journey progress tracking from conversation history (`JourneyContextTracker`), and a standalone CLI tool (`populate_marketplace_info.py`) for populating agent marketplace metadata into a Postgres registry. Together these modules standardize how streaming LLM output, journey/step events, metadata, and skill definitions are produced and consumed across the hub.

## `ai/llm integration platform http api layer (chat completions, agent registry, model catalog, evaluation)`

Modules participating in the 'ai/llm integration platform http api layer (chat completions, agent registry, model catalog, evaluation)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing REST endpoints across several domains: chat completions with semantic caching and streaming support (`chat.py`), agent registry CRUD and status management (`agents.py`), evaluation result retrieval (`evaluation.py`), model listing with tenant-aware allowlists proxying to LiteLLM (`models.py`), and service health/root informational endpoints (`health.py`). Each router handles authentication, request validation, and delegates business logic to underlying services and repositories. The package `__init__.py` aggregates `chat` and `health` routers for consumption by the main application entry point.

## `ai/llm integration platform — multi-tenant orchestration of chat completions, agent registries, agent-to-agent protocols, and workflow planning`

Modules participating in the 'ai/llm integration platform — multi-tenant orchestration of chat completions, agent registries, agent-to-agent protocols, and workflow planning' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/models`

**Capabilities (1):**

- **models** — This module centralizes all Pydantic data models used across the Reinvention AI Integration Hub, defining the schemas for tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with lifecycle operations, the Agent-to-Agent (A2A) Protocol v1.0 (agent cards, tasks, messages, authentication), context building from Enterprise Memory, workflow planning and execution, and evaluation result tracking. It acts as the shared type/schema layer for the application, exporting core models via its `__init__.py` for use by other modules. The graph indicates this module is currently isolated (no fan-in/fan-out edges detected), suggesting it is either consumed dynamically or the graph analysis did not capture its consumers.

## `ai/llm integration testing — test result artifacts for litellm service validating connector performance, multi-tenant access controls, and rate limiting`

Modules participating in the 'ai/llm integration testing — test result artifacts for litellm service validating connector performance, multi-tenant access controls, and rate limiting' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/output`

**Capabilities (1):**

- **output** — This module serves as an output artifact directory for the LiteLLM service test suite, storing JSON files that capture results from various test executions. It archives performance benchmark comparisons between SDK and Proxy connectors, multi-model performance metrics, tenant-based access restriction validation results, and throttling/rate-limiting test outcomes. The module is isolated with no code dependencies, functioning purely as a persistent record of test runs with timestamped filenames for historical tracking and debugging.

## `api connector configuration / data governance (auth, pii, rate limiting)`

Modules participating in the 'api connector configuration / data governance (auth, pii, rate limiting)' domain.

**Modules in this context:**

- `spikes/HUB-006/config`

**Capabilities (1):**

- **config** — Provides centralized configuration management for API connectors within the HUB-006 spike, loading and parsing JSON configuration files that define authentication strategies, filtering rules, sensitive fields, PII patterns, and rate limits. The module is currently isolated in the dependency graph, indicating it is either a standalone spike component or not yet integrated with other modules.

## `api gateway / service orchestration for a journey-processing system (likely agent memory or workflow domain)`

Modules participating in the 'api gateway / service orchestration for a journey-processing system (likely agent memory or workflow domain)' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/hub`

**Capabilities (1):**

- **hub** — Implements the Hub service for the SHARED-002 spike — a FastAPI-based API gateway that receives `JourneyRequest` payloads via HTTP and forwards them to a downstream memory service (configured via environment) using `httpx`. Includes a `Dockerfile` for containerized deployment with Python 3.12 and uvicorn hot-reload. The module is isolated in the dependency graph (no in-repo fan-in or fan-out), suggesting it runs as a standalone service that communicates with peers over the network rather than via code imports.

## `api testing / qa tooling for an agent orchestration and workflow ('journey builder') service`

Modules participating in the 'api testing / qa tooling for an agent orchestration and workflow ('journey builder') service' domain.

**Modules in this context:**

- `bruno-collection/jounery builder service`

**Capabilities (1):**

- **jounery builder service** — Provides a Bruno API collection ('Journey Builder API') containing HTTP request definitions for manually testing and interacting with the Journey Builder service. Covers agent lifecycle operations (register standard/marketplace agents, get, list, update status, delete), model discovery, health checks, and chat/workflow execution endpoints including both streaming and non-streaming chat completions and workflow step execution streaming. This module is isolated in the dependency graph (no fan-in or fan-out) and functions as a standalone developer/QA testing artifact rather than a runtime code dependency.

## `authentication & authorization (keycloak/oauth2/jwt)`

Modules participating in the 'authentication & authorization (keycloak/oauth2/jwt)' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/auth`

**Capabilities (1):**

- **auth** — Provides authentication and authorization services for the reinvention_ai_integration_hub, centered on Keycloak integration. It handles JWT Bearer token validation using JWKS-fetched signing keys, OAuth 2.0 token exchange (RFC 8693), and role/permission-based access decisions. Exposes FastAPI dependency injection (`get_token_claims`) that verifies incoming tokens, extracts user and realm claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for downstream emitters.

## `authorization / policy configuration`

Modules participating in the 'authorization / policy configuration' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs/opa`

**Capabilities (1):**

- **opa** — Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike. Contains a single Rego policy file (`policy.rego`) that defines authorization rules; presently a permissive `allow` rule used for local development that grants access to all requests. This module is isolated in the dependency graph and is intended to be loaded by an OPA runtime rather than imported by other code modules.

## `backend application configuration / infrastructure setup`

Modules participating in the 'backend application configuration / infrastructure setup' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/core`

**Capabilities (1):**

- **Provides the core configuration package for the backend application** — Provides the core configuration package for the backend application. It defines a `Settings` class that centralizes loading of environment variables, including backend service URLs, MCP server endpoints, and Kafka connection parameters, making them available to other parts of the application. Currently isolated in the dependency graph with no known internal consumers or dependencies.

## `backend application package initialization for the hub-001 spike`

Modules participating in the 'backend application package initialization for the hub-001 spike' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app`

**Capabilities (1):**

- **app** — Marks the `app` directory as a Python package for the HUB-001 backend spike, enabling its submodules to be importable. Currently isolated with no fan-in or fan-out module dependencies, serving purely as a package initialization anchor.

## `ci/cd automation and devops for a python-based integration hub deployed to kubernetes/eks`

Modules participating in the 'ci/cd automation and devops for a python-based integration hub deployed to kubernetes/eks' domain.

**Modules in this context:**

- `.github/workflows`

**Capabilities (1):**

- **Defines the GitHub Actions CI/CD workflow for the Integration Hub application** — Defines the GitHub Actions CI/CD workflow for the Integration Hub application. This module orchestrates the build, test, and deployment pipeline to Amazon ECR and EKS by delegating execution to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the centralized `Accenture-NEU/312826_ci-cd` repository. It is an isolated infrastructure/automation module with no in-repo dependencies.

## `cross-cutting infrastructure utilities for ai integration hub — event telemetry/observability and request tracing`

Modules participating in the 'cross-cutting infrastructure utilities for ai integration hub — event telemetry/observability and request tracing' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/utils`

**Capabilities (1):**

- **utils** — Provides shared utility functionality for the Integration Hub, including a comprehensive Control Team event emission subsystem (lifecycle events for streams, journeys, and step executions with JWT/trace context tracking and Kafka publication) and validation/sanitization helpers for API tracing headers. Also documents the Control Team event schemas via `CT_Events_README.md`. Currently isolated in the dependency graph with no recorded intra-project fan-in or fan-out.

## `customer journey / messaging configuration test fixtures`

Modules participating in the 'customer journey / messaging configuration test fixtures' domain.

**Modules in this context:**

- `spikes/SHARED-002/configs`

**Capabilities (1):**

- **configs** — Provides sample JSON configuration fixtures for the SHARED-002 spike, containing example journey request payloads (tenant identifier, action type, message content) used for testing or demonstrating journey-related functionality. This module is isolated with no code dependencies.

## `data governance / policy-enforced connector mediation for compliance (likely part of a data hub or integration platform spike)`

Modules participating in the 'data governance / policy-enforced connector mediation for compliance (likely part of a data hub or integration platform spike)' domain.

**Modules in this context:**

- `spikes/HUB-006/gateway`

**Capabilities (1):**

- **gateway** — Provides a mediating gateway layer that intercepts all connector requests to enforce governance controls before they reach downstream connectors. The `ConnectorGateway` composes policy enforcement (residency and OPA checks), authentication token exchange via a shim, response filtering, and audit trail recording — centralizing compliance and security concerns for connector interactions. The module is currently isolated in the dependency graph (spike code), integrating internally with `audit`, `policy`, `shim`, and `connectors` submodules.

## `database migration seed data for multi-tenant ai agent platform (demo environment)`

Modules participating in the 'database migration seed data for multi-tenant ai agent platform (demo environment)' domain.

**Modules in this context:**

- `migrations/seed_data/demo02`

**Capabilities (1):**

- **demo02** — Provides seed data files for the demo02 demonstration environment used during database migrations. Contains JSON fixtures defining tenant infrastructure configuration (LiteLLM proxy, semantic LLM caching, MCP server URLs, agent execution parameters) and a set of agents (orchestrator plus specialized agents with capabilities, API endpoints, and runtime settings) to bootstrap a working demo tenant. This module is isolated in the dependency graph and is consumed at migration time rather than by direct code imports.

## `database migration tooling / devops utilities`

Modules participating in the 'database migration tooling / devops utilities' domain.

**Modules in this context:**

- `scripts`

**Capabilities (1):**

- **scripts** — Provides operational/maintenance scripts for the project, currently containing a standalone utility (`check_migration_state.py`) that verifies whether the database's current Alembic migration matches the expected head revision. This module is isolated in the dependency graph and is intended to be invoked directly as a CLI tool rather than imported by other modules.

## `database schema and seed-data lifecycle management for a multi-tenant integration hub / agent registry platform`

Modules participating in the 'database schema and seed-data lifecycle management for a multi-tenant integration hub / agent registry platform' domain.

**Modules in this context:**

- `migrations/versions`

**Capabilities (1):**

- **versions** — Contains the ordered Alembic migration revisions that build and evolve the Integration Hub's database schema and seed data. Revision 0001 creates the baseline tables `ih_tenant_configs` and `agent_registry` with indexes; 0002 seeds tenants and agents from environment-specific JSON seed files (resolving env-var placeholders based on `APP_ENV`). Subsequent revisions incrementally patch tenant `llm_cache_config` (Redis URLs, semantic rerank/embedding config, cache tuning thresholds, rerank model, removal of `qwen` from `allowed_models`) and agent runtime configurations in `agent_registry` (updating input/output schemas, timeouts, and enabled flags for agents like `codebuilder-009`, `deployer-010`, and the reverse-engineering agent). This module is an isolated migration package (no fan-in/fan-out in the graph) executed by Alembic tooling rather than imported at runtime.

## `database schema versioning and migration management`

Modules participating in the 'database schema versioning and migration management' domain.

**Modules in this context:**

- `migrations`

**Capabilities (1):**

- **Provides the Alembic database migration infrastructure for the project** — Provides the Alembic database migration infrastructure for the project. Contains the migration environment configuration (`env.py`) that bootstraps schema migrations in both offline (SQL generation) and online (live DB connection) modes, the Mako template (`script.py.mako`) used to scaffold new revision files, and a README documenting migration workflows and CLI usage. This module is isolated in the dependency graph — it is invoked externally via the Alembic CLI rather than imported by other application modules, though at runtime it pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

## `database seeding / demo environment provisioning for a multi-tenant ai agent platform`

Modules participating in the 'database seeding / demo environment provisioning for a multi-tenant ai agent platform' domain.

**Modules in this context:**

- `migrations/seed_data/demo01`

**Capabilities (1):**

- **demo01** — Provides static seed data (JSON files) for the demo01 tenant environment, containing initial agent configurations and tenant-level settings such as LiteLLM proxy settings, semantic LLM cache, MCP server URLs, and agent execution parameters. This module is consumed by database migration or seeding scripts to populate a demo/testing environment with a functional baseline configuration.

## `developer tooling / local environment bootstrap`

Modules participating in the 'developer tooling / local environment bootstrap' domain.

**Modules in this context:**

- `spikes/SHARED-002/scripts`

**Capabilities (1):**

- **scripts** — Provides cross-platform developer convenience scripts (PowerShell for Windows, Bash for Unix-like systems) that bootstrap the local development environment for the SHARED-002 spike by changing to the project root and invoking `docker-compose up --build -d` to build and start services in detached mode. This module is isolated in the dependency graph, serving purely as an operational entry point rather than as an importable code dependency.

## `developer tooling / local infrastructure setup for a distributed services spike`

Modules participating in the 'developer tooling / local infrastructure setup for a distributed services spike' domain.

**Modules in this context:**

- `spikes/SHARED-002`

**Capabilities (1):**

- **SHARED-002** — Provides a self-contained local development environment for the SHARED-002 spike, orchestrating a full stack of backend infrastructure via Docker Compose (Kafka, Postgres, Redis, Qdrant, Temporal, OPA, Keycloak) alongside custom `hub` and `memory` services, with README documentation guiding developer setup and workflow. As an isolated module with no code-level fan-in or fan-out, it functions as a standalone environment scaffold rather than a consumed dependency.

## `developer/architecture documentation for an integration hub platform`

Modules participating in the 'developer/architecture documentation for an integration hub platform' domain.

**Modules in this context:**

- `docs`

**Capabilities (1):**

- **Houses architectural and process documentation for the Integration Hub system** — Houses architectural and process documentation for the Integration Hub system. Includes a draw.io diagram (`IH_architecture.drawio`) and markdown documents describing the overall system architecture (`architecture.md`), the Marketplace agent authentication model with on-behalf-of token exchange (`marketplace_agent_auth.md`), and a QA handover guide for the reverse-engineering flow that generates documentation from Git repositories (`reverse_eng_qa_handover.md`). This module is isolated in the dependency graph — it contains no code and is not imported by other modules, serving purely as reference material for developers, architects, and QA engineers.

## `devops multi-agent platform seed/configuration data`

Modules participating in the 'devops multi-agent platform seed/configuration data' domain.

**Modules in this context:**

- `migrations/seed_data/devops11`

**Capabilities (1):**

- **devops11** — Provides static JSON seed data for the `devops11` environment/tenant, defining both the roster of DevOps agents (an orchestrator plus specialized code analyzer, deployment, and monitoring agents with their capabilities, API endpoints, and runtime parameters) and the tenant-level configuration (LiteLLM proxy settings, semantic LLM cache, MCP server URLs, and agent execution parameters). As an isolated seed module with no code dependencies, it is consumed by migration/bootstrap tooling to populate the database for the devops11 tenant.

## `distributed workflow orchestration infrastructure`

Modules participating in the 'distributed workflow orchestration infrastructure' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/temporal_service`

**Capabilities (1):**

- **temporal_service** — Provides shared Temporal workflow infrastructure for the Integration Hub monorepo, wrapping the Temporal SDK client for connection management and exposing singleton accessors for a Temporal client and worker. Includes Docker Compose orchestration for running the Temporal server, UI, and PostgreSQL backend, plus environment configuration templates covering connection settings, task queues, worker concurrency, retries, timeouts, and human-in-the-loop parameters. This module appears isolated in the dependency graph, serving as standalone infrastructure to be consumed by other services requiring durable workflow execution.

## `durable workflow orchestration for agent-driven journey/plan execution with human-in-the-loop approvals`

Modules participating in the 'durable workflow orchestration for agent-driven journey/plan execution with human-in-the-loop approvals' domain.

**Modules in this context:**

- `src/execution_service/executor/temporal`

**Capabilities (1):**

- **temporal** — Implements the Temporal-based execution backend for journey/plan orchestration in the execution service. It defines durable Temporal workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) and their supporting activities (`resolve_and_execute_step`) for executing agent steps with DAG-based dependency resolution, parallel execution with throttling, retry logic, and human-in-the-loop (HITL) gates for step selection and approval. It provides a client (`ExecutorTemporalClient`) for starting/querying/signaling workflows, an SSE streaming bridge (`TemporalExecutionStreamHelper`), and an embedded per-tenant worker (`EmbeddedTemporalWorker`). Internal helpers cover DAG utilities, error classification for retryability, HITL signal handling, and tool execution orchestration. This module is self-contained (isolated in the dependency graph) and encapsulates all Temporal-specific concerns behind the executor API.

## `enterprise ai assistant orchestration — prompt/skill specifications for a journey builder platform driving multi-phase transformation, modernization, and itsm remediation workflows`

Modules participating in the 'enterprise ai assistant orchestration — prompt/skill specifications for a journey builder platform driving multi-phase transformation, modernization, and itsm remediation workflows' domain.

**Modules in this context:**

- `skills`

**Capabilities (1):**

- **skills** — This module contains markdown-based skill specifications and prompt instructions that define the behavior, workflows, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder system. It codifies operational rules for conversational agents including enterprise knowledge Q&A (`ask_mode`), ITSM incident remediation (`itsm_engineering`), and multiple variants of journey-planning assistants (`journey_builder`, `nond_journey_builder`, `ump_journey_builder`, plus corresponding skill catalogs `skills`, `nond_skills`, `ump_skills`). It also documents the SSE event protocol (`planning_orchestrator`) used for real-time backend-to-frontend streaming. The module is isolated in the dependency graph (no code fan-in/out), functioning as a standalone prompt/specification library consumed at runtime by LLM agents rather than imported by other code modules.

## `enterprise saas integration / api gateway with security policy enforcement (integration hub for connectors like salesforce, servicenow, zendesk)`

Modules participating in the 'enterprise saas integration / api gateway with security policy enforcement (integration hub for connectors like salesforce, servicenow, zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006`

**Capabilities (1):**

- **HUB-006** — This module is a spike/prototype (HUB-006) for an Integration Hub system that mediates requests between clients and external SaaS connectors (Salesforce, ServiceNow, Zendesk). It provides the deployment scaffolding (Dockerfile, docker-compose.yml, requirements.txt, .env.example) and a test orchestration entry point (`run_tests.py`) that executes connector integration tests via the `tests` module and exports audit events. Architectural documentation (sequencediagram.md, shim.drawio) describes the request flow through policy checks (OPA), threat validation, token exchange (Auth Shim/Vault), connector invocation, and PII response filtering.

## `enterprise saas integration / third-party crm & itsm connectors`

Modules participating in the 'enterprise saas integration / third-party crm & itsm connectors' domain.

**Modules in this context:**

- `spikes/HUB-006/connectors`

**Capabilities (1):**

- **connectors** — Provides mock third-party service connectors for the HUB-006 spike, simulating integrations with Salesforce (accounts, queries, contacts, leads), ServiceNow (incidents, change requests), and Zendesk (support tickets, users) enterprise systems. Each connector handles token/OAuth authentication, returns hardcoded mock data (including PII for testing), and emits audit events for request/response tracking. The package is self-contained (isolated in the graph) and exposes each connector submodule via its `__init__.py` as an aggregated entry point.

## `event streaming / kafka messaging infrastructure`

Modules participating in the 'event streaming / kafka messaging infrastructure' domain.

**Modules in this context:**

- `event-library`

**Capabilities (1):**

- **event-library** — Packages a reusable Kafka event-producer library (`reinvention-ai-kafka`) with build metadata and consumer-facing documentation. The `pyproject.toml` declares Poetry-based build configuration and pins the `kafka-python` runtime dependency, while the `README.md` documents installation, initialization, event-sending usage, environment-variable configuration, and the intended module layout (init, event sending, types). This module is isolated in the dependency graph — it stands alone as a distributable library with no in-repo consumers or dependencies indexed.

## `event streaming / manifest lifecycle event backbone (logistics or shipment orchestration)`

Modules participating in the 'event streaming / manifest lifecycle event backbone (logistics or shipment orchestration)' domain.

**Modules in this context:**

- `spikes/HUB-004`

**Capabilities (1):**

- **HUB-004** — Isolated spike (HUB-004) prototyping Kafka Event Backbone integration for manifest journey and step events. Provides the local infrastructure definition (`docker-compose-kafka.yaml` with Zookeeper, Kafka broker, Schema Registry, and Kafka UI), Python configuration bindings for connecting to that stack (`config.py`), topic and schema-evolution design documentation (`TOPIC_DESIGN.md`), and setup/verification instructions (`README.md`). It defines the single `manifest-events` topic partitioned by manifestId and establishes correlation-ID conventions for observability. As an isolated spike with no fan-in or fan-out in the graph, it is exploratory scaffolding not yet consumed by other modules.

## `event streaming / messaging infrastructure for manifest event publishing`

Modules participating in the 'event streaming / messaging infrastructure for manifest event publishing' domain.

**Modules in this context:**

- `spikes/HUB-004/producer`

**Capabilities (1):**

- **producer** — Provides a Kafka producer module for emitting manifest journey and step events to Kafka topics using Avro serialization with schema registry integration. Encapsulates schema loading, payload normalization, message key generation, and delivery callbacks. This module is currently isolated within the HUB-004 spike, with no internal fan-in or fan-out to other tracked modules.

## `event streaming infrastructure setup (kafka topic and avro schema provisioning for manifest events)`

Modules participating in the 'event streaming infrastructure setup (kafka topic and avro schema provisioning for manifest events)' domain.

**Modules in this context:**

- `spikes/HUB-004/scripts`

**Capabilities (1):**

- **scripts** — Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike. `create_topics.sh` provisions the `skyhigh.manifest.events.v1` topic (3 partitions) via a dockerized `kafka-topics` CLI and lists topics for verification, while `register_schemas.sh` registers the corresponding Avro schema (`manifest_event.avsc`) under the subject `skyhigh.manifest.events.v1-value` against a Schema Registry via `curl`. The module is isolated in the dependency graph and functions as standalone setup tooling.

## `event-driven logistics/manifest tracking (kafka integration testing for a control-tower spike)`

Modules participating in the 'event-driven logistics/manifest tracking (kafka integration testing for a control-tower spike)' domain.

**Modules in this context:**

- `spikes/HUB-004/tests`

**Capabilities (1):**

- **tests** — Provides an integration test suite (isolated from other modules per the graph) that validates the HUB-004 spike's Kafka pipeline end-to-end, exercising `kafka_producer`, `control_tower_consumer`, and their configuration to verify event emission, consumption, field deserialization, correlation ID preservation, and latency requirements for manifest journey and step events.

## `event-driven messaging / control tower manifest event consumption (kafka + avro)`

Modules participating in the 'event-driven messaging / control tower manifest event consumption (kafka + avro)' domain.

**Modules in this context:**

- `spikes/HUB-004/consumer`

**Capabilities (1):**

- **consumer** — Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via a Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module is isolated in the dependency graph (no internal fan-in/fan-out) and appears to be a standalone spike prototype under HUB-004.

## `event-driven messaging / kafka event publishing infrastructure`

Modules participating in the 'event-driven messaging / kafka event publishing infrastructure' domain.

**Modules in this context:**

- `event-library/src/event_library`

**Capabilities (1):**

- **event_library** — Provides a Kafka-based event publishing library that offers a high-level `send_event` convenience API for emitting structured, traced, and enriched events to Kafka topics. It manages producer connections, derives topic names from event types, wraps events in standardized envelopes with OpenTelemetry tracing and JWT-derived context, and loads configuration (bootstrap servers, topic prefix) from environment variables. The module is currently isolated in the dependency graph, indicating it's a standalone reusable library intended to be consumed by external services.

## `event-driven messaging / kafka event publishing test harness`

Modules participating in the 'event-driven messaging / kafka event publishing test harness' domain.

**Modules in this context:**

- `event-library/tests`

**Capabilities (1):**

- **tests** — Provides the pytest test suite for the event-library, exercising `send_event` and related event-context helpers to verify JWT-based sender enrichment, OpenTelemetry trace propagation, envelope validation, and Kafka header construction. It is an isolated test module with no fan-in or fan-out to other project modules.

## `event-driven workflow/journey orchestration schema contracts`

Modules participating in the 'event-driven workflow/journey orchestration schema contracts' domain.

**Modules in this context:**

- `spikes/HUB-004/schemas`

**Capabilities (1):**

- **schemas** — Provides Avro schema definitions for event records used in the HUB-004 spike, including `JourneyEvent` for journey-level events, `StepEvent` for step-level workflow events, and a unified `ManifestEvent` that consolidates both journey and step events with shared correlation tracking and extensible payloads. This module is isolated with no code-level dependencies, serving purely as a schema contract layer for event serialization.

## `integration hub — database provisioning and tenant/agent registry infrastructure`

Modules participating in the 'integration hub — database provisioning and tenant/agent registry infrastructure' domain.

**Modules in this context:**

- `db_configration`

**Capabilities (1):**

- **Provisions and initializes the Integration Hub PostgreSQL database** — Provisions and initializes the Integration Hub PostgreSQL database. Defines the schema for tenant configuration (`ih_tenant_configs`) and agent registry (`agent_registry`) tables, and provides a standalone setup script that loads environment configuration, verifies dependencies, creates the database if absent, applies the schema, and optionally seeds sample data from JSON files. This module is isolated in the dependency graph and functions as a one-shot bootstrap/administrative utility rather than a runtime dependency of other modules.

## `integration security testing for a saas connector hub (identity/token exchange, policy, audit, and pii filtering across salesforce/servicenow/zendesk)`

Modules participating in the 'integration security testing for a saas connector hub (identity/token exchange, policy, audit, and pii filtering across salesforce/servicenow/zendesk)' domain.

**Modules in this context:**

- `spikes/HUB-006/tests`

**Capabilities (1):**

- **tests** — Provides the comprehensive test suite for the HUB-006 spike, validating end-to-end behavior of the Hub-Gateway-Shim architecture including secure token exchange, policy enforcement, response filtering, audit logging, data residency, and threat validation. Contains connector-specific integration tests for Salesforce (OAuth Password), ServiceNow (API Key), and Zendesk (OAuth 2.0 JWT Bearer), each exercising authentication flows, CRUD/query operations, PII filtering, and audit trail correctness. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with being a spike-local test harness that imports the spike's `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim` components directly.

## `integration/workflow orchestration hub`

Modules participating in the 'integration/workflow orchestration hub' domain.

**Modules in this context:**

- `spikes/HUB-006/hub`

**Capabilities (1):**

- **hub** — Provides the central `hub` package that coordinates integration workflow execution. The `IntegrationHub` class in `integration_hub.py` orchestrates workflow runs by dispatching connector steps through a gateway and recording every interaction via an audit trail. The package `__init__.py` re-exports functionality from `integration_hub` to expose it at the package level. This module is isolated in the dependency graph (no fan-in or fan-out to other tracked modules), suggesting it is a self-contained spike prototype.

## `journey workflow orchestration / api latency benchmarking spike`

Modules participating in the 'journey workflow orchestration / api latency benchmarking spike' domain.

**Modules in this context:**

- `spikes/HUB-002/rest-api`

**Capabilities (1):**

- **rest-api** — Provides a standalone FastAPI REST API server used as a baseline for latency comparison against an MCP server implementation. It exposes endpoints to compile journey definitions, asynchronously execute multi-step journey workflows, poll execution status, and perform health checks. This is an isolated spike module (HUB-002) for benchmarking purposes and does not integrate with other modules in the codebase.

## `kubernetes deployment / infrastructure for the integration-hub service`

Modules participating in the 'kubernetes deployment / infrastructure for the integration-hub service' domain.

**Modules in this context:**

- `k8s`

**Capabilities (1):**

- **k8s** — Provides the complete Kubernetes deployment manifests for the integration-hub service, including workload definition (`deployment.yml`), network exposure (`service.yml`, `ingress.yml`), configuration and secrets management (`configmap.yml`, `secret.yml`), identity (`serviceaccount.yml`), logical isolation (`namespace.yml`), and Kustomize-based assembly (`kustomization.yml`). This module is self-contained infrastructure-as-code with no code dependencies on other modules; it packages the runtime deployment topology for the integration-hub API in a Kubernetes cluster.

## `llm inference / ai model integration`

Modules participating in the 'llm inference / ai model integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/client`

**Capabilities (1):**

- **client** — Provides a unified client facade for LiteLLM model inference within the integration hub, abstracting the choice between SDK-based and Proxy-based connectors. It exposes a single entry point that handles initialization, streaming and non-streaming completion requests, model discovery, and health checks by delegating to the appropriate underlying connector implementation.

## `llm integration / model inference gateway`

Modules participating in the 'llm integration / model inference gateway' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

**Capabilities (1):**

- **connectors** — Provides connector implementations for interfacing with LiteLLM in two modes: direct SDK-based access (`SDKConnector`) for in-process model inference, and HTTP-based access (`ProxyConnector`) for communicating with a remote LiteLLM Proxy Server. Both connectors expose a consistent surface for completions, streaming completions, model listing, and health checks, enabling the parent `litellm_service` to abstract over deployment topology. This module is currently isolated in the dependency graph and acts as a self-contained integration layer.

## `llm integration testing / multi-tenant ai gateway validation`

Modules participating in the 'llm integration testing / multi-tenant ai gateway validation' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test`

**Capabilities (1):**

- **test** — Provides a test/validation suite for the LiteLLM service, exercising client behavior across multiple scenarios: SDK-vs-proxy performance comparison, multi-model routing through the proxy, transcript summarization (CLI and library), tenant-based model access restrictions, and rate-limit/throttling validation. Each test script loads configuration via `dotenv` and the `config` module, invokes the `LiteLLMClient` from `client.client`, collects metrics (latency, tokens, success/failure), and produces JSON reports for regression and operational verification.

## `llm prompt engineering / ai integration`

Modules participating in the 'llm prompt engineering / ai integration' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/prompts`

**Capabilities (1):**

- **prompts** — Central repository for prompt templates used across the AI integration hub, organizing prompts by functional area including agent ranking, journey synthesis, skill inference, summarization, ask-mode intent classification, and evaluation. Currently, most submodules are placeholders, with `ask_mode_intent` being the primary populated module providing the `ASK_MODE_INTENT_PROMPT` for classifying user queries as either contextual questions requiring RAG retrieval or general chat. The graph indicates this module is isolated, suggesting prompts are either not yet wired into consumers or accessed dynamically.

## `llm proxy infrastructure / multi-tenant ai gateway`

Modules participating in the 'llm proxy infrastructure / multi-tenant ai gateway' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service`

**Capabilities (1):**

- **litellm_service** — Self-contained deployment module that packages and configures a LiteLLM proxy server for multi-tenant LLM routing across 30+ providers (OpenAI, Anthropic, Gemini, Groq). It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) composing a PostgreSQL backend, the LiteLLM proxy, and an MCP config sync sidecar. The module handles configuration loading (`Config`), health checks (`healthcheck.py`), and synchronization of MCP server definitions from a YAML file into the LiteLLM database (`sync_mcp_servers_to_db`). The module is isolated (no in-repo imports or importers), operating as a standalone infrastructure/proxy service.

## `marketplace api testing / oauth secret management`

Modules participating in the 'marketplace api testing / oauth secret management' domain.

**Modules in this context:**

- `bruno-collection/Marketplace API`

**Capabilities (1):**

- **Marketplace API** — Contains a Postman collection for the Marketplace API, defining a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details for a given contribution ID from AWS Secrets Manager via the Model Context Protocol (MCP). It serves as an API testing/documentation artifact rather than executable code, isolated from other modules in the repository.

## `mcp (model context protocol) server infrastructure spike / proof-of-concept`

Modules participating in the 'mcp (model context protocol) server infrastructure spike / proof-of-concept' domain.

**Modules in this context:**

- `spikes/HUB-002`

**Capabilities (1):**

- **HUB-002** — Contains the HUB-002 spike: a Minimal Journey MCP (Model Context Protocol) Server proof-of-concept. Provides Docker-based infrastructure scaffolding — a `docker-compose.yml` orchestrating MCP server and client containers with service dependencies, volume mounts, port mappings, and environment variables; a `.dockerignore` to optimize build context; and a `README.md` documenting validation results, setup, testing, deployment, and API references. The module is isolated in the dependency graph, indicating it is a standalone experimental spike not consumed by or consuming other modules in the repo.

## `mcp (model context protocol) tooling / journey orchestration client`

Modules participating in the 'mcp (model context protocol) tooling / journey orchestration client' domain.

**Modules in this context:**

- `spikes/HUB-002/mcp-client`

**Capabilities (1):**

- **mcp-client** — Standalone spike (HUB-002) implementing an MCP (Model Context Protocol) client called `canvas` that orchestrates journey execution against an MCP server. It loads journey manifests from JSON files, invokes MCP tools to compile and run journeys, and streams real-time progress updates back to the caller. The module is self-contained (isolated in the dependency graph) and packaged with a Dockerfile and requirements.txt for containerized execution.

## `mcp server integration/performance testing for journey orchestration`

Modules participating in the 'mcp server integration/performance testing for journey orchestration' domain.

**Modules in this context:**

- `spikes/HUB-002/tests`

**Capabilities (1):**

- **tests** — Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, validating journey workflow operations (compile, run, status), server connectivity, session management (persistence, concurrency, isolation), error handling, and performance benchmarking that compares MCP tool-call latency against equivalent REST API calls. Each test module is runnable standalone via a `main` entry point. The module is isolated in the dependency graph, indicating it exercises the MCP server externally through the `fastmcp` client rather than importing local project code.

## `multi-region / multi-tenant data residency and routing infrastructure`

Modules participating in the 'multi-region / multi-tenant data residency and routing infrastructure' domain.

**Modules in this context:**

- `spikes/SHARED-001/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the SHARED-001 spike, validating multi-region tenant infrastructure. Contains unit tests for region routing, data residency enforcement, and global metadata access, plus end-to-end integration tests that exercise the full flow across `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata`. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with its role as a leaf-level test package.

## `multi-region data residency / tenant data compliance and geo-routing`

Modules participating in the 'multi-region data residency / tenant data compliance and geo-routing' domain.

**Modules in this context:**

- `spikes/SHARED-001`

**Capabilities (1):**

- **SHARED-001** — Contains a self-contained spike (SHARED-001) demonstrating a Multi-Region Data Residency Pattern, ensuring tenant data stays within designated regions for compliance. Provides project-level scaffolding — configuration loading via `.env`, Python dependencies, documentation, and a top-level test orchestrator that runs the spike's regional routing, data residency, global metadata, and end-to-end test suites from the `tests` module and reports acceptance criteria results.

## `multi-region data residency and tenant access enforcement`

Modules participating in the 'multi-region data residency and tenant access enforcement' domain.

**Modules in this context:**

- `spikes/SHARED-001/enforcement`

**Capabilities (1):**

- **enforcement** — Enforces regional data access policies for tenants, ensuring that access requests respect the tenant's designated home region. It composes region configuration data from the `config` module to validate tenant-region bindings, authorize cross-region access checks, and block unauthorized cross-region data access. This is a leaf enforcement layer within the SHARED-001 spike, currently with no internal consumers.

## `multi-region tenant data residency / regional data governance`

Modules participating in the 'multi-region tenant data residency / regional data governance' domain.

**Modules in this context:**

- `spikes/SHARED-001/api`

**Capabilities (1):**

- **api** — Provides the FastAPI-based HTTP entrypoint for the SHARED-001 spike on multi-region tenant data residency. It exposes REST endpoints (`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, `test_cross_region_access`) that route tenant requests to the correct regional data store while enforcing residency rules, composing the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components and reading settings from `config`.

## `multi-tenant / multi-region metadata management`

Modules participating in the 'multi-tenant / multi-region metadata management' domain.

**Modules in this context:**

- `spikes/SHARED-001/metadata`

**Capabilities (1):**

- **metadata** — Provides a centralized metadata layer for the SHARED-001 spike, exposing a `GlobalMetadataStore` that tracks tenant configuration and tenant-to-region mappings across all regions. It supports tenant existence checks, region lookups, and configuration retrieval, drawing tenant/region definitions from the `config` module it depends on.

## `multi-tenant / multi-region request routing`

Modules participating in the 'multi-tenant / multi-region request routing' domain.

**Modules in this context:**

- `spikes/SHARED-001/router`

**Capabilities (1):**

- **Provides tenant-to-region routing logic for a multi-region system** — Provides tenant-to-region routing logic for a multi-region system. It maps tenants to their assigned geographic regions, validates region identifiers, and routes requests accordingly by consuming tenant/region mapping data from the `config` module.

## `multi-tenant ai agent execution / configuration management`

Modules participating in the 'multi-tenant ai agent execution / configuration management' domain.

**Modules in this context:**

- `src/execution_service/repositories`

**Capabilities (1):**

- **repositories** — Provides the data-access layer for the execution service, encapsulating persistence operations for agent registry entries and tenant configurations. `AgentRegistryRepository` supports dual-mode storage (JSON file mock and PostgreSQL) with CRUD, filtered lookups (by ID, tenant, type, provider, tags), and soft-delete via activation flags. `TenantConfigRepository` wraps a database adapter obtained via a factory to manage tenant config records and enumerate tenant IDs. The module is currently isolated in the dependency graph with no observed intra-project consumers.

## `multi-tenant ai agent platform configuration / uat environment provisioning`

Modules participating in the 'multi-tenant ai agent platform configuration / uat environment provisioning' domain.

**Modules in this context:**

- `migrations/seed_data/uat01`

**Capabilities (1):**

- **uat01** — Contains environment-specific seed data (JSON fixtures) for the `uat01` tenant, used during database migrations to bootstrap agent definitions and tenant-level configuration. `agents.json` seeds orchestrator and specialized agent records with their capabilities, endpoints, and runtime settings, while `tenant_configs.json` seeds LiteLLM proxy settings, semantic caching parameters, MCP server endpoints, and agent execution constraints for the tenant. This module is isolated in the dependency graph and serves purely as static data consumed by migration scripts.

## `multi-tenant ai agent platform provisioning / development environment seeding`

Modules participating in the 'multi-tenant ai agent platform provisioning / development environment seeding' domain.

**Modules in this context:**

- `migrations/seed_data/dev01`

**Capabilities (1):**

- **dev01** — Provides development-environment (dev01) seed data as static JSON fixtures for database migrations. Contains initial agent definitions (orchestrator plus coding, research, and analysis agents with capabilities, endpoints, auth, and runtime parameters) and tenant configuration (LiteLLM proxy, semantic LLM caching with reranking, MCP server endpoints, and agent execution parameters). This module is isolated in the dependency graph — it exports no code and is consumed by migration/seeding tooling at deployment time to bootstrap a dev tenant.

## `multi-tenant ai integration hub configuration (llm routing, agent registry, tenant provisioning)`

Modules participating in the 'multi-tenant ai integration hub configuration (llm routing, agent registry, tenant provisioning)' domain.

**Modules in this context:**

- `config`

**Capabilities (1):**

- **config** — Central static configuration directory holding JSON files that seed and parameterize the platform: LLM model parameter-compatibility rules (`model_config.json`), tenant-level settings for LiteLLM proxy, caching, MCP endpoints and whitelisted models (`sample_tenant_configs.json`), sample agent registry entries with A2A agent cards (`sample_agents.json`), a marketplace agent catalog example (`example_marketplace_agents.json`), and context-builder retrieval/source settings (`context_builder_config.json`). These files are consumed by downstream services and spikes — notably the LiteLLM service tests, the HUB-006 shim, and the SHARED-001 api/enforcement/metadata/router components — to drive tenant provisioning, model routing behavior, agent discovery, and context assembly.

## `multi-tenant conversational ai / chat completion backend with workflow orchestration (journey builder / itsm integration hub)`

Modules participating in the 'multi-tenant conversational ai / chat completion backend with workflow orchestration (journey builder / itsm integration hub)' domain.

**Modules in this context:**

- `.`

**Capabilities (1):**

- **.** — This is the repository root of the Integration Hub / Journey Builder API project — a multi-tenant chat completion backend with AI orchestration capabilities. It provides top-level configuration, containerization, and process-launching scaffolding for the application: environment templates (`.env.example`), build/dependency manifests (`pyproject.toml`, `requirements.txt`, `project.json`), database migration configuration (`alembic.ini`, `entrypoint.sh`), Docker orchestration for the API, PostgreSQL, Temporal workflow engine, Redis cache, and background workers (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`), and Python entrypoint scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch the FastAPI application via uvicorn. It also contains a standalone HTML test harness (`test-chat.html`) for the streaming chat UI.

## `multi-tenant memory/state persistence service`

Modules participating in the 'multi-tenant memory/state persistence service' domain.

**Modules in this context:**

- `spikes/SHARED-002/services/memory`

**Capabilities (1):**

- **memory** — Provides a standalone in-memory storage microservice for tenant-scoped action/payload data, exposed via a FastAPI HTTP endpoint and packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no direct code-level dependencies on other modules in the repo, suggesting it operates as an independent service consumed over the network.

## `multi-tenant multi-region data residency / data storage`

Modules participating in the 'multi-tenant multi-region data residency / data storage' domain.

**Modules in this context:**

- `spikes/SHARED-001/regions`

**Capabilities (1):**

- **regions** — Provides mock region-specific data stores for a multi-tenant, multi-region system (EU, US, AP), each offering CRUD-like operations for tenant data along with region metadata. Exposes a factory function to look up the appropriate region store by region code, enabling region-based data routing. The module is isolated in the dependency graph, suggesting it is a self-contained spike/prototype for exploring regional data partitioning.

## `multi-tenant saas configuration management for an ai integration hub`

Modules participating in the 'multi-tenant saas configuration management for an ai integration hub' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/tenantconfig`

**Capabilities (1):**

- **tenantconfig** — Provides tenant configuration persistence abstraction for the integration hub, defining a `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL and local JSON-file-based mocking. Manages SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears isolated in the current dependency graph but is designed as the tenant/agent configuration data-access layer for the broader system.

## `multi-tenant temporal workflow orchestration infrastructure`

Modules participating in the 'multi-tenant temporal workflow orchestration infrastructure' domain.

**Modules in this context:**

- `spikes/HUB-001/k8s`

**Capabilities (1):**

- **k8s** — Provides Kubernetes deployment manifests for the HUB-001 spike, defining three per-tenant Temporal worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) that each run the Python worker module against isolated Temporal namespaces while sharing connections to the Temporal cluster and MCP services. As an isolated infrastructure module with no code-level fan-in/out, it serves as the deployment surface for operating the multi-tenant worker fleet in-cluster.

## `policy enforcement / authorization and governance for multi-tenant connector invocations (data residency, classification, compliance)`

Modules participating in the 'policy enforcement / authorization and governance for multi-tenant connector invocations (data residency, classification, compliance)' domain.

**Modules in this context:**

- `spikes/HUB-006/policy`

**Capabilities (1):**

- **policy** — Provides policy enforcement for connector invocations via an Open Policy Agent (OPA) integration. Implements deny-by-default evaluation of tenant-specific policies covering connector allowlists, operation permissions, region restrictions, data classification limits, and data residency validation. This module is currently isolated (no intra-project fan-in or fan-out), suggesting it is a self-contained spike prototype for HUB-006.

## `quality assurance / automated testing for an ai integration hub (agent registry, chat completions, workflow orchestration, and itsm/servicenow integrations)`

Modules participating in the 'quality assurance / automated testing for an ai integration hub (agent registry, chat completions, workflow orchestration, and itsm/servicenow integrations)' domain.

**Modules in this context:**

- `tests`

**Capabilities (1):**

- **tests** — Provides the pytest-based test suite for the reinvention_ai_integration_hub project, covering unit and integration tests across the agent registry, chat completions API (streaming, caching, Bedrock models, query flows), routing and intent detection, workflow matching, ServiceNow client and ITSM agent responses, manifest transformation, marketplace authentication, caller token storage, Redis LLM cache keying, control team event emission, and the core IntegrationEngine. It also bundles a runnable FastAPI harness (`agent_registry_app.py`) and launcher (`start_agent_registry_server.py`) used by tests and spikes. Consumed by the `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001` modules as their validation and reference-implementation source.

## `repository governance / contributor guidelines`

Modules participating in the 'repository governance / contributor guidelines' domain.

**Modules in this context:**

- `.github/instructions`

**Capabilities (1):**

- **instructions** — Houses contributor-facing coding instructions in Markdown form, specifying conventions such as avoiding creation of documentation about implementation changes and requiring clarification before making assumptions about requirements. This module is isolated with no code dependencies and serves as guidance metadata (likely consumed by GitHub Copilot or similar tooling that reads `.github/instructions`).

## `request tracing / header validation for an execution service api`

Modules participating in the 'request tracing / header validation for an execution service api' domain.

**Modules in this context:**

- `src/execution_service/utils`

**Capabilities (1):**

- **utils** — Provides shared utility helpers for the execution_service, currently focused on request-level validation. It exposes validators for tracing/transaction HTTP headers (UUID-formatted trace and transaction IDs, alphanumeric product caller identifiers) and a FastAPI dependency that composes these into an optional-header validation flow. The module is currently isolated in the dependency graph (no internal fan-in or fan-out recorded).

## `security & compliance auditing`

Modules participating in the 'security & compliance auditing' domain.

**Modules in this context:**

- `spikes/HUB-006/audit`

**Capabilities (1):**

- **audit** — Provides an audit logging subsystem for capturing, storing, analyzing, and reporting security and compliance events at system boundaries. Exposes an `AuditService` (and `AuditEventType` enum) supporting event emission, retrieval, statistics, audit trail verification, evidence reporting, and JSON export across multiple tenants and regions. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a self-contained spike component.

## `security / authentication middleware for connector/hub integration`

Modules participating in the 'security / authentication middleware for connector/hub integration' domain.

**Modules in this context:**

- `spikes/HUB-006/shim`

**Capabilities (1):**

- **shim** — Provides an authentication and security shim layer that mediates credentials between upstream callers and downstream connectors. It composes an `AuthShim` (with pluggable `AuthStrategyHandler` strategies for OAuth password/JWT and API keys, plus a `ConfigurableResponseFilter` for PII redaction) with a `ThreatValidator` that enforces defense-in-depth checks (SQL injection, XSS, path traversal, rate limiting, anomaly and payload size detection) and emits audit events at security boundaries. Depends on `config` for shim configuration, and integrates with external `vault` and `audit` services for secret retrieval and security event logging.

## `service infrastructure / dependency management for a shared services spike`

Modules participating in the 'service infrastructure / dependency management for a shared services spike' domain.

**Modules in this context:**

- `spikes/SHARED-002/services`

**Capabilities (1):**

- **services** — Declares the Python runtime dependencies for the SHARED-002 spike's services component, pinning the web framework and supporting libraries (`fastapi`, `uvicorn`, `httpx`, `pydantic`) needed to build and run FastAPI-based HTTP services. This module is isolated in the dependency graph and serves purely as a package manifest for environment setup rather than executing code.

## `spike/experiment artifacts for hub-003 (human-in-the-loop compilation outputs)`

Modules participating in the 'spike/experiment artifacts for hub-003 (human-in-the-loop compilation outputs)' domain.

**Modules in this context:**

- `spikes/HUB-003/compiled_outputs`

**Capabilities (1):**

- **compiled_outputs** — Holds compiled JSON output artifacts (branching, general compiled results, and HITL-related data) produced by the HUB-003 spike. The directory currently contains empty or placeholder JSON files intended as data sinks or resources for downstream tooling rather than executable code. The module is isolated in the dependency graph, with no importers or importees.

## `test fixtures for llm-based transcript/summarization services`

Modules participating in the 'test fixtures for llm-based transcript/summarization services' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/litellm_service/test/data`

**Capabilities (1):**

- **data** — Holds static test fixture data (sample transcript text files) used by the litellm_service test suite. Contains `sample_transcript.txt` (a Q1 planning meeting transcript) and `testdata1.txt` (a customer service banking call transcript) to exercise transcript processing and summarization logic. This directory is isolated in the dependency graph as it exports no code symbols.

## `test fixtures for workflow and journey orchestration`

Modules participating in the 'test fixtures for workflow and journey orchestration' domain.

**Modules in this context:**

- `tests/data`

**Capabilities (1):**

- **data** — Holds static JSON test fixtures used by the test suite, including sample workflows (collect-to-cash, proposal development, medical device, mainframe-to-cloud migration), journey creation payloads, and GPT-4 model configuration payloads. These files provide input data for validating workflow processing, journey creation, and prompt builder functionality without depending on other modules.

## `testing / qa for a journey manifest compiler (workflow orchestration dsl)`

Modules participating in the 'testing / qa for a journey manifest compiler (workflow orchestration dsl)' domain.

**Modules in this context:**

- `spikes/HUB-003/tests`

**Capabilities (1):**

- **tests** — Provides the test suite for the HUB-003 journey compiler spike, exercising both positive and negative flows: validating example manifests against schemas, compiling them into IR, and asserting that malformed manifests (duplicate step IDs, invalid references, missing fields, bad loop params, invalid entry steps) are rejected. Also offers a CLI-style utility (`test_manifest.py`) for manual manifest validation, compilation, and JSON output. Marked as isolated in the graph — it is not imported by other modules but drives the `compiler` package at runtime.

## `uncategorised`

Modules grouped by inferred domain hint.

**Modules in this context:**

- `skills/subskills`

**Capabilities (1):**

- **subskills** — This module is the subskill catalog for Ask Mode's dynamic skill composition system. It contains a large library of domain-specific subskill specifications (as Markdown prompt/spec files) covering readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), writers (memo, report, email, presentation, press release, proposal, meeting notes, summary, job description), analyzers (contract, financial statement, spreadsheet, feedback, survey, meeting, RFP, resume, policy, pricing, procurement spend), researchers (company, competitor, market, news, person, topic, regulation), advisors (architecture, methodology, risk, vendor, prioritization, capability, buy-vs-build), planners (project, rollout, meeting, event, onboarding, travel), communicators (crisis, status, stakeholder, announcement), transformers (style, length, format, jargon, language), auditors (bias, PII, compliance, citation, claim), reviewers (code, security, clinical trial protocol, legal discovery, healthcare claim), and integration actions (email sender, CRM updater, ticket creator, update poster, document filer). Alongside the specs, `_classifier_prompt.md` defines the LLM-based intent classifier prompt, `_config.json` holds runtime settings (thresholds, fast-path triggers, allow/deny lists), and `README.md` documents the composition architecture. Together these files are consumed by an external subskill loader/classifier to dynamically layer domain expertise onto a base Ask Mode skill without replacing it. The graph reports this module as isolated, indicating it is a leaf content directory whose consumers live outside the scanned graph (the runtime loader).

## `user journey orchestration / workflow modeling`

Modules participating in the 'user journey orchestration / workflow modeling' domain.

**Modules in this context:**

- `spikes/HUB-003/schemas`

**Capabilities (1):**

- **schemas** — Provides JSON Schema definitions for validating Journey data structures within the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining core Journey concepts—name, type, steps, actions, conditions, and metadata—along with four specialized schemas that extend the base to enforce topology-specific constraints: linear (no branching/looping), branching (step ordering and valid branch targets), looping (requires entry point), and human-in-the-loop (all steps must be human steps). This module is isolated with no code-level dependencies and serves purely as a declarative validation contract for journey configurations.

## `workflow / plan template scaffolding for data processing pipelines`

Modules participating in the 'workflow / plan template scaffolding for data processing pipelines' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/templates`

**Capabilities (1):**

- **templates** — Provides pre-configured plan template factories that generate structured plan schemas (with steps, delays, and metadata) for standardized data processing workflows. Currently isolated in the dependency graph with no known internal consumers or dependencies, suggesting it is either a utility staged for future integration or invoked dynamically.

## `workflow execution service — api testing/tooling configuration`

Modules participating in the 'workflow execution service — api testing/tooling configuration' domain.

**Modules in this context:**

- `bruno-collection/Execution Service/environments`

**Capabilities (1):**

- **environments** — Provides Bruno API client environment configuration for the Execution Service, defining the local development target with `BASE_URL` and reusable identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`) and an auth `token` used when manually exercising Execution Service endpoints from Bruno.

## `workflow orchestration / durable execution for agentic 'journey' automations with human-in-the-loop steps`

Modules participating in the 'workflow orchestration / durable execution for agentic 'journey' automations with human-in-the-loop steps' domain.

**Modules in this context:**

- `spikes/HUB-003/temporal_executor`

**Capabilities (1):**

- **temporal_executor** — Provides a Temporal-based execution runtime for compiled journey manifests, spanning workflow orchestration, activity implementations, client/worker bootstrap, configuration, and CLI entrypoints. `workflows.py` defines the `JourneyWorkflow` that steps through a manifest, dispatching to activities in `activities.py` (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) to run tools, gate on human-in-the-loop approvals, and handle errors, while supporting loops and conditional edges. `client.py` and `run_executor.py` expose ways to start a worker or launch a workflow from a compiled journey file, with `TemporalConfig` centralizing connection settings. The module is isolated (no graph fan-in/out) — it's a self-contained spike demonstrating how manifests produced by the sibling `compiler` package (used only in `example_usage.py`) can be executed on Temporal.

## `workflow orchestration / durable execution of user journeys`

Modules participating in the 'workflow orchestration / durable execution of user journeys' domain.

**Modules in this context:**

- `src/execution_service/core`

**Capabilities (1):**

- **core** — Provides the core Temporal-backed infrastructure for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey planning/execution state, a client (`ExecutionServiceTemporalClient`) for orchestrating journey and execution workflow lifecycle operations (create, update, query, cancel, approve steps), and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers across per-tenant task queues. This module is isolated per the graph, exposing lazy-loaded entry points that other parts of the execution service consume to interact with Temporal.

## `workflow orchestration / journey execution backend`

Modules participating in the 'workflow orchestration / journey execution backend' domain.

**Modules in this context:**

- `spikes/HUB-001/backend`

**Capabilities (1):**

- **backend** — Provides the backend runtime environment for executing Temporal-based journey workflows. Packages a Python 3.12 container with Temporal SDK and Kafka dependencies, and supplies operational entry-point scripts to launch compiled journey definitions as Temporal workflows (`run_journey.py`) and to inspect running workflow state on the Temporal server (`check_workflows.py`). This module appears isolated in the dependency graph, functioning as a standalone deployable service and CLI toolkit rather than a library consumed by other modules.

## `workflow orchestration / journey execution context retrieval`

Modules participating in the 'workflow orchestration / journey execution context retrieval' domain.

**Modules in this context:**

- `src/reinvention_ai_integration_hub/services/workflow_context_source`

**Capabilities (1):**

- **workflow_context_source** — Defines an abstraction for retrieving workflow execution context data for journeys, along with a factory for instantiating concrete implementations by source type. Currently provides a Temporal-backed implementation (`TemporalWorkflowContextSource`) that fetches context via an execution service client. The module is isolated in the dependency graph, suggesting it is either newly introduced or consumed dynamically/via string-based lookups rather than direct imports.

## `workflow orchestration / journey manifest compilation for temporal`

Modules participating in the 'workflow orchestration / journey manifest compilation for temporal' domain.

**Modules in this context:**

- `spikes/HUB-003`

**Capabilities (1):**

- **HUB-003** — Hosts the HUB-003 spike, a proof-of-concept for defining and compiling journey manifest schemas targeted at Temporal workflows. Provides documentation of the manifest format and compiler, declares Python dependencies (`jsonschema`, `pydantic`), and offers a top-level `run_tests.py` entry point that orchestrates validation, compilation, and negative-case test suites from the `tests` module.

## `workflow orchestration / temporal-based execution hub (spike validation)`

Modules participating in the 'workflow orchestration / temporal-based execution hub (spike validation)' domain.

**Modules in this context:**

- `spikes/HUB-001/tests`

**Capabilities (1):**

- **tests** — Provides integration tests for the HUB-001 spike's Temporal-based orchestration hub, validating end-to-end plan execution, worker pod failure recovery in Docker, and multi-tenant workflow isolation across separate task queues. This is an isolated test module with no fan-in/fan-out graph relationships; it exercises `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` at runtime rather than through static imports tracked in the graph.

## `workflow orchestration and journey/plan execution for an automation hub integrating legacy enterprise services`

Modules participating in the 'workflow orchestration and journey/plan execution for an automation hub integrating legacy enterprise services' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/services`

**Capabilities (1):**

- **services** — Provides the service layer for the HUB-001 backend, centered on Temporal-based workflow orchestration. It defines two main workflow families: plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and related activities) for running data pipeline steps, and journey execution (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) supporting task steps, human-in-the-loop approvals, loops, and conditional branching. It also supplies Temporal client/worker infrastructure (`TemporalWorkflowClient`, `TemporalWorker`, `run_worker`, `run_journey_worker`), a manifest event emission pipeline to Kafka (`manifest_event_emitter`, `emit_manifest_event`), and mock clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for integrating with legacy ART/GenWizard/SynOps services. Marked as isolated in the dependency graph, so no other modules in the provided graph currently import from or feed into it.

## `workflow orchestration infrastructure (temporal deployment configuration)`

Modules participating in the 'workflow orchestration infrastructure (temporal deployment configuration)' domain.

**Modules in this context:**

- `spikes/HUB-001/helm`

**Capabilities (1):**

- **helm** — Provides Helm chart values configuration for deploying a Temporal server with Cassandra as the persistence backend as part of the HUB-001 spike. Defines server resource allocations, Cassandra persistence settings, multi-tenant namespace initialization, and enables/exposes the Temporal UI. This is an isolated infrastructure/deployment configuration module with no code-level fan-in or fan-out.

## `workflow orchestration infrastructure / multi-tenant temporal deployment spike`

Modules participating in the 'workflow orchestration infrastructure / multi-tenant temporal deployment spike' domain.

**Modules in this context:**

- `spikes/HUB-001`

**Capabilities (1):**

- **HUB-001** — This module is an isolated spike/experiment (HUB-001) that prototypes a multi-tenant Temporal workflow engine deployment. It provides infrastructure-as-code (Docker Compose) for running Temporal server, PostgreSQL persistence, UI, and tenant-specific workers, along with a PowerShell script to register per-tenant Temporal namespaces in Kubernetes. Documentation covers acceptance-criteria verification, pod failure recovery, and Kafka integration for end-to-end workflow orchestration. It is standalone with no code-level fan-in or fan-out to other repository modules.

## `workflow/journey execution orchestration`

Modules participating in the 'workflow/journey execution orchestration' domain.

**Modules in this context:**

- `src/execution_service/services`

**Capabilities (1):**

- **services** — Provides the service layer for the execution service, encapsulating business logic for managing journey lifecycles. Currently exposes `JourneyStoreService`, which handles journey creation, updates, cancellation, reruns, and state/payload/step-result retrieval by persisting and querying state through Temporal workflows via a temporal client. This module appears isolated in the dependency graph (no direct fan-in/fan-out to other tracked modules).

## `workflow/journey execution orchestration (temporal-backed) within an ai integration hub`

Modules participating in the 'workflow/journey execution orchestration (temporal-backed) within an ai integration hub' domain.

**Modules in this context:**

- `src/execution_service`

**Capabilities (1):**

- **Bootstraps and exposes the execution service as a FastAPI application module** — Bootstraps and exposes the execution service as a FastAPI application module. It initializes the shared Temporal SDK client and worker for the execution namespace, starts up and shuts down the journey store service, and aggregates all execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) for mounting into a parent app. This module is self-contained per the dependency graph (no cross-module fan-in/out recorded), acting as the composition root for the execution service subsystem.

## `workflow/journey execution orchestration api (agentic execution service with human-in-the-loop planning)`

Modules participating in the 'workflow/journey execution orchestration api (agentic execution service with human-in-the-loop planning)' domain.

**Modules in this context:**

- `src/execution_service/routers`

**Capabilities (1):**

- **routers** — Defines the FastAPI HTTP router layer for the execution service, exposing REST and SSE endpoints for the full journey workflow lifecycle: creating and managing journeys (`journeys.py`), executing them with streaming (`execute.py`, `stream.py`), handling human-in-the-loop input/approval signals (`input.py`), managing planning states (`planning.py`), retrieving and updating step results (`steps.py`), fetching execution context (`context.py`), and reporting service health (`health.py`). It authenticates requests, validates payloads via `execution_service.utils.validation`, delegates persistence to `execution_service.services.journey_store`, and coordinates workflow execution through `execution_service.core.temporal_client` and `execution_service.executor` components (event formatting, normalization, models).

## `workflow/journey execution orchestration api testing`

Modules participating in the 'workflow/journey execution orchestration api testing' domain.

**Modules in this context:**

- `bruno-collection/Execution Service`

**Capabilities (1):**

- **Execution Service** — Bruno API collection that documents and tests the Execution Service HTTP API for managing journey workflows. It defines requests for the full journey lifecycle — creating, updating, and retrieving journeys (`Create Journey`, `Update Journey`, `Get Journey Payload`), plan approval (`Approve Plan`), execution with SSE streaming at full-journey/phase/step granularity (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), and observability endpoints (`Get Journey State`, `Get Step Result`, `Stream Journey Events`, `Health Check`). The module is isolated in the dependency graph and serves as a standalone testing/documentation artifact for the Execution Service backend.

## `workflow/journey execution service api schemas`

Modules participating in the 'workflow/journey execution service api schemas' domain.

**Modules in this context:**

- `src/execution_service/models`

**Capabilities (1):**

- **models** — Defines the Pydantic request and response data models (API schema/DTOs) for the execution service's HTTP API, covering journey lifecycle operations such as creation, updates, execution, state and payload queries, step result reporting, cancellation, and input signaling. The module is currently isolated in the dependency graph, meaning it has no intra-project imports or importers recorded, and simply exposes schema classes intended to be consumed by the execution service's API layer.

## `workflow/journey orchestration - manifest compilation and validation`

Modules participating in the 'workflow/journey orchestration - manifest compilation and validation' domain.

**Modules in this context:**

- `spikes/HUB-003/compiler`

**Capabilities (1):**

- **compiler** — This module implements a journey manifest compiler as a standalone spike (HUB-003). It provides end-to-end functionality for loading JSON journey manifests, validating them against JSON schemas via Pydantic models and `jsonschema`, and compiling them into normalized `CompiledJourney` graph representations with checks for unique step IDs, valid references, loop constraints, and human-in-the-loop step configurations. It exposes both a programmatic API (`compile_journey`, `validate_manifest`) and a command-line interface (`main`) for validating or compiling manifests. The graph indicates this module is isolated with no fan-in or fan-out to other project modules, consistent with its spike/prototype nature.

## `workflow/journey orchestration test fixtures`

Modules participating in the 'workflow/journey orchestration test fixtures' domain.

**Modules in this context:**

- `spikes/HUB-002/inputs`

**Capabilities (1):**

- **inputs** — Provides example JSON journey manifest inputs for the HUB-002 spike, including a happy-path multi-step data processing journey (`example_journey_correct.json`) and an error-scenario journey (`example_journey_with_error.json`) with a step configured to fail. These fixtures serve as test/demonstration inputs for journey execution and error-handling behavior. This module is isolated with no code dependencies.

## `workflow/journey orchestration with event-driven plan execution (likely kafka-based messaging)`

Modules participating in the 'workflow/journey orchestration with event-driven plan execution (likely kafka-based messaging)' domain.

**Modules in this context:**

- `spikes/HUB-001/backend/app/schemas`

**Capabilities (1):**

- **schemas** — Defines and centralizes Pydantic data schemas for the backend application, providing typed models for two core concerns: workflow/journey event tracking (with correlation IDs and lifecycle factory methods for started/completed/failed states) and Kafka-ready plan representations (steps, metadata, and full plans with validation). The `__init__.py` aggregates these into a single import surface for the rest of the application.

## `workflow/pipeline orchestration manifests (ci/cd journey definitions)`

Modules participating in the 'workflow/pipeline orchestration manifests (ci/cd journey definitions)' domain.

**Modules in this context:**

- `spikes/HUB-003/manifests`

**Capabilities (1):**

- **manifests** — Provides example JSON manifests demonstrating different journey workflow patterns for the HUB-003 spike: linear (sequential build/test/package), branching (conditional deploy vs. bug-ticket based on test results), looping (retry-with-max-attempts for flaky tests), and human-in-the-loop (manual approval before production deploy). These serve as reference or fixture configurations for a journey/pipeline execution engine. The module is isolated in the dependency graph — no code imports from or is imported by it, consistent with it being static manifest data.
