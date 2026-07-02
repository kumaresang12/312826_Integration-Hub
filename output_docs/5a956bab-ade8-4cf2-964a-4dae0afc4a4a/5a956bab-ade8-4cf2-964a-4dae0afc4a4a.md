# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation

_Source: `https://github.com/Accenture-NEU/312826_Integration-Hub.git`
 @ `8c250dea7eb3`
_

## Overview
**Purpose.** This repository implements the 'Integration Hub' / 'Journey Builder' — a multi-tenant AI orchestration platform that mediates chat completions, agent-to-agent (A2A) workflows, and durable journey execution across enterprise SaaS connectors. Two production trees anchor the system: `src/reinvention_ai_integration_hub` is a FastAPI service that authenticates tenants (Keycloak/JWT), routes LLM calls through an embedded LiteLLM proxy (`services/litellm_service`), plans and matches agents to workflow steps (`agent_matching`, `core`, `services`), and streams SSE responses; `src/execution_service` is a companion Temporal-backed service that compiles plans into DAGs and executes them step-by-step through MCP tools, registered agents, or LLM fallback, with human-in-the-loop gates (`executor/temporal`, `core`). Both services share Pydantic models, tenant/agent registry repositories, and a Control Team event-emission layer. The dependency graph is unusually flat — 109 modules, only 9 recorded edges, no cycles — because most inter-module coupling is dynamic (FastAPI DI, lazy imports for Temporal sandbox compatibility, protocol dispatch). The static edges that do exist confirm that `config` is the most-depended-on node (fan-in 6), used by SHARED-001 residency components (`api`, `enforcement`, `metadata`, `router`), the HUB-006 shim, and LiteLLM tests, while `tests` is reused by three spikes (HUB-003, HUB-006, SHARED-001) as their reference validation harness. Around this production core sit six numbered spikes (HUB-001…HUB-006, SHARED-001, SHARED-002) that prototype Temporal multi-tenancy, MCP servers, journey manifest compilation, Kafka event backbone, secure connector gateways, and regional data residency, plus a reusable `event-library` for Kafka publishing, Alembic `migrations` with per-environment seed data, and Kubernetes/Helm deployment manifests.

**Architecture style.** modular monolith with spike-driven R&D satellites — two cooperating FastAPI services (`reinvention_ai_integration_hub` and `execution_service`) composed via HTTP/Temporal rather than imports, surrounded by isolated prototype modules and shared infrastructure (config, tests, event-library)
**Primary domain.** Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases

**Key capabilities:**
- Multi-tenant chat completion gateway with semantic Redis caching, streaming SSE, and per-tenant model allowlists via an embedded LiteLLM proxy
- Journey/workflow planning and agent matching (hybrid LLM + A2A capability scoring, single-shot ranking) against a tenant-scoped agent registry
- Durable journey execution on Temporal with DAG-based step orchestration, MCP tool dispatch, retries, and human-in-the-loop approval gates
- Agent-to-Agent (A2A) protocol integration for agent discovery, delegation, and marketplace-agent OAuth/on-behalf-of token exchange
- Secure connector mediation with OPA policy enforcement, threat validation, PII response filtering, and audit trails (HUB-006 pattern)
- Multi-region tenant data residency routing and enforcement (SHARED-001 pattern)
- Kafka-based Control Team event emission for lifecycle observability across streams, journeys, and step executions
- Alembic-managed schema evolution with per-environment (demo/dev/uat/devops) tenant and agent seed data

> _Evidence_: `.env.example:1`, `.github/instructions/coding.instructions.md:1`, `.github/workflows/integrationhub.yml:1` (confidence 0.80)

## Business Capabilities
### Context: `agent orchestration / demo environment seeding`
- **demo02** — Provides seed data for the demo02 demonstration environment, defining a set of orchestrator and specialized agent configurations (including capabilities, API endpoints, authentication, and metadata) used to initialize the system during database migrations or environment bootstrapping. This module is isolated in the dependency graph, serving as static JSON fixture data consumed by migration or seeding tooling.

### Context: `agent registry / configuration management within an agent execution platform`
- **repositories** — Provides data access for agent registry entries, exposing CRUD operations over agent configurations. Supports a dual-mode implementation: PostgreSQL-backed persistence for production and local JSON file storage for mock/testing scenarios. This module is currently isolated in the dependency graph, suggesting it is a leaf repository layer to be consumed by higher-level services within the execution_service.

### Context: `agent-to-agent (a2a) protocol integration and agent discovery/matching within an ai agent orchestration hub`
- **a2a** — Implements the Agent-to-Agent (A2A) protocol integration layer for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` exposing FastAPI endpoints for publishing Agent Cards and matching agents by skills, (2) an `A2AClientAgent` for delegating tasks to and executing work on remote agents following the A2A protocol, and (3) an `A2ASDKAdapter` that bidirectionally converts between the project's internal `a2a_protocol` models and the official `a2a-sdk` types. Together these enable both inbound agent discovery and outbound task delegation over A2A while preserving compatibility with existing internal models. The graph reports this module as isolated, so no other modules in the tracked graph currently import from or into it.
  - Routes: `GET /.well-known/agent-card.json`, `GET /.well-known/agent.json`, `GET /v1/a2a/agents`, `GET /v1/a2a/agents/{agent_id}`, `GET /v1/a2a/agents/{agent_id}/skills`, `POST /v1/a2a/match/skills`

### Context: `agentic workflow/journey execution orchestration (plan-driven multi-agent execution with mcp tool integration and human-in-the-loop support)`
- **executor** — This module implements the Journey Executor subsystem responsible for orchestrating the execution of normalized workflow plans within the execution service. It normalizes heterogeneous plan/agent-matching payloads into a canonical `NormalizedPlan`, sequentially executes each step through a three-tier resolution cascade (MCP tools → registered agents/direct API → LLM fallback), and streams lifecycle events as Server-Sent Events. It handles authentication for both agent-level (`AgentAuthProvider`) and marketplace agent (`marketplace_auth`) outbound calls, detects and manages Human-In-The-Loop scenarios (`HITLDetector`), matches workflow steps to concrete MCP tools (`MCPToolMatcher`/`DynamicMCPToolMatcher`), fetches presigned URL content, and persists caller tokens via Redis. The module is designed to be compatible with the Temporal workflow sandbox (via lazy loading in `__init__`) and exposes `ExecutionOrchestrator` as the primary entry point that composes `PlanNormalizer`, `StepExecutor`, and `Activity`/`ExecuteStepActivity` to bridge plans to streamed SSE output.

### Context: `ai agent integration hub — persistence layer for multi-tenant agent orchestration and workflow management`
- **repositories** — Provides the data access layer for the integration hub, encapsulating persistence logic for agent registry entries, tenant configurations, and workflow domain objects. It implements the repository pattern with support for PostgreSQL (via SQLAlchemy) and mock/JSON storage backends, and defines abstract interfaces (e.g., `WorkflowRepository`) that concrete implementations like `SQLAlchemyWorkflowRepository` fulfill. This module isolates CRUD operations, ORM mapping, and serialization concerns from the rest of the application.

### Context: `ai agent orchestration / workflow-to-agent matching`
- **agent_matching** — Provides agent matching strategies that pair workflow steps with suitable agents from a registry. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and exposes two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based scoring, and `SingleShotAgentMatcher`, which uses a single LLM call to rank agents across all steps with validation, dependency resolution, and retry logic. The module appears to be currently isolated in the module dependency graph (no fan-in or fan-out recorded), though its files reference agent registry services, MCP connectors, tenant config repositories, A2A clients, and prompt templates.

### Context: `ai agent orchestration and integration platform (llm tool-calling, mcp/a2a protocol integration)`
- **core** — Provides the core orchestration and execution layer for the Reinvention AI Integration Hub, encompassing agentic conversation loops with LLM tool calling, MCP (Model Context Protocol) tool discovery and execution, Agent-to-Agent (A2A) protocol communication, planning workflows with validation and state machines, and dynamic skill/prompt loading. It coordinates multi-turn LLM interactions, handles tool approval flows, sanitizes messages, routes tool calls to MCP servers with tenant-based filtering, and emits SSE events for real-time planning lifecycle updates.

### Context: `ai assistant tooling / mcp server for journey workflow compilation and execution`
- **mcp-server** — Standalone spike (HUB-002) implementing a Journey MCP server that lets AI assistants compile, execute, and monitor Journey scripts via the MCP protocol. It exposes tools (`journey.compile`, `journey.run`, `journey.status`) built on FastMCP, backed by a thread-safe `SessionManager` for tracking definitions, runs, and sessions, with Pydantic `schemas` defining the wire contracts. Packaged as a Docker container running on port 8126. The graph marks this module as isolated — it has no in-repo dependents or dependencies and functions as a self-contained prototype.

### Context: `ai model gateway / multi-provider llm proxy infrastructure`
- **server** — Provides the runtime configuration and launcher for a self-hosted LiteLLM proxy server that fronts multiple AI providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The `start_server.py` script bootstraps the process by verifying/installing dependencies, loading environment variables from `.env`, and spawning the LiteLLM proxy subprocess against `config.yaml`, which declares the `model_list` and per-model `litellm_params` routing. This module is isolated in the dependency graph, functioning as a standalone operational entrypoint rather than a library consumed by other modules.

### Context: `ai workflow orchestration / mcp tool routing for market research`
- **executor** — Provides the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context Protocol) tool invocations. It exposes two matching strategies: `MCPToolMatcher`, a lightweight heuristic matcher tailored for market-research workflows, and `DynamicMCPToolMatcher`, an LLM-driven semantic matcher that resolves steps against tools discovered at runtime. The package uses lazy `__getattr__` loading to defer heavy imports until accessed. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a standalone component intended to be wired in by higher-level orchestration code.

### Context: `ai-powered enterprise workflow/journey orchestration and agent integration platform`
- **services** — This module implements the service layer of the Reinvention AI Integration Hub, orchestrating business logic for AI-powered journey building, workflow planning, and conversational agent flows. It provides services for agent registry management with in-memory caching (`AgentRegistryService`), document retrieval and RAG-based context injection (`DocumentRetrievalService`, `ContextBuilderService`, `DocumentProcessor`), conversation handling (`ConversationIntentDetector`, `ConversationSummarizer`, `ConversationBuilderService`, `FormMetadataExtractor`), workflow planning and execution (`PlanningService`, `WorkflowMatchingService`, `WorkflowPlanParser`, `JourneyBuilderService`, `ExecutionServiceClient`), LLM response evaluation (`EvaluationService`), Redis-backed LLM caching (`RedisLlmCacheService`), skill classification (`SubskillClassifier`), and marketplace manifest transformation (`transform_marketplace_manifest`). The `JourneyBuilderService` acts as the central orchestrator composing most of the other services in this package with core orchestration, repositories, and helpers modules.

### Context: `ai/llm integration and orchestration hub (multi-tenant ai service gateway)`
- **reinvention_ai_integration_hub** — Serves as the top-level package for the AI Integration Hub, providing a FastAPI application (`app.py`) that acts as the main web server entry point. It configures HTTP routes for chat, evaluation, health checks, models, and agents; wires up middleware, exception handlers, and application lifecycle hooks (startup/shutdown); runs Alembic database migrations; and initializes supporting services such as the execution service client, agent registry, Redis LLM cache, tenant database, and control team event emitter. The package is currently isolated in the dependency graph, indicating it is a standalone service.

### Context: `ai/llm integration hub — streaming response orchestration, claude agent skills, and journey/step lifecycle management`
- **helpers** — Provides shared helper utilities for the reinvention_ai_integration_hub, including SSE stream response building (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), metadata assembly (`MetadataBuilder`), Claude Agent Skill loading with hot-reload and YAML front-matter parsing (`ClaudeSkillLoader`), stateless journey progress tracking from conversation history (`JourneyContextTracker`), and a standalone CLI tool (`populate_marketplace_info.py`) for populating agent marketplace metadata into a Postgres registry. Together these modules standardize how streaming LLM output, journey/step events, metadata, and skill definitions are produced and consumed across the hub.

### Context: `ai/llm integration platform http api layer (chat completions, agent registry, model catalog, evaluation)`
- **routers** — Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing REST endpoints across several domains: chat completions with semantic caching and streaming support (`chat.py`), agent registry CRUD and status management (`agents.py`), evaluation result retrieval (`evaluation.py`), model listing with tenant-aware allowlists proxying to LiteLLM (`models.py`), and service health/root informational endpoints (`health.py`). Each router handles authentication, request validation, and delegates business logic to underlying services and repositories. The package `__init__.py` aggregates `chat` and `health` routers for consumption by the main application entry point.
  - Routes: `DELETE /{agent_id}`, `GET /`, `GET /health`, `GET /journeys/{journey_id}/reconnect/stream`, `GET /models`, `GET /{agent_id}`

### Context: `ai/llm integration platform — multi-tenant orchestration of chat completions, agent registries, agent-to-agent protocols, and workflow planning`
- **models** — This module centralizes all Pydantic data models used across the Reinvention AI Integration Hub, defining the schemas for tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with lifecycle operations, the Agent-to-Agent (A2A) Protocol v1.0 (agent cards, tasks, messages, authentication), context building from Enterprise Memory, workflow planning and execution, and evaluation result tracking. It acts as the shared type/schema layer for the application, exporting core models via its `__init__.py` for use by other modules. The graph indicates this module is currently isolated (no fan-in/fan-out edges detected), suggesting it is either consumed dynamically or the graph analysis did not capture its consumers.

### Context: `ai/llm integration testing — test result artifacts for litellm service validating connector performance, multi-tenant access controls, and rate limiting`
- **output** — This module serves as an output artifact directory for the LiteLLM service test suite, storing JSON files that capture results from various test executions. It archives performance benchmark comparisons between SDK and Proxy connectors, multi-model performance metrics, tenant-based access restriction validation results, and throttling/rate-limiting test outcomes. The module is isolated with no code dependencies, functioning purely as a persistent record of test runs with timestamped filenames for historical tracking and debugging.

### Context: `api connector configuration / data governance (auth, pii, rate limiting)`
- **config** — Provides centralized configuration management for API connectors within the HUB-006 spike, loading and parsing JSON configuration files that define authentication strategies, filtering rules, sensitive fields, PII patterns, and rate limits. The module is currently isolated in the dependency graph, indicating it is either a standalone spike component or not yet integrated with other modules.

### Context: `api gateway / service orchestration for a journey-processing system (likely agent memory or workflow domain)`
- **hub** — Implements the Hub service for the SHARED-002 spike — a FastAPI-based API gateway that receives `JourneyRequest` payloads via HTTP and forwards them to a downstream memory service (configured via environment) using `httpx`. Includes a `Dockerfile` for containerized deployment with Python 3.12 and uvicorn hot-reload. The module is isolated in the dependency graph (no in-repo fan-in or fan-out), suggesting it runs as a standalone service that communicates with peers over the network rather than via code imports.
  - Routes: `GET /health`, `POST /journey`

### Context: `api testing / qa tooling for an agent orchestration and workflow ('journey builder') service`
- **jounery builder service** — Provides a Bruno API collection ('Journey Builder API') containing HTTP request definitions for manually testing and interacting with the Journey Builder service. Covers agent lifecycle operations (register standard/marketplace agents, get, list, update status, delete), model discovery, health checks, and chat/workflow execution endpoints including both streaming and non-streaming chat completions and workflow step execution streaming. This module is isolated in the dependency graph (no fan-in or fan-out) and functions as a standalone developer/QA testing artifact rather than a runtime code dependency.

### Context: `authentication & authorization (keycloak/oauth2/jwt)`
- **auth** — Provides authentication and authorization services for the reinvention_ai_integration_hub, centered on Keycloak integration. It handles JWT Bearer token validation using JWKS-fetched signing keys, OAuth 2.0 token exchange (RFC 8693), and role/permission-based access decisions. Exposes FastAPI dependency injection (`get_token_claims`) that verifies incoming tokens, extracts user and realm claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for downstream emitters.

### Context: `authorization / policy configuration`
- **opa** — Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike. Contains a single Rego policy file (`policy.rego`) that defines authorization rules; presently a permissive `allow` rule used for local development that grants access to all requests. This module is isolated in the dependency graph and is intended to be loaded by an OPA runtime rather than imported by other code modules.

### Context: `backend application configuration / infrastructure setup`
- **Provides the core configuration package for the backend application** — Provides the core configuration package for the backend application. It defines a `Settings` class that centralizes loading of environment variables, including backend service URLs, MCP server endpoints, and Kafka connection parameters, making them available to other parts of the application. Currently isolated in the dependency graph with no known internal consumers or dependencies.

### Context: `backend application package initialization for the hub-001 spike`
- **app** — Marks the `app` directory as a Python package for the HUB-001 backend spike, enabling its submodules to be importable. Currently isolated with no fan-in or fan-out module dependencies, serving purely as a package initialization anchor.

### Context: `ci/cd automation and devops for a python-based integration hub deployed to kubernetes/eks`
- **Defines the GitHub Actions CI/CD workflow for the Integration Hub application** — Defines the GitHub Actions CI/CD workflow for the Integration Hub application. This module orchestrates the build, test, and deployment pipeline to Amazon ECR and EKS by delegating execution to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the centralized `Accenture-NEU/312826_ci-cd` repository. It is an isolated infrastructure/automation module with no in-repo dependencies.

### Context: `cross-cutting infrastructure utilities for ai integration hub — event telemetry/observability and request tracing`
- **utils** — Provides shared utility functionality for the Integration Hub, including a comprehensive Control Team event emission subsystem (lifecycle events for streams, journeys, and step executions with JWT/trace context tracking and Kafka publication) and validation/sanitization helpers for API tracing headers. Also documents the Control Team event schemas via `CT_Events_README.md`. Currently isolated in the dependency graph with no recorded intra-project fan-in or fan-out.
  - Routes: `GET /example`

### Context: `customer journey / messaging configuration test fixtures`
- **configs** — Provides sample JSON configuration fixtures for the SHARED-002 spike, containing example journey request payloads (tenant identifier, action type, message content) used for testing or demonstrating journey-related functionality. This module is isolated with no code dependencies.

### Context: `data governance / policy-enforced connector mediation for compliance (likely part of a data hub or integration platform spike)`
- **gateway** — Provides a mediating gateway layer that intercepts all connector requests to enforce governance controls before they reach downstream connectors. The `ConnectorGateway` composes policy enforcement (residency and OPA checks), authentication token exchange via a shim, response filtering, and audit trail recording — centralizing compliance and security concerns for connector interactions. The module is currently isolated in the dependency graph (spike code), integrating internally with `audit`, `policy`, `shim`, and `connectors` submodules.

### Context: `database migration tooling / devops utilities`
- **scripts** — Provides operational/maintenance scripts for the project, currently containing a standalone utility (`check_migration_state.py`) that verifies whether the database's current Alembic migration matches the expected head revision. This module is isolated in the dependency graph and is intended to be invoked directly as a CLI tool rather than imported by other modules.

### Context: `database schema and seed-data lifecycle management for a multi-tenant integration hub / agent registry platform`
- **versions** — Contains the ordered Alembic migration revisions that build and evolve the Integration Hub's database schema and seed data. Revision 0001 creates the baseline tables `ih_tenant_configs` and `agent_registry` with indexes; 0002 seeds tenants and agents from environment-specific JSON seed files (resolving env-var placeholders based on `APP_ENV`). Subsequent revisions incrementally patch tenant `llm_cache_config` (Redis URLs, semantic rerank/embedding config, cache tuning thresholds, rerank model, removal of `qwen` from `allowed_models`) and agent runtime configurations in `agent_registry` (updating input/output schemas, timeouts, and enabled flags for agents like `codebuilder-009`, `deployer-010`, and the reverse-engineering agent). This module is an isolated migration package (no fan-in/fan-out in the graph) executed by Alembic tooling rather than imported at runtime.

### Context: `database schema versioning and migration management`
- **Provides the Alembic database migration infrastructure for the project** — Provides the Alembic database migration infrastructure for the project. Contains the migration environment configuration (`env.py`) that bootstraps schema migrations in both offline (SQL generation) and online (live DB connection) modes, the Mako template (`script.py.mako`) used to scaffold new revision files, and a README documenting migration workflows and CLI usage. This module is isolated in the dependency graph — it is invoked externally via the Alembic CLI rather than imported by other application modules, though at runtime it pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

### Context: `demo/seed data provisioning for a multi-agent system`
- **demo01** — Holds static seed data for the 'demo01' demonstration environment, specifically an `agents.json` file that predefines a set of agent instances (orchestrator, architect, and specialized agents) along with their runtime configurations, skills, and authentication credentials. This module is consumed at system initialization / database seeding time to bootstrap a working demo deployment. It has no code dependencies and is isolated in the module graph.

### Context: `developer tooling / local environment bootstrap`
- **scripts** — Provides cross-platform developer convenience scripts (PowerShell for Windows, Bash for Unix-like systems) that bootstrap the local development environment for the SHARED-002 spike by changing to the project root and invoking `docker-compose up --build -d` to build and start services in detached mode. This module is isolated in the dependency graph, serving purely as an operational entry point rather than as an importable code dependency.

### Context: `developer tooling / local infrastructure setup for a distributed services spike`
- **SHARED-002** — Provides a self-contained local development environment for the SHARED-002 spike, orchestrating a full stack of backend infrastructure via Docker Compose (Kafka, Postgres, Redis, Qdrant, Temporal, OPA, Keycloak) alongside custom `hub` and `memory` services, with README documentation guiding developer setup and workflow. As an isolated module with no code-level fan-in or fan-out, it functions as a standalone environment scaffold rather than a consumed dependency.

### Context: `developer/architecture documentation for an integration hub platform`
- **Houses architectural and process documentation for the Integration Hub system** — Houses architectural and process documentation for the Integration Hub system. Includes a draw.io diagram (`IH_architecture.drawio`) and markdown documents describing the overall system architecture (`architecture.md`), the Marketplace agent authentication model with on-behalf-of token exchange (`marketplace_agent_auth.md`), and a QA handover guide for the reverse-engineering flow that generates documentation from Git repositories (`reverse_eng_qa_handover.md`). This module is isolated in the dependency graph — it contains no code and is not imported by other modules, serving purely as reference material for developers, architects, and QA engineers.

### Context: `devops agent orchestration / system seeding`
- **devops11** — Provides seed data for initializing the devops11 environment's agent registry, defining an orchestrator agent alongside specialized agents (code generation, deployment, monitoring) with their capabilities, API endpoints, authentication methods, and metadata. This module is isolated in the dependency graph and serves as a static data fixture consumed during migrations or environment bootstrapping.

### Context: `distributed workflow orchestration infrastructure`
- **temporal_service** — Provides shared Temporal workflow infrastructure for the Integration Hub monorepo, wrapping the Temporal SDK client for connection management and exposing singleton accessors for a Temporal client and worker. Includes Docker Compose orchestration for running the Temporal server, UI, and PostgreSQL backend, plus environment configuration templates covering connection settings, task queues, worker concurrency, retries, timeouts, and human-in-the-loop parameters. This module appears isolated in the dependency graph, serving as standalone infrastructure to be consumed by other services requiring durable workflow execution.

### Context: `durable workflow orchestration for agent-driven journey/plan execution with human-in-the-loop approvals`
- **temporal** — Implements the Temporal-based execution backend for journey/plan orchestration in the execution service. It defines durable Temporal workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) and their supporting activities (`resolve_and_execute_step`) for executing agent steps with DAG-based dependency resolution, parallel execution with throttling, retry logic, and human-in-the-loop (HITL) gates for step selection and approval. It provides a client (`ExecutorTemporalClient`) for starting/querying/signaling workflows, an SSE streaming bridge (`TemporalExecutionStreamHelper`), and an embedded per-tenant worker (`EmbeddedTemporalWorker`). Internal helpers cover DAG utilities, error classification for retryability, HITL signal handling, and tool execution orchestration. This module is self-contained (isolated in the dependency graph) and encapsulates all Temporal-specific concerns behind the executor API.

### Context: `enterprise ai assistant orchestration — prompt/skill specifications for a journey builder platform driving multi-phase transformation, modernization, and itsm remediation workflows`
- **skills** — This module contains markdown-based skill specifications and prompt instructions that define the behavior, workflows, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder system. It codifies operational rules for conversational agents including enterprise knowledge Q&A (`ask_mode`), ITSM incident remediation (`itsm_engineering`), and multiple variants of journey-planning assistants (`journey_builder`, `nond_journey_builder`, `ump_journey_builder`, plus corresponding skill catalogs `skills`, `nond_skills`, `ump_skills`). It also documents the SSE event protocol (`planning_orchestrator`) used for real-time backend-to-frontend streaming. The module is isolated in the dependency graph (no code fan-in/out), functioning as a standalone prompt/specification library consumed at runtime by LLM agents rather than imported by other code modules.

### Context: `enterprise integration / secure connector gateway for third-party saas platforms (salesforce, servicenow, zendesk)`
- **HUB-006** — Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector integration service (Salesforce, ServiceNow, Zendesk) with Docker/Docker Compose deployment, environment configuration templates, a top-level test runner (`run_tests.py`) that delegates to the `tests` module, and architecture documentation (Mermaid sequence diagrams and draw.io UML) describing request flow through the Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

### Context: `enterprise saas integration / third-party crm & itsm connectors`
- **connectors** — Provides mock third-party service connectors for the HUB-006 spike, simulating integrations with Salesforce (accounts, queries, contacts, leads), ServiceNow (incidents, change requests), and Zendesk (support tickets, users) enterprise systems. Each connector handles token/OAuth authentication, returns hardcoded mock data (including PII for testing), and emits audit events for request/response tracking. The package is self-contained (isolated in the graph) and exposes each connector submodule via its `__init__.py` as an aggregated entry point.

### Context: `event streaming / kafka messaging infrastructure`
- **event-library** — Packages a reusable Kafka event-producer library (`reinvention-ai-kafka`) with build metadata and consumer-facing documentation. The `pyproject.toml` declares Poetry-based build configuration and pins the `kafka-python` runtime dependency, while the `README.md` documents installation, initialization, event-sending usage, environment-variable configuration, and the intended module layout (init, event sending, types). This module is isolated in the dependency graph — it stands alone as a distributable library with no in-repo consumers or dependencies indexed.

### Context: `event streaming / manifest lifecycle event backbone (logistics or shipment orchestration)`
- **HUB-004** — Isolated spike (HUB-004) prototyping Kafka Event Backbone integration for manifest journey and step events. Provides the local infrastructure definition (`docker-compose-kafka.yaml` with Zookeeper, Kafka broker, Schema Registry, and Kafka UI), Python configuration bindings for connecting to that stack (`config.py`), topic and schema-evolution design documentation (`TOPIC_DESIGN.md`), and setup/verification instructions (`README.md`). It defines the single `manifest-events` topic partitioned by manifestId and establishes correlation-ID conventions for observability. As an isolated spike with no fan-in or fan-out in the graph, it is exploratory scaffolding not yet consumed by other modules.

### Context: `event streaming / messaging infrastructure for manifest event publishing`
- **producer** — Provides a Kafka producer module for emitting manifest journey and step events to Kafka topics using Avro serialization with schema registry integration. Encapsulates schema loading, payload normalization, message key generation, and delivery callbacks. This module is currently isolated within the HUB-004 spike, with no internal fan-in or fan-out to other tracked modules.

### Context: `event streaming infrastructure setup (kafka topic and avro schema provisioning for manifest events)`
- **scripts** — Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike. `create_topics.sh` provisions the `skyhigh.manifest.events.v1` topic (3 partitions) via a dockerized `kafka-topics` CLI and lists topics for verification, while `register_schemas.sh` registers the corresponding Avro schema (`manifest_event.avsc`) under the subject `skyhigh.manifest.events.v1-value` against a Schema Registry via `curl`. The module is isolated in the dependency graph and functions as standalone setup tooling.

### Context: `event-driven logistics/manifest tracking (kafka integration testing for a control-tower spike)`
- **tests** — Provides an integration test suite (isolated from other modules per the graph) that validates the HUB-004 spike's Kafka pipeline end-to-end, exercising `kafka_producer`, `control_tower_consumer`, and their configuration to verify event emission, consumption, field deserialization, correlation ID preservation, and latency requirements for manifest journey and step events.

### Context: `event-driven messaging / control tower manifest event consumption (kafka + avro)`
- **consumer** — Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via a Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module is isolated in the dependency graph (no internal fan-in/fan-out) and appears to be a standalone spike prototype under HUB-004.

### Context: `event-driven messaging / kafka event publishing infrastructure`
- **event_library** — Provides a Kafka-based event publishing library that offers a high-level `send_event` convenience API for emitting structured, traced, and enriched events to Kafka topics. It manages producer connections, derives topic names from event types, wraps events in standardized envelopes with OpenTelemetry tracing and JWT-derived context, and loads configuration (bootstrap servers, topic prefix) from environment variables. The module is currently isolated in the dependency graph, indicating it's a standalone reusable library intended to be consumed by external services.

### Context: `event-driven messaging / kafka event publishing test harness`
- **tests** — Provides the pytest test suite for the event-library, exercising `send_event` and related event-context helpers to verify JWT-based sender enrichment, OpenTelemetry trace propagation, envelope validation, and Kafka header construction. It is an isolated test module with no fan-in or fan-out to other project modules.

### Context: `event-driven workflow/journey orchestration schema contracts`
- **schemas** — Provides Avro schema definitions for event records used in the HUB-004 spike, including `JourneyEvent` for journey-level events, `StepEvent` for step-level workflow events, and a unified `ManifestEvent` that consolidates both journey and step events with shared correlation tracking and extensible payloads. This module is isolated with no code-level dependencies, serving purely as a schema contract layer for event serialization.

### Context: `integration hub — database provisioning and tenant/agent registry infrastructure`
- **Provisions and initializes the Integration Hub PostgreSQL database** — Provisions and initializes the Integration Hub PostgreSQL database. Defines the schema for tenant configuration (`ih_tenant_configs`) and agent registry (`agent_registry`) tables, and provides a standalone setup script that loads environment configuration, verifies dependencies, creates the database if absent, applies the schema, and optionally seeds sample data from JSON files. This module is isolated in the dependency graph and functions as a one-shot bootstrap/administrative utility rather than a runtime dependency of other modules.

### Context: `integration security testing for a saas connector hub (identity/token exchange, policy, audit, and pii filtering across salesforce/servicenow/zendesk)`
- **tests** — Provides the comprehensive test suite for the HUB-006 spike, validating end-to-end behavior of the Hub-Gateway-Shim architecture including secure token exchange, policy enforcement, response filtering, audit logging, data residency, and threat validation. Contains connector-specific integration tests for Salesforce (OAuth Password), ServiceNow (API Key), and Zendesk (OAuth 2.0 JWT Bearer), each exercising authentication flows, CRUD/query operations, PII filtering, and audit trail correctness. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with being a spike-local test harness that imports the spike's `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim` components directly.

### Context: `integration/workflow orchestration hub`
- **hub** — Provides the central `hub` package that coordinates integration workflow execution. The `IntegrationHub` class in `integration_hub.py` orchestrates workflow runs by dispatching connector steps through a gateway and recording every interaction via an audit trail. The package `__init__.py` re-exports functionality from `integration_hub` to expose it at the package level. This module is isolated in the dependency graph (no fan-in or fan-out to other tracked modules), suggesting it is a self-contained spike prototype.

### Context: `journey workflow orchestration / api latency benchmarking spike`
- **rest-api** — Provides a standalone FastAPI REST API server used as a baseline for latency comparison against an MCP server implementation. It exposes endpoints to compile journey definitions, asynchronously execute multi-step journey workflows, poll execution status, and perform health checks. This is an isolated spike module (HUB-002) for benchmarking purposes and does not integrate with other modules in the codebase.
  - Routes: `GET /`, `GET /api/journey/status/{runId}`, `GET /health`, `POST /api/journey/compile`, `POST /api/journey/run`

### Context: `kubernetes deployment / infrastructure for the integration-hub service`
- **k8s** — Provides the complete Kubernetes deployment manifests for the integration-hub service, including workload definition (`deployment.yml`), network exposure (`service.yml`, `ingress.yml`), configuration and secrets management (`configmap.yml`, `secret.yml`), identity (`serviceaccount.yml`), logical isolation (`namespace.yml`), and Kustomize-based assembly (`kustomization.yml`). This module is self-contained infrastructure-as-code with no code dependencies on other modules; it packages the runtime deployment topology for the integration-hub API in a Kubernetes cluster.

### Context: `llm inference / ai model integration`
- **client** — Provides a unified client facade for LiteLLM model inference within the integration hub, abstracting the choice between SDK-based and Proxy-based connectors. It exposes a single entry point that handles initialization, streaming and non-streaming completion requests, model discovery, and health checks by delegating to the appropriate underlying connector implementation.

### Context: `llm integration / model inference gateway`
- **connectors** — Provides connector implementations for interfacing with LiteLLM in two modes: direct SDK-based access (`SDKConnector`) for in-process model inference, and HTTP-based access (`ProxyConnector`) for communicating with a remote LiteLLM Proxy Server. Both connectors expose a consistent surface for completions, streaming completions, model listing, and health checks, enabling the parent `litellm_service` to abstract over deployment topology. This module is currently isolated in the dependency graph and acts as a self-contained integration layer.

### Context: `llm integration testing / multi-tenant ai gateway validation`
- **test** — Provides a test/validation suite for the LiteLLM service, exercising client behavior across multiple scenarios: SDK-vs-proxy performance comparison, multi-model routing through the proxy, transcript summarization (CLI and library), tenant-based model access restrictions, and rate-limit/throttling validation. Each test script loads configuration via `dotenv` and the `config` module, invokes the `LiteLLMClient` from `client.client`, collects metrics (latency, tokens, success/failure), and produces JSON reports for regression and operational verification.

### Context: `llm prompt engineering / ai integration`
- **prompts** — Central repository for prompt templates used across the AI integration hub, organizing prompts by functional area including agent ranking, journey synthesis, skill inference, summarization, ask-mode intent classification, and evaluation. Currently, most submodules are placeholders, with `ask_mode_intent` being the primary populated module providing the `ASK_MODE_INTENT_PROMPT` for classifying user queries as either contextual questions requiring RAG retrieval or general chat. The graph indicates this module is isolated, suggesting prompts are either not yet wired into consumers or accessed dynamically.

### Context: `llm proxy infrastructure / multi-tenant ai gateway`
- **litellm_service** — Self-contained deployment module that packages and configures a LiteLLM proxy server for multi-tenant LLM routing across 30+ providers (OpenAI, Anthropic, Gemini, Groq). It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) composing a PostgreSQL backend, the LiteLLM proxy, and an MCP config sync sidecar. The module handles configuration loading (`Config`), health checks (`healthcheck.py`), and synchronization of MCP server definitions from a YAML file into the LiteLLM database (`sync_mcp_servers_to_db`). The module is isolated (no in-repo imports or importers), operating as a standalone infrastructure/proxy service.

### Context: `marketplace api testing / oauth secret management`
- **Marketplace API** — Contains a Postman collection for the Marketplace API, defining a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details for a given contribution ID from AWS Secrets Manager via the Model Context Protocol (MCP). It serves as an API testing/documentation artifact rather than executable code, isolated from other modules in the repository.

### Context: `mcp (model context protocol) server infrastructure spike / proof-of-concept`
- **HUB-002** — Contains the HUB-002 spike: a Minimal Journey MCP (Model Context Protocol) Server proof-of-concept. Provides Docker-based infrastructure scaffolding — a `docker-compose.yml` orchestrating MCP server and client containers with service dependencies, volume mounts, port mappings, and environment variables; a `.dockerignore` to optimize build context; and a `README.md` documenting validation results, setup, testing, deployment, and API references. The module is isolated in the dependency graph, indicating it is a standalone experimental spike not consumed by or consuming other modules in the repo.

### Context: `mcp (model context protocol) tooling / journey orchestration client`
- **mcp-client** — Standalone spike (HUB-002) implementing an MCP (Model Context Protocol) client called `canvas` that orchestrates journey execution against an MCP server. It loads journey manifests from JSON files, invokes MCP tools to compile and run journeys, and streams real-time progress updates back to the caller. The module is self-contained (isolated in the dependency graph) and packaged with a Dockerfile and requirements.txt for containerized execution.

### Context: `mcp server integration/performance testing for journey orchestration`
- **tests** — Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, validating journey workflow operations (compile, run, status), server connectivity, session management (persistence, concurrency, isolation), error handling, and performance benchmarking that compares MCP tool-call latency against equivalent REST API calls. Each test module is runnable standalone via a `main` entry point. The module is isolated in the dependency graph, indicating it exercises the MCP server externally through the `fastmcp` client rather than importing local project code.

### Context: `multi-region / multi-tenant data residency and routing infrastructure`
- **tests** — Provides the test suite for the SHARED-001 spike, validating multi-region tenant infrastructure. Contains unit tests for region routing, data residency enforcement, and global metadata access, plus end-to-end integration tests that exercise the full flow across `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata`. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with its role as a leaf-level test package.

### Context: `multi-region data residency / tenant data compliance and geo-routing`
- **SHARED-001** — Contains a self-contained spike (SHARED-001) demonstrating a Multi-Region Data Residency Pattern, ensuring tenant data stays within designated regions for compliance. Provides project-level scaffolding — configuration loading via `.env`, Python dependencies, documentation, and a top-level test orchestrator that runs the spike's regional routing, data residency, global metadata, and end-to-end test suites from the `tests` module and reports acceptance criteria results.

### Context: `multi-region data residency and tenant access enforcement`
- **enforcement** — Enforces regional data access policies for tenants, ensuring that access requests respect the tenant's designated home region. It composes region configuration data from the `config` module to validate tenant-region bindings, authorize cross-region access checks, and block unauthorized cross-region data access. This is a leaf enforcement layer within the SHARED-001 spike, currently with no internal consumers.

### Context: `multi-region tenant data residency / regional data governance`
- **api** — Provides the FastAPI-based HTTP entrypoint for the SHARED-001 spike on multi-region tenant data residency. It exposes REST endpoints (`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, `test_cross_region_access`) that route tenant requests to the correct regional data store while enforcing residency rules, composing the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components and reading settings from `config`.
  - Routes: `GET /`, `GET /api/region/{region}/tenants`, `GET /api/tenant/{tenant_id}/data`, `GET /api/tenant/{tenant_id}/metadata`, `POST /api/test/cross-region-access`

### Context: `multi-tenant / multi-region metadata management`
- **metadata** — Provides a centralized metadata layer for the SHARED-001 spike, exposing a `GlobalMetadataStore` that tracks tenant configuration and tenant-to-region mappings across all regions. It supports tenant existence checks, region lookups, and configuration retrieval, drawing tenant/region definitions from the `config` module it depends on.

### Context: `multi-tenant / multi-region request routing`
- **Provides tenant-to-region routing logic for a multi-region system** — Provides tenant-to-region routing logic for a multi-region system. It maps tenants to their assigned geographic regions, validates region identifiers, and routes requests accordingly by consuming tenant/region mapping data from the `config` module.

### Context: `multi-tenant ai agent platform provisioning / development environment seeding`
- **dev01** — Provides development-environment (dev01) seed data as static JSON fixtures for database migrations. Contains initial agent definitions (orchestrator plus coding, research, and analysis agents with capabilities, endpoints, auth, and runtime parameters) and tenant configuration (LiteLLM proxy, semantic LLM caching with reranking, MCP server endpoints, and agent execution parameters). This module is isolated in the dependency graph — it exports no code and is consumed by migration/seeding tooling at deployment time to bootstrap a dev tenant.

### Context: `multi-tenant ai agent platform provisioning / environment seeding (uat)`
- **uat01** — Provides seed data for the UAT01 tenant environment, defining the initial agent roster (orchestrator plus specialized SAP, Salesforce, and ServiceNow agents with their capabilities, endpoints, auth, and metadata) and tenant-level configuration (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior settings). Consumed by migration/seeding tooling to bootstrap the UAT01 tenant; this module is isolated in the code graph and holds only static JSON configuration.

### Context: `multi-tenant ai integration hub configuration (llm routing, agent registry, tenant provisioning)`
- **config** — Central static configuration directory holding JSON files that seed and parameterize the platform: LLM model parameter-compatibility rules (`model_config.json`), tenant-level settings for LiteLLM proxy, caching, MCP endpoints and whitelisted models (`sample_tenant_configs.json`), sample agent registry entries with A2A agent cards (`sample_agents.json`), a marketplace agent catalog example (`example_marketplace_agents.json`), and context-builder retrieval/source settings (`context_builder_config.json`). These files are consumed by downstream services and spikes — notably the LiteLLM service tests, the HUB-006 shim, and the SHARED-001 api/enforcement/metadata/router components — to drive tenant provisioning, model routing behavior, agent discovery, and context assembly.

### Context: `multi-tenant conversational ai / chat completion backend with workflow orchestration (journey builder / itsm integration hub)`
- **.** — This is the repository root of the Integration Hub / Journey Builder API project — a multi-tenant chat completion backend with AI orchestration capabilities. It provides top-level configuration, containerization, and process-launching scaffolding for the application: environment templates (`.env.example`), build/dependency manifests (`pyproject.toml`, `requirements.txt`, `project.json`), database migration configuration (`alembic.ini`, `entrypoint.sh`), Docker orchestration for the API, PostgreSQL, Temporal workflow engine, Redis cache, and background workers (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`), and Python entrypoint scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch the FastAPI application via uvicorn. It also contains a standalone HTML test harness (`test-chat.html`) for the streaming chat UI.

### Context: `multi-tenant memory/state persistence service`
- **memory** — Provides a standalone in-memory storage microservice for tenant-scoped action/payload data, exposed via a FastAPI HTTP endpoint and packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no direct code-level dependencies on other modules in the repo, suggesting it operates as an independent service consumed over the network.
  - Routes: `GET /get/{tenant_id}`, `GET /health`, `POST /store`

### Context: `multi-tenant multi-region data residency / data storage`
- **regions** — Provides mock region-specific data stores for a multi-tenant, multi-region system (EU, US, AP), each offering CRUD-like operations for tenant data along with region metadata. Exposes a factory function to look up the appropriate region store by region code, enabling region-based data routing. The module is isolated in the dependency graph, suggesting it is a self-contained spike/prototype for exploring regional data partitioning.

### Context: `multi-tenant saas configuration management for an ai integration hub`
- **tenantconfig** — Provides tenant configuration persistence abstraction for the integration hub, defining a `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL and local JSON-file-based mocking. Manages SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears isolated in the current dependency graph but is designed as the tenant/agent configuration data-access layer for the broader system.

### Context: `multi-tenant temporal workflow orchestration infrastructure`
- **k8s** — Provides Kubernetes deployment manifests for the HUB-001 spike, defining three per-tenant Temporal worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) that each run the Python worker module against isolated Temporal namespaces while sharing connections to the Temporal cluster and MCP services. As an isolated infrastructure module with no code-level fan-in/out, it serves as the deployment surface for operating the multi-tenant worker fleet in-cluster.

### Context: `policy enforcement / authorization and governance for multi-tenant connector invocations (data residency, classification, compliance)`
- **policy** — Provides policy enforcement for connector invocations via an Open Policy Agent (OPA) integration. Implements deny-by-default evaluation of tenant-specific policies covering connector allowlists, operation permissions, region restrictions, data classification limits, and data residency validation. This module is currently isolated (no intra-project fan-in or fan-out), suggesting it is a self-contained spike prototype for HUB-006.

### Context: `quality assurance / automated testing for an ai integration hub (agent registry, chat completions, workflow orchestration, and itsm/servicenow integrations)`
- **tests** — Provides the pytest-based test suite for the reinvention_ai_integration_hub project, covering unit and integration tests across the agent registry, chat completions API (streaming, caching, Bedrock models, query flows), routing and intent detection, workflow matching, ServiceNow client and ITSM agent responses, manifest transformation, marketplace authentication, caller token storage, Redis LLM cache keying, control team event emission, and the core IntegrationEngine. It also bundles a runnable FastAPI harness (`agent_registry_app.py`) and launcher (`start_agent_registry_server.py`) used by tests and spikes. Consumed by the `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001` modules as their validation and reference-implementation source.
  - Routes: `DELETE /v1/agents/{agent_id}`, `GET /`, `GET /health`, `GET /v1/agents`, `GET /v1/agents/cache/stats`, `GET /v1/agents/type/framework`

### Context: `repository governance / contributor guidelines`
- **instructions** — Houses contributor-facing coding instructions in Markdown form, specifying conventions such as avoiding creation of documentation about implementation changes and requiring clarification before making assumptions about requirements. This module is isolated with no code dependencies and serves as guidance metadata (likely consumed by GitHub Copilot or similar tooling that reads `.github/instructions`).

### Context: `request/observability header validation for an execution service api`
- **utils** — Provides shared utility helpers for the `execution_service`, currently focused on validating HTTP tracing and transaction-related headers (trace-id, transaction-id, product-caller) for incoming FastAPI requests. The module is isolated in the dependency graph, exposing helpers that callers within the service can import ad hoc rather than being wired into a broader import chain.
  - Routes: `GET /example`

### Context: `security & compliance auditing`
- **audit** — Provides an audit logging subsystem for capturing, storing, analyzing, and reporting security and compliance events at system boundaries. Exposes an `AuditService` (and `AuditEventType` enum) supporting event emission, retrieval, statistics, audit trail verification, evidence reporting, and JSON export across multiple tenants and regions. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a self-contained spike component.

### Context: `security / authentication middleware for connector/hub integration`
- **shim** — Provides an authentication and security shim layer that mediates credentials between upstream callers and downstream connectors. It composes an `AuthShim` (with pluggable `AuthStrategyHandler` strategies for OAuth password/JWT and API keys, plus a `ConfigurableResponseFilter` for PII redaction) with a `ThreatValidator` that enforces defense-in-depth checks (SQL injection, XSS, path traversal, rate limiting, anomaly and payload size detection) and emits audit events at security boundaries. Depends on `config` for shim configuration, and integrates with external `vault` and `audit` services for secret retrieval and security event logging.

### Context: `service infrastructure / dependency management for a shared services spike`
- **services** — Declares the Python runtime dependencies for the SHARED-002 spike's services component, pinning the web framework and supporting libraries (`fastapi`, `uvicorn`, `httpx`, `pydantic`) needed to build and run FastAPI-based HTTP services. This module is isolated in the dependency graph and serves purely as a package manifest for environment setup rather than executing code.

### Context: `spike/experiment artifacts for hub-003 (human-in-the-loop compilation outputs)`
- **compiled_outputs** — Holds compiled JSON output artifacts (branching, general compiled results, and HITL-related data) produced by the HUB-003 spike. The directory currently contains empty or placeholder JSON files intended as data sinks or resources for downstream tooling rather than executable code. The module is isolated in the dependency graph, with no importers or importees.

### Context: `test fixtures for llm-based transcript/summarization services`
- **data** — Holds static test fixture data (sample transcript text files) used by the litellm_service test suite. Contains `sample_transcript.txt` (a Q1 planning meeting transcript) and `testdata1.txt` (a customer service banking call transcript) to exercise transcript processing and summarization logic. This directory is isolated in the dependency graph as it exports no code symbols.

### Context: `test fixtures for workflow and journey orchestration`
- **data** — Holds static JSON test fixtures used by the test suite, including sample workflows (collect-to-cash, proposal development, medical device, mainframe-to-cloud migration), journey creation payloads, and GPT-4 model configuration payloads. These files provide input data for validating workflow processing, journey creation, and prompt builder functionality without depending on other modules.

### Context: `testing / qa for a journey manifest compiler (workflow orchestration dsl)`
- **tests** — Provides the test suite for the HUB-003 journey compiler spike, exercising both positive and negative flows: validating example manifests against schemas, compiling them into IR, and asserting that malformed manifests (duplicate step IDs, invalid references, missing fields, bad loop params, invalid entry steps) are rejected. Also offers a CLI-style utility (`test_manifest.py`) for manual manifest validation, compilation, and JSON output. Marked as isolated in the graph — it is not imported by other modules but drives the `compiler` package at runtime.

### Context: `uncategorised`
- **subskills** — This module is the subskill catalog for Ask Mode's dynamic skill composition system. It contains a large library of domain-specific subskill specifications (as Markdown prompt/spec files) covering readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), writers (memo, report, email, presentation, press release, proposal, meeting notes, summary, job description), analyzers (contract, financial statement, spreadsheet, feedback, survey, meeting, RFP, resume, policy, pricing, procurement spend), researchers (company, competitor, market, news, person, topic, regulation), advisors (architecture, methodology, risk, vendor, prioritization, capability, buy-vs-build), planners (project, rollout, meeting, event, onboarding, travel), communicators (crisis, status, stakeholder, announcement), transformers (style, length, format, jargon, language), auditors (bias, PII, compliance, citation, claim), reviewers (code, security, clinical trial protocol, legal discovery, healthcare claim), and integration actions (email sender, CRM updater, ticket creator, update poster, document filer). Alongside the specs, `_classifier_prompt.md` defines the LLM-based intent classifier prompt, `_config.json` holds runtime settings (thresholds, fast-path triggers, allow/deny lists), and `README.md` documents the composition architecture. Together these files are consumed by an external subskill loader/classifier to dynamically layer domain expertise onto a base Ask Mode skill without replacing it. The graph reports this module as isolated, indicating it is a leaf content directory whose consumers live outside the scanned graph (the runtime loader).

### Context: `user journey orchestration / workflow modeling`
- **schemas** — Provides JSON Schema definitions for validating Journey data structures within the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining core Journey concepts—name, type, steps, actions, conditions, and metadata—along with four specialized schemas that extend the base to enforce topology-specific constraints: linear (no branching/looping), branching (step ordering and valid branch targets), looping (requires entry point), and human-in-the-loop (all steps must be human steps). This module is isolated with no code-level dependencies and serves purely as a declarative validation contract for journey configurations.

### Context: `workflow / plan template scaffolding for data processing pipelines`
- **templates** — Provides pre-configured plan template factories that generate structured plan schemas (with steps, delays, and metadata) for standardized data processing workflows. Currently isolated in the dependency graph with no known internal consumers or dependencies, suggesting it is either a utility staged for future integration or invoked dynamically.

### Context: `workflow execution service — api testing/tooling configuration`
- **environments** — Provides Bruno API client environment configuration for the Execution Service, defining the local development target with `BASE_URL` and reusable identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`) and an auth `token` used when manually exercising Execution Service endpoints from Bruno.

### Context: `workflow orchestration / durable execution for agentic 'journey' automations with human-in-the-loop steps`
- **temporal_executor** — Provides a Temporal-based execution runtime for compiled journey manifests, spanning workflow orchestration, activity implementations, client/worker bootstrap, configuration, and CLI entrypoints. `workflows.py` defines the `JourneyWorkflow` that steps through a manifest, dispatching to activities in `activities.py` (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) to run tools, gate on human-in-the-loop approvals, and handle errors, while supporting loops and conditional edges. `client.py` and `run_executor.py` expose ways to start a worker or launch a workflow from a compiled journey file, with `TemporalConfig` centralizing connection settings. The module is isolated (no graph fan-in/out) — it's a self-contained spike demonstrating how manifests produced by the sibling `compiler` package (used only in `example_usage.py`) can be executed on Temporal.

### Context: `workflow orchestration / durable execution of user journeys`
- **core** — Provides the core Temporal-backed infrastructure for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey planning/execution state, a client (`ExecutionServiceTemporalClient`) for orchestrating journey and execution workflow lifecycle operations (create, update, query, cancel, approve steps), and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers across per-tenant task queues. This module is isolated per the graph, exposing lazy-loaded entry points that other parts of the execution service consume to interact with Temporal.

### Context: `workflow orchestration / journey execution backend`
- **backend** — Provides the backend runtime environment for executing Temporal-based journey workflows. Packages a Python 3.12 container with Temporal SDK and Kafka dependencies, and supplies operational entry-point scripts to launch compiled journey definitions as Temporal workflows (`run_journey.py`) and to inspect running workflow state on the Temporal server (`check_workflows.py`). This module appears isolated in the dependency graph, functioning as a standalone deployable service and CLI toolkit rather than a library consumed by other modules.

### Context: `workflow orchestration / journey execution context retrieval`
- **workflow_context_source** — Defines an abstraction for retrieving workflow execution context data for journeys, along with a factory for instantiating concrete implementations by source type. Currently provides a Temporal-backed implementation (`TemporalWorkflowContextSource`) that fetches context via an execution service client. The module is isolated in the dependency graph, suggesting it is either newly introduced or consumed dynamically/via string-based lookups rather than direct imports.

### Context: `workflow orchestration / journey manifest compilation for temporal`
- **HUB-003** — Hosts the HUB-003 spike, a proof-of-concept for defining and compiling journey manifest schemas targeted at Temporal workflows. Provides documentation of the manifest format and compiler, declares Python dependencies (`jsonschema`, `pydantic`), and offers a top-level `run_tests.py` entry point that orchestrates validation, compilation, and negative-case test suites from the `tests` module.

### Context: `workflow orchestration / temporal-based execution hub (spike validation)`
- **tests** — Provides integration tests for the HUB-001 spike's Temporal-based orchestration hub, validating end-to-end plan execution, worker pod failure recovery in Docker, and multi-tenant workflow isolation across separate task queues. This is an isolated test module with no fan-in/fan-out graph relationships; it exercises `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` at runtime rather than through static imports tracked in the graph.

### Context: `workflow orchestration and journey/plan execution for an automation hub integrating legacy enterprise services`
- **services** — Provides the service layer for the HUB-001 backend, centered on Temporal-based workflow orchestration. It defines two main workflow families: plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and related activities) for running data pipeline steps, and journey execution (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) supporting task steps, human-in-the-loop approvals, loops, and conditional branching. It also supplies Temporal client/worker infrastructure (`TemporalWorkflowClient`, `TemporalWorker`, `run_worker`, `run_journey_worker`), a manifest event emission pipeline to Kafka (`manifest_event_emitter`, `emit_manifest_event`), and mock clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for integrating with legacy ART/GenWizard/SynOps services. Marked as isolated in the dependency graph, so no other modules in the provided graph currently import from or feed into it.

### Context: `workflow orchestration infrastructure (temporal deployment configuration)`
- **helm** — Provides Helm chart values configuration for deploying a Temporal server with Cassandra as the persistence backend as part of the HUB-001 spike. Defines server resource allocations, Cassandra persistence settings, multi-tenant namespace initialization, and enables/exposes the Temporal UI. This is an isolated infrastructure/deployment configuration module with no code-level fan-in or fan-out.

### Context: `workflow orchestration infrastructure / multi-tenant temporal deployment spike`
- **HUB-001** — This module is an isolated spike/experiment (HUB-001) that prototypes a multi-tenant Temporal workflow engine deployment. It provides infrastructure-as-code (Docker Compose) for running Temporal server, PostgreSQL persistence, UI, and tenant-specific workers, along with a PowerShell script to register per-tenant Temporal namespaces in Kubernetes. Documentation covers acceptance-criteria verification, pod failure recovery, and Kafka integration for end-to-end workflow orchestration. It is standalone with no code-level fan-in or fan-out to other repository modules.

### Context: `workflow/journey execution orchestration (temporal-backed)`
- **services** — Provides a service layer for journey lifecycle management, exposing operations to create, update, cancel, and rerun journeys, as well as query journey/execution state and step results. Delegates the actual orchestration to a Temporal workflow client from `execution_service.core.temporal_client`. Currently isolated in the module dependency graph (no fan-in/fan-out recorded), suggesting it is either a newly introduced service layer or consumed via runtime wiring not captured statically.

### Context: `workflow/journey execution orchestration (temporal-backed) within an ai integration hub`
- **Bootstraps and exposes the execution service as a FastAPI application module** — Bootstraps and exposes the execution service as a FastAPI application module. It initializes the shared Temporal SDK client and worker for the execution namespace, starts up and shuts down the journey store service, and aggregates all execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) for mounting into a parent app. This module is self-contained per the dependency graph (no cross-module fan-in/out recorded), acting as the composition root for the execution service subsystem.

### Context: `workflow/journey execution orchestration api layer`
- **routers** — Defines the HTTP/SSE API surface of the Execution Service via FastAPI routers, exposing endpoints for the full journey lifecycle: creation and state management (`journeys.py`), execution with streaming (`execute.py`, `stream.py`), input/approval signaling (`input.py`), planning state transitions (`planning.py`), step result retrieval and mutation (`steps.py`), workflow context aggregation for Ask Mode Q&A (`context.py`), and health checks (`health.py`). Routers validate incoming requests, enforce auth via token claims, delegate persistence to `JourneyStoreService`, and coordinate Temporal workflow execution through the execution client, streaming formatted events back to clients as SSE.
  - Routes: `DELETE /{journey_id}`, `GET /execution/health`, `GET /{journey_id}`, `GET /{journey_id}/context`, `GET /{journey_id}/payload`, `GET /{journey_id}/steps/{step_id}`

### Context: `workflow/journey execution orchestration api testing`
- **Execution Service** — Bruno API collection that documents and tests the Execution Service HTTP API for managing journey workflows. It defines requests for the full journey lifecycle — creating, updating, and retrieving journeys (`Create Journey`, `Update Journey`, `Get Journey Payload`), plan approval (`Approve Plan`), execution with SSE streaming at full-journey/phase/step granularity (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), and observability endpoints (`Get Journey State`, `Get Step Result`, `Stream Journey Events`, `Health Check`). The module is isolated in the dependency graph and serves as a standalone testing/documentation artifact for the Execution Service backend.

### Context: `workflow/journey execution service api contracts`
- **models** — Defines the Pydantic request and response schemas that constitute the wire-level API contract for the execution service. Covers journey lifecycle operations (create, update, execute, cancel), human-in-the-loop input submission, journey state/payload retrieval, and step output updates/results. This module is isolated in the dependency graph, serving as a standalone schema layer intended to be consumed by API route handlers.

### Context: `workflow/journey orchestration - manifest compilation and validation`
- **compiler** — This module implements a journey manifest compiler as a standalone spike (HUB-003). It provides end-to-end functionality for loading JSON journey manifests, validating them against JSON schemas via Pydantic models and `jsonschema`, and compiling them into normalized `CompiledJourney` graph representations with checks for unique step IDs, valid references, loop constraints, and human-in-the-loop step configurations. It exposes both a programmatic API (`compile_journey`, `validate_manifest`) and a command-line interface (`main`) for validating or compiling manifests. The graph indicates this module is isolated with no fan-in or fan-out to other project modules, consistent with its spike/prototype nature.

### Context: `workflow/journey orchestration test fixtures`
- **inputs** — Provides example JSON journey manifest inputs for the HUB-002 spike, including a happy-path multi-step data processing journey (`example_journey_correct.json`) and an error-scenario journey (`example_journey_with_error.json`) with a step configured to fail. These fixtures serve as test/demonstration inputs for journey execution and error-handling behavior. This module is isolated with no code dependencies.

### Context: `workflow/journey orchestration with event-driven plan execution (likely kafka-based messaging)`
- **schemas** — Defines and centralizes Pydantic data schemas for the backend application, providing typed models for two core concerns: workflow/journey event tracking (with correlation IDs and lifecycle factory methods for started/completed/failed states) and Kafka-ready plan representations (steps, metadata, and full plans with validation). The `__init__.py` aggregates these into a single import surface for the rest of the application.

### Context: `workflow/pipeline orchestration manifests (ci/cd journey definitions)`
- **manifests** — Provides example JSON manifests demonstrating different journey workflow patterns for the HUB-003 spike: linear (sequential build/test/package), branching (conditional deploy vs. bug-ticket based on test results), looping (retry-with-max-attempts for flaky tests), and human-in-the-loop (manual approval before production deploy). These serve as reference or fixture configurations for a journey/pipeline execution engine. The module is isolated in the dependency graph — no code imports from or is imported by it, consistent with it being static manifest data.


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
This is the repository root of the Integration Hub / Journey Builder API project — a multi-tenant chat completion backend with AI orchestration capabilities. It provides top-level configuration, containerization, and process-launching scaffolding for the application: environment templates (`.env.example`), build/dependency manifests (`pyproject.toml`, `requirements.txt`, `project.json`), database migration configuration (`alembic.ini`, `entrypoint.sh`), Docker orchestration for the API, PostgreSQL, Temporal workflow engine, Redis cache, and background workers (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`), and Python entrypoint scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch the FastAPI application via uvicorn. It also contains a standalone HTML test harness (`test-chat.html`) for the streaming chat UI.

**Public surface:**
- `start_server.py`
- `start_execution_service.py`
- `entrypoint.sh`
- `Dockerfile`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `openapi.yaml`
- `alembic.ini`
- `pyproject.toml`
- `requirements.txt`
- `project.json`
- `.env.example`

**Collaborators:**
- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic (migrations)`
- `Temporal`
- `PostgreSQL`
- `Redis`

> _Evidence_: `.env.example:1`, `.gitignore:1`, `CODEOWNERS:1` (confidence 0.80)

## Module: `.github/instructions`
Houses contributor-facing coding instructions in Markdown form, specifying conventions such as avoiding creation of documentation about implementation changes and requiring clarification before making assumptions about requirements. This module is isolated with no code dependencies and serves as guidance metadata (likely consumed by GitHub Copilot or similar tooling that reads `.github/instructions`).

**Public surface:**
- `coding.instructions.md`

> _Evidence_: `.github/instructions/coding.instructions.md:1` (confidence 0.80)

## Module: `.github/workflows`
Defines the GitHub Actions CI/CD workflow for the Integration Hub application. This module orchestrates the build, test, and deployment pipeline to Amazon ECR and EKS by delegating execution to a reusable workflow (`py-k8s-build-deploy.yml`) hosted in the centralized `Accenture-NEU/312826_ci-cd` repository. It is an isolated infrastructure/automation module with no in-repo dependencies.

**Public surface:**
- `integrationhub.yml`

**Collaborators:**
- `Accenture-NEU/312826_ci-cd/.github/workflows/py-k8s-build-deploy.yml@dev`

> _Evidence_: `.github/workflows/integrationhub.yml:1` (confidence 0.80)

## Module: `bruno-collection/Execution Service`
Bruno API collection that documents and tests the Execution Service HTTP API for managing journey workflows. It defines requests for the full journey lifecycle — creating, updating, and retrieving journeys (`Create Journey`, `Update Journey`, `Get Journey Payload`), plan approval (`Approve Plan`), execution with SSE streaming at full-journey/phase/step granularity (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), and observability endpoints (`Get Journey State`, `Get Step Result`, `Stream Journey Events`, `Health Check`). The module is isolated in the dependency graph and serves as a standalone testing/documentation artifact for the Execution Service backend.

**Public surface:**
- `Create Journey`
- `Update Journey`
- `Approve Plan`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Cancel Journey`
- `Send Journey Input`
- `Get Journey Payload`
- `Get Journey State`
- `Get Step Result`
- `Stream Journey Events`
- `Health Check`

> _Evidence_: `bruno-collection/Execution Service/Approve Plan.bru:1`, `bruno-collection/Execution Service/Cancel Journey.bru:1`, `bruno-collection/Execution Service/Create Journey.bru:1` (confidence 0.80)

## Module: `bruno-collection/Execution Service/environments`
Provides Bruno API client environment configuration for the Execution Service, defining the local development target with `BASE_URL` and reusable identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`) and an auth `token` used when manually exercising Execution Service endpoints from Bruno.

**Public surface:**
- `BASE_URL`
- `tenant_id`
- `workflow_id`
- `step_id`
- `token`
- `journey_id`

> _Evidence_: `bruno-collection/Execution Service/environments/local.bru:1` (confidence 0.80)

## Module: `bruno-collection/Marketplace API`
Contains a Postman collection for the Marketplace API, defining a GraphQL query (`fetchSecretDetails`) that retrieves OAuth secret details for a given contribution ID from AWS Secrets Manager via the Model Context Protocol (MCP). It serves as an API testing/documentation artifact rather than executable code, isolated from other modules in the repository.

**Public surface:**
- `fetchSecretDetails`

> _Evidence_: `bruno-collection/Marketplace API/Marketplace API.postman_collection.json:1` (confidence 0.80)

## Module: `bruno-collection/jounery builder service`
Provides a Bruno API collection ('Journey Builder API') containing HTTP request definitions for manually testing and interacting with the Journey Builder service. Covers agent lifecycle operations (register standard/marketplace agents, get, list, update status, delete), model discovery, health checks, and chat/workflow execution endpoints including both streaming and non-streaming chat completions and workflow step execution streaming. This module is isolated in the dependency graph (no fan-in or fan-out) and functions as a standalone developer/QA testing artifact rather than a runtime code dependency.

**Public surface:**
- `Journey Builder API`
- `Chat Completion (Non-Streaming)`
- `Chat Completion (Streaming)`
- `Execute Stream`
- `Register Agent (Standard)`
- `Register Agent (Marketplace)`
- `Get Agent`
- `List Agents`
- `Update Agent Status`
- `Delete Agent`
- `List Models`
- `Health Check`

**Collaborators:**
- `journey builder service (external HTTP API under test)`

> _Evidence_: `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru:1`, `bruno-collection/jounery builder service/Chat Completion (Streaming).bru:1`, `bruno-collection/jounery builder service/Delete Agent.bru:1` (confidence 0.80)

## Module: `config`
Central static configuration directory holding JSON files that seed and parameterize the platform: LLM model parameter-compatibility rules (`model_config.json`), tenant-level settings for LiteLLM proxy, caching, MCP endpoints and whitelisted models (`sample_tenant_configs.json`), sample agent registry entries with A2A agent cards (`sample_agents.json`), a marketplace agent catalog example (`example_marketplace_agents.json`), and context-builder retrieval/source settings (`context_builder_config.json`). These files are consumed by downstream services and spikes — notably the LiteLLM service tests, the HUB-006 shim, and the SHARED-001 api/enforcement/metadata/router components — to drive tenant provisioning, model routing behavior, agent discovery, and context assembly.

**Public surface:**
- `context_builder_config.json`
- `example_marketplace_agents.json`
- `model_config.json`
- `sample_agents.json`
- `sample_tenant_configs.json`

**Collaborators:**
- `src/reinvention_ai_integration_hub/services/litellm_service/test`
- `spikes/HUB-006/shim`
- `spikes/SHARED-001/api`
- `spikes/SHARED-001/enforcement`
- `spikes/SHARED-001/metadata`
- `spikes/SHARED-001/router`

> _Evidence_: `config/README.md:1`, `config/context_builder_config.json:1`, `config/example_marketplace_agents.json:1` (confidence 0.80)

## Module: `db_configration`
Provisions and initializes the Integration Hub PostgreSQL database. Defines the schema for tenant configuration (`ih_tenant_configs`) and agent registry (`agent_registry`) tables, and provides a standalone setup script that loads environment configuration, verifies dependencies, creates the database if absent, applies the schema, and optionally seeds sample data from JSON files. This module is isolated in the dependency graph and functions as a one-shot bootstrap/administrative utility rather than a runtime dependency of other modules.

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
Houses architectural and process documentation for the Integration Hub system. Includes a draw.io diagram (`IH_architecture.drawio`) and markdown documents describing the overall system architecture (`architecture.md`), the Marketplace agent authentication model with on-behalf-of token exchange (`marketplace_agent_auth.md`), and a QA handover guide for the reverse-engineering flow that generates documentation from Git repositories (`reverse_eng_qa_handover.md`). This module is isolated in the dependency graph — it contains no code and is not imported by other modules, serving purely as reference material for developers, architects, and QA engineers.

> _Evidence_: `docs/IH_architecture.drawio:1`, `docs/architecture.md:1`, `docs/marketplace_agent_auth.md:1` (confidence 0.80)

## Module: `event-library`
Packages a reusable Kafka event-producer library (`reinvention-ai-kafka`) with build metadata and consumer-facing documentation. The `pyproject.toml` declares Poetry-based build configuration and pins the `kafka-python` runtime dependency, while the `README.md` documents installation, initialization, event-sending usage, environment-variable configuration, and the intended module layout (init, event sending, types). This module is isolated in the dependency graph — it stands alone as a distributable library with no in-repo consumers or dependencies indexed.

**Public surface:**
- `reinvention-ai-kafka`

**Collaborators:**
- `kafka-python`
- `poetry-core`

> _Evidence_: `event-library/README.md:1`, `event-library/pyproject.toml:1` (confidence 0.80)

## Module: `event-library/src/event_library`
Provides a Kafka-based event publishing library that offers a high-level `send_event` convenience API for emitting structured, traced, and enriched events to Kafka topics. It manages producer connections, derives topic names from event types, wraps events in standardized envelopes with OpenTelemetry tracing and JWT-derived context, and loads configuration (bootstrap servers, topic prefix) from environment variables. The module is currently isolated in the dependency graph, indicating it's a standalone reusable library intended to be consumed by external services.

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
- `pydantic_settings`
- `opentelemetry`
- `pydantic`

> _Evidence_: `event-library/src/event_library/__init__.py:1`, `event-library/src/event_library/config.py:1`, `event-library/src/event_library/event_service.py:1` (confidence 0.80)

## Module: `event-library/tests`
Provides the pytest test suite for the event-library, exercising `send_event` and related event-context helpers to verify JWT-based sender enrichment, OpenTelemetry trace propagation, envelope validation, and Kafka header construction. It is an isolated test module with no fan-in or fan-out to other project modules.

**Collaborators:**
- `event_library`

> _Evidence_: `event-library/tests/test_send_event.py:1` (confidence 0.80)

## Module: `k8s`
Provides the complete Kubernetes deployment manifests for the integration-hub service, including workload definition (`deployment.yml`), network exposure (`service.yml`, `ingress.yml`), configuration and secrets management (`configmap.yml`, `secret.yml`), identity (`serviceaccount.yml`), logical isolation (`namespace.yml`), and Kustomize-based assembly (`kustomization.yml`). This module is self-contained infrastructure-as-code with no code dependencies on other modules; it packages the runtime deployment topology for the integration-hub API in a Kubernetes cluster.

**Public surface:**
- `integration-hub Namespace`
- `integration-hub Deployment`
- `integration-hub Service`
- `integration-hub Ingress`
- `integration-hub-config ConfigMap`
- `integration-hub-secrets Secret`
- `integration-hub ServiceAccount`
- `Kustomization`

**Collaborators:**
- `nginx ingress controller`
- `Prometheus`

> _Evidence_: `k8s/configmap.yml:1`, `k8s/deployment.yml:1`, `k8s/ingress.yml:1` (confidence 0.80)

## Module: `migrations`
Provides the Alembic database migration infrastructure for the project. Contains the migration environment configuration (`env.py`) that bootstraps schema migrations in both offline (SQL generation) and online (live DB connection) modes, the Mako template (`script.py.mako`) used to scaffold new revision files, and a README documenting migration workflows and CLI usage. This module is isolated in the dependency graph — it is invoked externally via the Alembic CLI rather than imported by other application modules, though at runtime it pulls database configuration from `reinvention_ai_integration_hub.tenantconfig.database`.

**Public surface:**
- `run_migrations_offline`
- `run_migrations_online`

**Collaborators:**
- `reinvention_ai_integration_hub.tenantconfig.database`

> _Evidence_: `migrations/README.md:1`, `migrations/env.py:1`, `migrations/script.py.mako:1` (confidence 0.80)

## Module: `migrations/seed_data/demo01`
Holds static seed data for the 'demo01' demonstration environment, specifically an `agents.json` file that predefines a set of agent instances (orchestrator, architect, and specialized agents) along with their runtime configurations, skills, and authentication credentials. This module is consumed at system initialization / database seeding time to bootstrap a working demo deployment. It has no code dependencies and is isolated in the module graph.

**Public surface:**
- `agents.json`

> _Evidence_: `migrations/seed_data/demo01/agents.json:1` (confidence 0.80)

## Module: `migrations/seed_data/demo02`
Provides seed data for the demo02 demonstration environment, defining a set of orchestrator and specialized agent configurations (including capabilities, API endpoints, authentication, and metadata) used to initialize the system during database migrations or environment bootstrapping. This module is isolated in the dependency graph, serving as static JSON fixture data consumed by migration or seeding tooling.

**Public surface:**
- `agents.json`

> _Evidence_: `migrations/seed_data/demo02/agents.json:1` (confidence 0.80)

## Module: `migrations/seed_data/dev01`
Provides development-environment (dev01) seed data as static JSON fixtures for database migrations. Contains initial agent definitions (orchestrator plus coding, research, and analysis agents with capabilities, endpoints, auth, and runtime parameters) and tenant configuration (LiteLLM proxy, semantic LLM caching with reranking, MCP server endpoints, and agent execution parameters). This module is isolated in the dependency graph — it exports no code and is consumed by migration/seeding tooling at deployment time to bootstrap a dev tenant.

**Public surface:**
- `agents.json`
- `tenant_configs.json`

> _Evidence_: `migrations/seed_data/dev01/agents.json:1`, `migrations/seed_data/dev01/tenant_configs.json:1` (confidence 0.80)

## Module: `migrations/seed_data/devops11`
Provides seed data for initializing the devops11 environment's agent registry, defining an orchestrator agent alongside specialized agents (code generation, deployment, monitoring) with their capabilities, API endpoints, authentication methods, and metadata. This module is isolated in the dependency graph and serves as a static data fixture consumed during migrations or environment bootstrapping.

**Public surface:**
- `agents.json`

> _Evidence_: `migrations/seed_data/devops11/agents.json:1` (confidence 0.80)

## Module: `migrations/seed_data/uat01`
Provides seed data for the UAT01 tenant environment, defining the initial agent roster (orchestrator plus specialized SAP, Salesforce, and ServiceNow agents with their capabilities, endpoints, auth, and metadata) and tenant-level configuration (LiteLLM proxy, LLM cache, MCP server URLs, agent behavior settings). Consumed by migration/seeding tooling to bootstrap the UAT01 tenant; this module is isolated in the code graph and holds only static JSON configuration.

**Public surface:**
- `agents.json`
- `tenant_configs.json`

> _Evidence_: `migrations/seed_data/uat01/agents.json:1`, `migrations/seed_data/uat01/tenant_configs.json:1`, `migrations/seed_data/uat01/tenant_configs.json:1` (confidence 0.80)

## Module: `migrations/versions`
Contains the ordered Alembic migration revisions that build and evolve the Integration Hub's database schema and seed data. Revision 0001 creates the baseline tables `ih_tenant_configs` and `agent_registry` with indexes; 0002 seeds tenants and agents from environment-specific JSON seed files (resolving env-var placeholders based on `APP_ENV`). Subsequent revisions incrementally patch tenant `llm_cache_config` (Redis URLs, semantic rerank/embedding config, cache tuning thresholds, rerank model, removal of `qwen` from `allowed_models`) and agent runtime configurations in `agent_registry` (updating input/output schemas, timeouts, and enabled flags for agents like `codebuilder-009`, `deployer-010`, and the reverse-engineering agent). This module is an isolated migration package (no fan-in/fan-out in the graph) executed by Alembic tooling rather than imported at runtime.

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
- `seed data JSON files (env-scoped tenant and agent configs)`

> _Evidence_: `migrations/versions/0001_baseline_schema.py:1`, `migrations/versions/0002_seed_baseline_data.py:1`, `migrations/versions/0287d6e5a1a1_update_redis_url_in_dev01.py:1` (confidence 0.80)

## Module: `scripts`
Provides operational/maintenance scripts for the project, currently containing a standalone utility (`check_migration_state.py`) that verifies whether the database's current Alembic migration matches the expected head revision. This module is isolated in the dependency graph and is intended to be invoked directly as a CLI tool rather than imported by other modules.

**Public surface:**
- `check_migration_state`

> _Evidence_: `scripts/check_migration_state.py:1` (confidence 0.80)

## Module: `skills`
This module contains markdown-based skill specifications and prompt instructions that define the behavior, workflows, and output contracts for various AI assistant modes within an Integration Hub / Journey Builder system. It codifies operational rules for conversational agents including enterprise knowledge Q&A (`ask_mode`), ITSM incident remediation (`itsm_engineering`), and multiple variants of journey-planning assistants (`journey_builder`, `nond_journey_builder`, `ump_journey_builder`, plus corresponding skill catalogs `skills`, `nond_skills`, `ump_skills`). It also documents the SSE event protocol (`planning_orchestrator`) used for real-time backend-to-frontend streaming. The module is isolated in the dependency graph (no code fan-in/out), functioning as a standalone prompt/specification library consumed at runtime by LLM agents rather than imported by other code modules.

**Public surface:**
- `ASK MODE instructions`
- `ITSM Engineering Journey Skill`
- `Journey AI Assistant skill`
- `nond_journey_builder skill configuration`
- `Journey Builder skill`
- `EXECUTION_PAYLOAD`
- `SSE agent_activity events`
- `journey_design_patterns`
- `execution_modes`
- `tool_specifications`
- `phase_naming_rules`

**Collaborators:**
- `ServiceNow API`
- `GitHub API`
- `MCP tools (tavily_search, fetch, creative_brief, generateImageUrl)`
- `LiteLLM MCP runtime`
- `backend agent registry`
- `Integration Hub backend (SSE consumer)`

> _Evidence_: `skills/ask_mode.md:1`, `skills/itsm_engineering.md:1`, `skills/journey_builder.md:1` (confidence 0.80)

## Module: `skills/subskills`
This module is the subskill catalog for Ask Mode's dynamic skill composition system. It contains a large library of domain-specific subskill specifications (as Markdown prompt/spec files) covering readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), writers (memo, report, email, presentation, press release, proposal, meeting notes, summary, job description), analyzers (contract, financial statement, spreadsheet, feedback, survey, meeting, RFP, resume, policy, pricing, procurement spend), researchers (company, competitor, market, news, person, topic, regulation), advisors (architecture, methodology, risk, vendor, prioritization, capability, buy-vs-build), planners (project, rollout, meeting, event, onboarding, travel), communicators (crisis, status, stakeholder, announcement), transformers (style, length, format, jargon, language), auditors (bias, PII, compliance, citation, claim), reviewers (code, security, clinical trial protocol, legal discovery, healthcare claim), and integration actions (email sender, CRM updater, ticket creator, update poster, document filer). Alongside the specs, `_classifier_prompt.md` defines the LLM-based intent classifier prompt, `_config.json` holds runtime settings (thresholds, fast-path triggers, allow/deny lists), and `README.md` documents the composition architecture. Together these files are consumed by an external subskill loader/classifier to dynamically layer domain expertise onto a base Ask Mode skill without replacing it. The graph reports this module as isolated, indicating it is a leaf content directory whose consumers live outside the scanned graph (the runtime loader).

**Public surface:**
- `_classifier_prompt.md`
- `_config.json`
- `README.md`
- `pdf_reader`
- `docx_reader`
- `xlsx_reader`
- `pptx_reader`
- `image_reader`
- `audio_reader`
- `video_reader`
- `email_reader`
- `webpage_reader`
- `data_extractor`
- `data_cleaner`
- `pdf_content_extractor`
- `tax_document_extractor`
- `contract_term_extractor`
- `memo_writer`
- `report_writer`
- `summary_writer`

> _Evidence_: `skills/subskills/README.md:1`, `skills/subskills/_classifier_prompt.md:1`, `skills/subskills/_config.json:1` (confidence 0.80)

## Module: `spikes/HUB-001`
This module is an isolated spike/experiment (HUB-001) that prototypes a multi-tenant Temporal workflow engine deployment. It provides infrastructure-as-code (Docker Compose) for running Temporal server, PostgreSQL persistence, UI, and tenant-specific workers, along with a PowerShell script to register per-tenant Temporal namespaces in Kubernetes. Documentation covers acceptance-criteria verification, pod failure recovery, and Kafka integration for end-to-end workflow orchestration. It is standalone with no code-level fan-in or fan-out to other repository modules.

**Public surface:**
- `docker-compose-temporal.yaml`
- `register-namespaces.ps1`
- `README.md`
- `IMPLEMENTATION_VERIFICATION.md`

**Collaborators:**
- `temporalio/auto-setup`
- `temporalio/ui`
- `postgres`
- `kubectl`
- `tctl`

> _Evidence_: `spikes/HUB-001/.gitignore:1`, `spikes/HUB-001/IMPLEMENTATION_VERIFICATION.md:1`, `spikes/HUB-001/README.md:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend`
Provides the backend runtime environment for executing Temporal-based journey workflows. Packages a Python 3.12 container with Temporal SDK and Kafka dependencies, and supplies operational entry-point scripts to launch compiled journey definitions as Temporal workflows (`run_journey.py`) and to inspect running workflow state on the Temporal server (`check_workflows.py`). This module appears isolated in the dependency graph, functioning as a standalone deployable service and CLI toolkit rather than a library consumed by other modules.

**Public surface:**
- `main`
- `check_workflows`

**Collaborators:**
- `temporalio.client`
- `app.services.journey_workflow`
- `confluent-kafka`

> _Evidence_: `spikes/HUB-001/backend/Dockerfile:1`, `spikes/HUB-001/backend/check_workflows.py:1`, `spikes/HUB-001/backend/run_journey.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app`
Marks the `app` directory as a Python package for the HUB-001 backend spike, enabling its submodules to be importable. Currently isolated with no fan-in or fan-out module dependencies, serving purely as a package initialization anchor.

> _Evidence_: `spikes/HUB-001/backend/app/__init__.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/core`
Provides the core configuration package for the backend application. It defines a `Settings` class that centralizes loading of environment variables, including backend service URLs, MCP server endpoints, and Kafka connection parameters, making them available to other parts of the application. Currently isolated in the dependency graph with no known internal consumers or dependencies.

**Public surface:**
- `Settings`

> _Evidence_: `spikes/HUB-001/backend/app/core/__init__.py:1`, `spikes/HUB-001/backend/app/core/config.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/schemas`
Defines and centralizes Pydantic data schemas for the backend application, providing typed models for two core concerns: workflow/journey event tracking (with correlation IDs and lifecycle factory methods for started/completed/failed states) and Kafka-ready plan representations (steps, metadata, and full plans with validation). The `__init__.py` aggregates these into a single import surface for the rest of the application.

**Public surface:**
- `CorrelationIds`
- `BaseEvent`
- `JourneyEvent`
- `StepEvent`
- `Step`
- `PlanMetadata`
- `Plan`

> _Evidence_: `spikes/HUB-001/backend/app/schemas/__init__.py:1`, `spikes/HUB-001/backend/app/schemas/events.py:1`, `spikes/HUB-001/backend/app/schemas/plan_schema.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/services`
Provides the service layer for the HUB-001 backend, centered on Temporal-based workflow orchestration. It defines two main workflow families: plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and related activities) for running data pipeline steps, and journey execution (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) supporting task steps, human-in-the-loop approvals, loops, and conditional branching. It also supplies Temporal client/worker infrastructure (`TemporalWorkflowClient`, `TemporalWorker`, `run_worker`, `run_journey_worker`), a manifest event emission pipeline to Kafka (`manifest_event_emitter`, `emit_manifest_event`), and mock clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for integrating with legacy ART/GenWizard/SynOps services. Marked as isolated in the dependency graph, so no other modules in the provided graph currently import from or feed into it.

**Public surface:**
- `PlanExecutionWorkflow`
- `JourneyWorkflow`
- `StepExecutionActivity`
- `ToolActivity`
- `ConnectorActivity`
- `AggregateActivity`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `emit_manifest_event`
- `TemporalWorkflowClient`
- `TemporalWorker`
- `run_worker`
- `run_journey_worker`
- `ArtClient`
- `GenWizardClient`
- `SynOpsClient`

**Collaborators:**
- `app.templates.plan_templates`
- `app.core.config`
- `app.schemas.events`
- `temporalio`
- `kafka`

> _Evidence_: `spikes/HUB-001/backend/app/services/__init__.py:1`, `spikes/HUB-001/backend/app/services/journey_activities.py:1`, `spikes/HUB-001/backend/app/services/journey_workflow.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/backend/app/templates`
Provides pre-configured plan template factories that generate structured plan schemas (with steps, delays, and metadata) for standardized data processing workflows. Currently isolated in the dependency graph with no known internal consumers or dependencies, suggesting it is either a utility staged for future integration or invoked dynamically.

**Public surface:**
- `get_data_processing_template`

> _Evidence_: `spikes/HUB-001/backend/app/templates/plan_templates.py:1` (confidence 0.80)

## Module: `spikes/HUB-001/helm`
Provides Helm chart values configuration for deploying a Temporal server with Cassandra as the persistence backend as part of the HUB-001 spike. Defines server resource allocations, Cassandra persistence settings, multi-tenant namespace initialization, and enables/exposes the Temporal UI. This is an isolated infrastructure/deployment configuration module with no code-level fan-in or fan-out.

**Public surface:**
- `temporal-values.yaml`

> _Evidence_: `spikes/HUB-001/helm/temporal-values.yaml:1` (confidence 0.80)

## Module: `spikes/HUB-001/k8s`
Provides Kubernetes deployment manifests for the HUB-001 spike, defining three per-tenant Temporal worker deployments (`temporal-worker-acme`, `temporal-worker-contoso`, `temporal-worker-default`) that each run the Python worker module against isolated Temporal namespaces while sharing connections to the Temporal cluster and MCP services. As an isolated infrastructure module with no code-level fan-in/out, it serves as the deployment surface for operating the multi-tenant worker fleet in-cluster.

**Public surface:**
- `temporal-worker-acme`
- `temporal-worker-contoso`
- `temporal-worker-default`

**Collaborators:**
- `app.services.temporal_worker`
- `Temporal cluster`
- `MCP services`

> _Evidence_: `spikes/HUB-001/k8s/worker-deployment.yaml:1` (confidence 0.80)

## Module: `spikes/HUB-001/tests`
Provides integration tests for the HUB-001 spike's Temporal-based orchestration hub, validating end-to-end plan execution, worker pod failure recovery in Docker, and multi-tenant workflow isolation across separate task queues. This is an isolated test module with no fan-in/fan-out graph relationships; it exercises `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` at runtime rather than through static imports tracked in the graph.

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
Contains the HUB-002 spike: a Minimal Journey MCP (Model Context Protocol) Server proof-of-concept. Provides Docker-based infrastructure scaffolding — a `docker-compose.yml` orchestrating MCP server and client containers with service dependencies, volume mounts, port mappings, and environment variables; a `.dockerignore` to optimize build context; and a `README.md` documenting validation results, setup, testing, deployment, and API references. The module is isolated in the dependency graph, indicating it is a standalone experimental spike not consumed by or consuming other modules in the repo.

**Public surface:**
- `docker-compose.yml`
- `README.md`
- `.dockerignore`

> _Evidence_: `spikes/HUB-002/.dockerignore:1`, `spikes/HUB-002/README.md:1`, `spikes/HUB-002/docker-compose.yml:1` (confidence 0.80)

## Module: `spikes/HUB-002/inputs`
Provides example JSON journey manifest inputs for the HUB-002 spike, including a happy-path multi-step data processing journey (`example_journey_correct.json`) and an error-scenario journey (`example_journey_with_error.json`) with a step configured to fail. These fixtures serve as test/demonstration inputs for journey execution and error-handling behavior. This module is isolated with no code dependencies.

**Public surface:**
- `example_journey_correct.json`
- `example_journey_with_error.json`

> _Evidence_: `spikes/HUB-002/inputs/example_journey_correct.json:1`, `spikes/HUB-002/inputs/example_journey_with_error.json:1` (confidence 0.80)

## Module: `spikes/HUB-002/mcp-client`
Standalone spike (HUB-002) implementing an MCP (Model Context Protocol) client called `canvas` that orchestrates journey execution against an MCP server. It loads journey manifests from JSON files, invokes MCP tools to compile and run journeys, and streams real-time progress updates back to the caller. The module is self-contained (isolated in the dependency graph) and packaged with a Dockerfile and requirements.txt for containerized execution.

**Public surface:**
- `canvas.py`
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `on_progress`
- `execute_journey_from_file`
- `main`

**Collaborators:**
- `fastmcp (external MCP server/library)`

> _Evidence_: `spikes/HUB-002/mcp-client/.gitignore:1`, `spikes/HUB-002/mcp-client/Dockerfile:1`, `spikes/HUB-002/mcp-client/README.md:1` (confidence 0.80)

## Module: `spikes/HUB-002/mcp-server`
Standalone spike (HUB-002) implementing a Journey MCP server that lets AI assistants compile, execute, and monitor Journey scripts via the MCP protocol. It exposes tools (`journey.compile`, `journey.run`, `journey.status`) built on FastMCP, backed by a thread-safe `SessionManager` for tracking definitions, runs, and sessions, with Pydantic `schemas` defining the wire contracts. Packaged as a Docker container running on port 8126. The graph marks this module as isolated — it has no in-repo dependents or dependencies and functions as a self-contained prototype.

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
Provides a standalone FastAPI REST API server used as a baseline for latency comparison against an MCP server implementation. It exposes endpoints to compile journey definitions, asynchronously execute multi-step journey workflows, poll execution status, and perform health checks. This is an isolated spike module (HUB-002) for benchmarking purposes and does not integrate with other modules in the codebase.

**Public surface:**
- `RunJourneyRequest`
- `compile_journey`
- `execute_journey_background`
- `run_journey`
- `get_journey_status`
- `health_check`
- `root`

**Collaborators:**
- `schemas`
- `session_manager`

> _Evidence_: `spikes/HUB-002/rest-api/README.md:1`, `spikes/HUB-002/rest-api/requirements.txt:1`, `spikes/HUB-002/rest-api/server.py:1` (confidence 0.80)

## Module: `spikes/HUB-002/tests`
Provides an integration test suite for the HUB-002 spike's MCP (Model Context Protocol) server, validating journey workflow operations (compile, run, status), server connectivity, session management (persistence, concurrency, isolation), error handling, and performance benchmarking that compares MCP tool-call latency against equivalent REST API calls. Each test module is runnable standalone via a `main` entry point. The module is isolated in the dependency graph, indicating it exercises the MCP server externally through the `fastmcp` client rather than importing local project code.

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
Hosts the HUB-003 spike, a proof-of-concept for defining and compiling journey manifest schemas targeted at Temporal workflows. Provides documentation of the manifest format and compiler, declares Python dependencies (`jsonschema`, `pydantic`), and offers a top-level `run_tests.py` entry point that orchestrates validation, compilation, and negative-case test suites from the `tests` module.

**Public surface:**
- `main`
- `run_tests.py`

**Collaborators:**
- `tests`

> _Evidence_: `spikes/HUB-003/.gitignore:1`, `spikes/HUB-003/README.md:1`, `spikes/HUB-003/requirements.txt:1` (confidence 0.80)

## Module: `spikes/HUB-003/compiled_outputs`
Holds compiled JSON output artifacts (branching, general compiled results, and HITL-related data) produced by the HUB-003 spike. The directory currently contains empty or placeholder JSON files intended as data sinks or resources for downstream tooling rather than executable code. The module is isolated in the dependency graph, with no importers or importees.

**Public surface:**
- `branching_compiled.json`
- `compiled.json`
- `compiled_hitl.json`

> _Evidence_: `spikes/HUB-003/compiled_outputs/branching_compiled.json:1`, `spikes/HUB-003/compiled_outputs/compiled.json:1`, `spikes/HUB-003/compiled_outputs/compiled_hitl.json:1` (confidence 0.80)

## Module: `spikes/HUB-003/compiler`
This module implements a journey manifest compiler as a standalone spike (HUB-003). It provides end-to-end functionality for loading JSON journey manifests, validating them against JSON schemas via Pydantic models and `jsonschema`, and compiling them into normalized `CompiledJourney` graph representations with checks for unique step IDs, valid references, loop constraints, and human-in-the-loop step configurations. It exposes both a programmatic API (`compile_journey`, `validate_manifest`) and a command-line interface (`main`) for validating or compiling manifests. The graph indicates this module is isolated with no fan-in or fan-out to other project modules, consistent with its spike/prototype nature.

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
Provides example JSON manifests demonstrating different journey workflow patterns for the HUB-003 spike: linear (sequential build/test/package), branching (conditional deploy vs. bug-ticket based on test results), looping (retry-with-max-attempts for flaky tests), and human-in-the-loop (manual approval before production deploy). These serve as reference or fixture configurations for a journey/pipeline execution engine. The module is isolated in the dependency graph — no code imports from or is imported by it, consistent with it being static manifest data.

**Public surface:**
- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

> _Evidence_: `spikes/HUB-003/manifests/branching_example.json:1`, `spikes/HUB-003/manifests/hitl_example.json:1`, `spikes/HUB-003/manifests/linear_example.json:1` (confidence 0.80)

## Module: `spikes/HUB-003/schemas`
Provides JSON Schema definitions for validating Journey data structures within the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining core Journey concepts—name, type, steps, actions, conditions, and metadata—along with four specialized schemas that extend the base to enforce topology-specific constraints: linear (no branching/looping), branching (step ordering and valid branch targets), looping (requires entry point), and human-in-the-loop (all steps must be human steps). This module is isolated with no code-level dependencies and serves purely as a declarative validation contract for journey configurations.

**Public surface:**
- `journey.base.schema.json`
- `journey.linear.schema.json`
- `journey.branching.schema.json`
- `journey.looping.schema.json`
- `journey.hitl.schema.json`
- `Journey`
- `JourneyType`
- `JourneyStep`
- `StepAction`
- `StepCondition`

> _Evidence_: `spikes/HUB-003/schemas/journey.base.schema.json:1`, `spikes/HUB-003/schemas/journey.branching.schema.json:1`, `spikes/HUB-003/schemas/journey.hitl.schema.json:1` (confidence 0.80)

## Module: `spikes/HUB-003/temporal_executor`
Provides a Temporal-based execution runtime for compiled journey manifests, spanning workflow orchestration, activity implementations, client/worker bootstrap, configuration, and CLI entrypoints. `workflows.py` defines the `JourneyWorkflow` that steps through a manifest, dispatching to activities in `activities.py` (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) to run tools, gate on human-in-the-loop approvals, and handle errors, while supporting loops and conditional edges. `client.py` and `run_executor.py` expose ways to start a worker or launch a workflow from a compiled journey file, with `TemporalConfig` centralizing connection settings. The module is isolated (no graph fan-in/out) — it's a self-contained spike demonstrating how manifests produced by the sibling `compiler` package (used only in `example_usage.py`) can be executed on Temporal.

**Public surface:**
- `JourneyWorkflow`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `JourneyExecutor`
- `run_journey_from_file`
- `start_worker`
- `TemporalConfig`
- `main`

**Collaborators:**
- `compiler (referenced in example_usage.py for producing manifests)`
- `temporalio (external Temporal SDK)`

> _Evidence_: `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md:1`, `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md:1`, `spikes/HUB-003/temporal_executor/README.md:1` (confidence 0.80)

## Module: `spikes/HUB-003/tests`
Provides the test suite for the HUB-003 journey compiler spike, exercising both positive and negative flows: validating example manifests against schemas, compiling them into IR, and asserting that malformed manifests (duplicate step IDs, invalid references, missing fields, bad loop params, invalid entry steps) are rejected. Also offers a CLI-style utility (`test_manifest.py`) for manual manifest validation, compilation, and JSON output. Marked as isolated in the graph — it is not imported by other modules but drives the `compiler` package at runtime.

**Public surface:**
- `test_compile_all`
- `test_all_manifests`
- `print_validation_results`
- `print_compilation_results`
- `save_compiled_output`
- `main`
- `create_temp_manifest`
- `test_duplicate_step_ids`
- `test_invalid_step_reference`
- `test_missing_human_role`
- `test_invalid_loop_max_iterations`
- `test_invalid_entry_step`
- `run_all_negative_tests`

**Collaborators:**
- `compiler.compiler`
- `compiler.validator`

> _Evidence_: `spikes/HUB-003/tests/__init__.py:1`, `spikes/HUB-003/tests/test_compilation.py:1`, `spikes/HUB-003/tests/test_manifest.py:1` (confidence 0.80)

## Module: `spikes/HUB-004`
Isolated spike (HUB-004) prototyping Kafka Event Backbone integration for manifest journey and step events. Provides the local infrastructure definition (`docker-compose-kafka.yaml` with Zookeeper, Kafka broker, Schema Registry, and Kafka UI), Python configuration bindings for connecting to that stack (`config.py`), topic and schema-evolution design documentation (`TOPIC_DESIGN.md`), and setup/verification instructions (`README.md`). It defines the single `manifest-events` topic partitioned by manifestId and establishes correlation-ID conventions for observability. As an isolated spike with no fan-in or fan-out in the graph, it is exploratory scaffolding not yet consumed by other modules.

**Public surface:**
- `KafkaConfig`
- `KAFKA_BOOTSTRAP_SERVERS`
- `SCHEMA_REGISTRY_URL`
- `MANIFEST_EVENTS_TOPIC`
- `CONSUMER_GROUP_ID`
- `KAFKA_ENABLED`

> _Evidence_: `spikes/HUB-004/README.md:1`, `spikes/HUB-004/TOPIC_DESIGN.md:1`, `spikes/HUB-004/config.py:1` (confidence 0.80)

## Module: `spikes/HUB-004/consumer`
Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via a Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module is isolated in the dependency graph (no internal fan-in/fan-out) and appears to be a standalone spike prototype under HUB-004.

**Public surface:**
- `ControlTowerConsumer`
- `main`

> _Evidence_: `spikes/HUB-004/consumer/__init__.py:1`, `spikes/HUB-004/consumer/control_tower_consumer.py:1` (confidence 0.80)

## Module: `spikes/HUB-004/producer`
Provides a Kafka producer module for emitting manifest journey and step events to Kafka topics using Avro serialization with schema registry integration. Encapsulates schema loading, payload normalization, message key generation, and delivery callbacks. This module is currently isolated within the HUB-004 spike, with no internal fan-in or fan-out to other tracked modules.

**Public surface:**
- `KafkaProducer`
- `get_kafka_producer`

**Collaborators:**
- `confluent_kafka`
- `confluent_kafka.schema_registry`
- `kafka.config`

> _Evidence_: `spikes/HUB-004/producer/__init__.py:1`, `spikes/HUB-004/producer/kafka_producer.py:1` (confidence 0.80)

## Module: `spikes/HUB-004/schemas`
Provides Avro schema definitions for event records used in the HUB-004 spike, including `JourneyEvent` for journey-level events, `StepEvent` for step-level workflow events, and a unified `ManifestEvent` that consolidates both journey and step events with shared correlation tracking and extensible payloads. This module is isolated with no code-level dependencies, serving purely as a schema contract layer for event serialization.

**Public surface:**
- `JourneyEvent`
- `StepEvent`
- `ManifestEvent`

> _Evidence_: `spikes/HUB-004/schemas/journey_event.avsc:1`, `spikes/HUB-004/schemas/manifest_event.avsc:1`, `spikes/HUB-004/schemas/step_event.avsc:1` (confidence 0.80)

## Module: `spikes/HUB-004/scripts`
Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike. `create_topics.sh` provisions the `skyhigh.manifest.events.v1` topic (3 partitions) via a dockerized `kafka-topics` CLI and lists topics for verification, while `register_schemas.sh` registers the corresponding Avro schema (`manifest_event.avsc`) under the subject `skyhigh.manifest.events.v1-value` against a Schema Registry via `curl`. The module is isolated in the dependency graph and functions as standalone setup tooling.

**Public surface:**
- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`

**Collaborators:**
- `docker`
- `Kafka broker`
- `Schema Registry`
- `manifest_event.avsc`

> _Evidence_: `spikes/HUB-004/scripts/create_topics.sh:1`, `spikes/HUB-004/scripts/register_schemas.sh:1` (confidence 0.80)

## Module: `spikes/HUB-004/tests`
Provides an integration test suite (isolated from other modules per the graph) that validates the HUB-004 spike's Kafka pipeline end-to-end, exercising `kafka_producer`, `control_tower_consumer`, and their configuration to verify event emission, consumption, field deserialization, correlation ID preservation, and latency requirements for manifest journey and step events.

**Collaborators:**
- `kafka.producer.kafka_producer`
- `kafka.consumer.control_tower_consumer`
- `kafka.config`

> _Evidence_: `spikes/HUB-004/tests/test_kafka_integration.py:1` (confidence 0.80)

## Module: `spikes/HUB-006`
Provides the HUB-006 spike environment for the Integration Hub, packaging a Python-based multi-connector integration service (Salesforce, ServiceNow, Zendesk) with Docker/Docker Compose deployment, environment configuration templates, a top-level test runner (`run_tests.py`) that delegates to the `tests` module, and architecture documentation (Mermaid sequence diagrams and draw.io UML) describing request flow through the Connector Gateway, OPA Policy Engine, Threat Validator, Auth Shim, Vault Service, and Response Filter.

**Public surface:**
- `print_banner`
- `run_all_tests`
- `run_specific_connector`
- `integration-hub service`
- `integration-hub-test service`
- `Dockerfile`
- `docker-compose.yml`

**Collaborators:**
- `tests`

> _Evidence_: `spikes/HUB-006/.dockerignore:1`, `spikes/HUB-006/.env.example:1`, `spikes/HUB-006/.gitignore:1` (confidence 0.80)

## Module: `spikes/HUB-006/audit`
Provides an audit logging subsystem for capturing, storing, analyzing, and reporting security and compliance events at system boundaries. Exposes an `AuditService` (and `AuditEventType` enum) supporting event emission, retrieval, statistics, audit trail verification, evidence reporting, and JSON export across multiple tenants and regions. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a self-contained spike component.

**Public surface:**
- `audit_service`
- `AuditService`
- `AuditEventType`

> _Evidence_: `spikes/HUB-006/audit/__init__.py:1`, `spikes/HUB-006/audit/audit_service.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/config`
Provides centralized configuration management for API connectors within the HUB-006 spike, loading and parsing JSON configuration files that define authentication strategies, filtering rules, sensitive fields, PII patterns, and rate limits. The module is currently isolated in the dependency graph, indicating it is either a standalone spike component or not yet integrated with other modules.

**Public surface:**
- `ConfigManager`
- `config_manager`

> _Evidence_: `spikes/HUB-006/config/__init__.py:1`, `spikes/HUB-006/config/config_manager.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/connectors`
Provides mock third-party service connectors for the HUB-006 spike, simulating integrations with Salesforce (accounts, queries, contacts, leads), ServiceNow (incidents, change requests), and Zendesk (support tickets, users) enterprise systems. Each connector handles token/OAuth authentication, returns hardcoded mock data (including PII for testing), and emits audit events for request/response tracking. The package is self-contained (isolated in the graph) and exposes each connector submodule via its `__init__.py` as an aggregated entry point.

**Public surface:**
- `SalesforceConnector`
- `ServiceNowConnector`
- `ZendeskConnector`
- `salesforce_connector`
- `servicenow_connector`
- `zendesk_connector`

**Collaborators:**
- `audit`

> _Evidence_: `spikes/HUB-006/connectors/__init__.py:1`, `spikes/HUB-006/connectors/salesforce_connector.py:1`, `spikes/HUB-006/connectors/servicenow_connector.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/gateway`
Provides a mediating gateway layer that intercepts all connector requests to enforce governance controls before they reach downstream connectors. The `ConnectorGateway` composes policy enforcement (residency and OPA checks), authentication token exchange via a shim, response filtering, and audit trail recording — centralizing compliance and security concerns for connector interactions. The module is currently isolated in the dependency graph (spike code), integrating internally with `audit`, `policy`, `shim`, and `connectors` submodules.

**Public surface:**
- `ConnectorGateway`
- `connector_gateway`

**Collaborators:**
- `audit`
- `policy`
- `shim`
- `connectors`

> _Evidence_: `spikes/HUB-006/gateway/__init__.py:1`, `spikes/HUB-006/gateway/connector_gateway.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/hub`
Provides the central `hub` package that coordinates integration workflow execution. The `IntegrationHub` class in `integration_hub.py` orchestrates workflow runs by dispatching connector steps through a gateway and recording every interaction via an audit trail. The package `__init__.py` re-exports functionality from `integration_hub` to expose it at the package level. This module is isolated in the dependency graph (no fan-in or fan-out to other tracked modules), suggesting it is a self-contained spike prototype.

**Public surface:**
- `IntegrationHub`

**Collaborators:**
- `audit`
- `gateway`

> _Evidence_: `spikes/HUB-006/hub/__init__.py:1`, `spikes/HUB-006/hub/integration_hub.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/policy`
Provides policy enforcement for connector invocations via an Open Policy Agent (OPA) integration. Implements deny-by-default evaluation of tenant-specific policies covering connector allowlists, operation permissions, region restrictions, data classification limits, and data residency validation. This module is currently isolated (no intra-project fan-in or fan-out), suggesting it is a self-contained spike prototype for HUB-006.

**Public surface:**
- `opa_engine`
- `PolicyDecision`
- `OPAPolicyEngine`

> _Evidence_: `spikes/HUB-006/policy/__init__.py:1`, `spikes/HUB-006/policy/opa_engine.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/shim`
Provides an authentication and security shim layer that mediates credentials between upstream callers and downstream connectors. It composes an `AuthShim` (with pluggable `AuthStrategyHandler` strategies for OAuth password/JWT and API keys, plus a `ConfigurableResponseFilter` for PII redaction) with a `ThreatValidator` that enforces defense-in-depth checks (SQL injection, XSS, path traversal, rate limiting, anomaly and payload size detection) and emits audit events at security boundaries. Depends on `config` for shim configuration, and integrates with external `vault` and `audit` services for secret retrieval and security event logging.

**Public surface:**
- `ConfigurableResponseFilter`
- `AuthStrategyHandler`
- `AuthShim`
- `ThreatLevel`
- `ThreatValidator`

**Collaborators:**
- `config`
- `audit`
- `vault`

> _Evidence_: `spikes/HUB-006/shim/__init__.py:1`, `spikes/HUB-006/shim/auth_shim.py:1`, `spikes/HUB-006/shim/threat_validator.py:1` (confidence 0.80)

## Module: `spikes/HUB-006/tests`
Provides the comprehensive test suite for the HUB-006 spike, validating end-to-end behavior of the Hub-Gateway-Shim architecture including secure token exchange, policy enforcement, response filtering, audit logging, data residency, and threat validation. Contains connector-specific integration tests for Salesforce (OAuth Password), ServiceNow (API Key), and Zendesk (OAuth 2.0 JWT Bearer), each exercising authentication flows, CRUD/query operations, PII filtering, and audit trail correctness. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with being a spike-local test harness that imports the spike's `hub`, `gateway`, `audit`, `policy`, `vault`, and `shim` components directly.

**Public surface:**
- `TestTokenExchange`
- `TestPolicyEnforcement`
- `TestResponseFiltering`
- `TestAuditTrail`
- `TestResidency`
- `run_tests`
- `TestSalesforceOAuthPassword`
- `TestSalesforceAuditTrail`
- `TestSalesforceQueryOperations`
- `run_salesforce_tests`
- `TestServiceNowAPIKey`
- `TestServiceNowPIIFiltering`
- `TestServiceNowAuditTrail`
- `TestServiceNowConfiguration`
- `run_servicenow_tests`
- `TestThreatValidation`
- `TestZendeskOAuthJWT`
- `TestZendeskPIIFiltering`
- `TestZendeskAuditTrail`
- `TestZendeskJWTConfiguration`

**Collaborators:**
- `hub`
- `gateway`
- `audit`
- `policy`
- `vault`
- `shim`
- `shim.auth_shim`
- `shim.threat_validator`

> _Evidence_: `spikes/HUB-006/tests/__init__.py:1`, `spikes/HUB-006/tests/test_hub_006.py:1`, `spikes/HUB-006/tests/test_salesforce.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001`
Contains a self-contained spike (SHARED-001) demonstrating a Multi-Region Data Residency Pattern, ensuring tenant data stays within designated regions for compliance. Provides project-level scaffolding — configuration loading via `.env`, Python dependencies, documentation, and a top-level test orchestrator that runs the spike's regional routing, data residency, global metadata, and end-to-end test suites from the `tests` module and reports acceptance criteria results.

**Public surface:**
- `run_all_tests`
- `config.py`

**Collaborators:**
- `tests`

> _Evidence_: `spikes/SHARED-001/.gitignore:1`, `spikes/SHARED-001/README.md:1`, `spikes/SHARED-001/config.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/api`
Provides the FastAPI-based HTTP entrypoint for the SHARED-001 spike on multi-region tenant data residency. It exposes REST endpoints (`get_tenant_data`, `get_tenant_metadata`, `get_tenants_in_region`, `test_cross_region_access`) that route tenant requests to the correct regional data store while enforcing residency rules, composing the `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata` components and reading settings from `config`.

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
Enforces regional data access policies for tenants, ensuring that access requests respect the tenant's designated home region. It composes region configuration data from the `config` module to validate tenant-region bindings, authorize cross-region access checks, and block unauthorized cross-region data access. This is a leaf enforcement layer within the SHARED-001 spike, currently with no internal consumers.

**Public surface:**
- `validate_tenant_region`
- `can_access_tenant_data`
- `block_cross_region_access`

**Collaborators:**
- `config`
- `router.region_router`

> _Evidence_: `spikes/SHARED-001/enforcement/__init__.py:1`, `spikes/SHARED-001/enforcement/region_enforcement.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/metadata`
Provides a centralized metadata layer for the SHARED-001 spike, exposing a `GlobalMetadataStore` that tracks tenant configuration and tenant-to-region mappings across all regions. It supports tenant existence checks, region lookups, and configuration retrieval, drawing tenant/region definitions from the `config` module it depends on.

**Public surface:**
- `GlobalMetadataStore`

**Collaborators:**
- `config`

> _Evidence_: `spikes/SHARED-001/metadata/__init__.py:1`, `spikes/SHARED-001/metadata/global_metadata.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/regions`
Provides mock region-specific data stores for a multi-tenant, multi-region system (EU, US, AP), each offering CRUD-like operations for tenant data along with region metadata. Exposes a factory function to look up the appropriate region store by region code, enabling region-based data routing. The module is isolated in the dependency graph, suggesting it is a self-contained spike/prototype for exploring regional data partitioning.

**Public surface:**
- `APRegion`
- `EURegion`
- `USRegion`
- `get_region_store`

> _Evidence_: `spikes/SHARED-001/regions/__init__.py:1`, `spikes/SHARED-001/regions/ap_region.py:1`, `spikes/SHARED-001/regions/eu_region.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/router`
Provides tenant-to-region routing logic for a multi-region system. It maps tenants to their assigned geographic regions, validates region identifiers, and routes requests accordingly by consuming tenant/region mapping data from the `config` module.

**Public surface:**
- `get_region_for_tenant`
- `route_request`
- `is_valid_region`
- `get_all_tenants_for_region`

**Collaborators:**
- `config`

> _Evidence_: `spikes/SHARED-001/router/__init__.py:1`, `spikes/SHARED-001/router/region_router.py:1` (confidence 0.80)

## Module: `spikes/SHARED-001/tests`
Provides the test suite for the SHARED-001 spike, validating multi-region tenant infrastructure. Contains unit tests for region routing, data residency enforcement, and global metadata access, plus end-to-end integration tests that exercise the full flow across `router.region_router`, `regions.region_factory`, `enforcement.region_enforcement`, and `metadata.global_metadata`. The module is isolated in the dependency graph (no fan-in/fan-out), consistent with its role as a leaf-level test package.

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
Provides a self-contained local development environment for the SHARED-002 spike, orchestrating a full stack of backend infrastructure via Docker Compose (Kafka, Postgres, Redis, Qdrant, Temporal, OPA, Keycloak) alongside custom `hub` and `memory` services, with README documentation guiding developer setup and workflow. As an isolated module with no code-level fan-in or fan-out, it functions as a standalone environment scaffold rather than a consumed dependency.

**Public surface:**
- `docker-compose.yml`
- `hub`
- `memory`
- `postgres`
- `redis`
- `kafka`
- `temporal`
- `qdrant`
- `opa`
- `keycloak`

> _Evidence_: `spikes/SHARED-002/README.md:1`, `spikes/SHARED-002/docker-compose.yml:1` (confidence 0.80)

## Module: `spikes/SHARED-002/configs`
Provides sample JSON configuration fixtures for the SHARED-002 spike, containing example journey request payloads (tenant identifier, action type, message content) used for testing or demonstrating journey-related functionality. This module is isolated with no code dependencies.

**Public surface:**
- `sample_journey.json`

> _Evidence_: `spikes/SHARED-002/configs/sample_journey.json:1` (confidence 0.80)

## Module: `spikes/SHARED-002/configs/opa`
Provides the Open Policy Agent (OPA) policy configuration for the SHARED-002 spike. Contains a single Rego policy file (`policy.rego`) that defines authorization rules; presently a permissive `allow` rule used for local development that grants access to all requests. This module is isolated in the dependency graph and is intended to be loaded by an OPA runtime rather than imported by other code modules.

**Public surface:**
- `allow`

> _Evidence_: `spikes/SHARED-002/configs/opa/policy.rego:1` (confidence 0.80)

## Module: `spikes/SHARED-002/scripts`
Provides cross-platform developer convenience scripts (PowerShell for Windows, Bash for Unix-like systems) that bootstrap the local development environment for the SHARED-002 spike by changing to the project root and invoking `docker-compose up --build -d` to build and start services in detached mode. This module is isolated in the dependency graph, serving purely as an operational entry point rather than as an importable code dependency.

**Public surface:**
- `run_local.ps1`
- `run_local.sh`

**Collaborators:**
- `docker-compose (external tooling)`

> _Evidence_: `spikes/SHARED-002/scripts/run_local.ps1:1`, `spikes/SHARED-002/scripts/run_local.sh:1` (confidence 0.80)

## Module: `spikes/SHARED-002/services`
Declares the Python runtime dependencies for the SHARED-002 spike's services component, pinning the web framework and supporting libraries (`fastapi`, `uvicorn`, `httpx`, `pydantic`) needed to build and run FastAPI-based HTTP services. This module is isolated in the dependency graph and serves purely as a package manifest for environment setup rather than executing code.

> _Evidence_: `spikes/SHARED-002/services/requirements.txt:1` (confidence 0.80)

## Module: `spikes/SHARED-002/services/hub`
Implements the Hub service for the SHARED-002 spike — a FastAPI-based API gateway that receives `JourneyRequest` payloads via HTTP and forwards them to a downstream memory service (configured via environment) using `httpx`. Includes a `Dockerfile` for containerized deployment with Python 3.12 and uvicorn hot-reload. The module is isolated in the dependency graph (no in-repo fan-in or fan-out), suggesting it runs as a standalone service that communicates with peers over the network rather than via code imports.

**Public surface:**
- `app`
- `JourneyRequest`
- `run_journey`

> _Evidence_: `spikes/SHARED-002/services/hub/Dockerfile:1`, `spikes/SHARED-002/services/hub/main.py:1` (confidence 0.80)

## Module: `spikes/SHARED-002/services/memory`
Provides a standalone in-memory storage microservice for tenant-scoped action/payload data, exposed via a FastAPI HTTP endpoint and packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no direct code-level dependencies on other modules in the repo, suggesting it operates as an independent service consumed over the network.

**Public surface:**
- `StoreRequest`
- `store_memory`

> _Evidence_: `spikes/SHARED-002/services/memory/Dockerfile:1`, `spikes/SHARED-002/services/memory/main.py:1` (confidence 0.80)

## Module: `src/execution_service`
Bootstraps and exposes the execution service as a FastAPI application module. It initializes the shared Temporal SDK client and worker for the execution namespace, starts up and shuts down the journey store service, and aggregates all execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) for mounting into a parent app. This module is self-contained per the dependency graph (no cross-module fan-in/out recorded), acting as the composition root for the execution service subsystem.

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
Provides the core Temporal-backed infrastructure for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey planning/execution state, a client (`ExecutionServiceTemporalClient`) for orchestrating journey and execution workflow lifecycle operations (create, update, query, cancel, approve steps), and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers across per-tenant task queues. This module is isolated per the graph, exposing lazy-loaded entry points that other parts of the execution service consume to interact with Temporal.

**Public surface:**
- `JourneyStoreWorkflow`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`

**Collaborators:**
- `services.temporal_service.client`
- `execution_service.executor.normalizer`
- `execution_service.executor.temporal.workflow`
- `execution_service.executor.caller_token_store`
- `temporalio`

> _Evidence_: `src/execution_service/core/__init__.py:1`, `src/execution_service/core/journey_store_workflow.py:1`, `src/execution_service/core/temporal_client.py:1` (confidence 0.80)

## Module: `src/execution_service/executor`
This module implements the Journey Executor subsystem responsible for orchestrating the execution of normalized workflow plans within the execution service. It normalizes heterogeneous plan/agent-matching payloads into a canonical `NormalizedPlan`, sequentially executes each step through a three-tier resolution cascade (MCP tools → registered agents/direct API → LLM fallback), and streams lifecycle events as Server-Sent Events. It handles authentication for both agent-level (`AgentAuthProvider`) and marketplace agent (`marketplace_auth`) outbound calls, detects and manages Human-In-The-Loop scenarios (`HITLDetector`), matches workflow steps to concrete MCP tools (`MCPToolMatcher`/`DynamicMCPToolMatcher`), fetches presigned URL content, and persists caller tokens via Redis. The module is designed to be compatible with the Temporal workflow sandbox (via lazy loading in `__init__`) and exposes `ExecutionOrchestrator` as the primary entry point that composes `PlanNormalizer`, `StepExecutor`, and `Activity`/`ExecuteStepActivity` to bridge plans to streamed SSE output.

**Public surface:**
- `ExecutionOrchestrator`
- `StepExecutor`
- `Activity`
- `ExecuteStepActivity`
- `PlanNormalizer`
- `HITLDetector`
- `HITLScenario`
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`
- `AgentAuthProvider`
- `PresignedURLFetcher`
- `NormalizedPlan`
- `NormalizedStep`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `ExecutionResult`
- `StepContext`
- `HITLStepConfig`
- `HITLDecision`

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
Implements the Temporal-based execution backend for journey/plan orchestration in the execution service. It defines durable Temporal workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) and their supporting activities (`resolve_and_execute_step`) for executing agent steps with DAG-based dependency resolution, parallel execution with throttling, retry logic, and human-in-the-loop (HITL) gates for step selection and approval. It provides a client (`ExecutorTemporalClient`) for starting/querying/signaling workflows, an SSE streaming bridge (`TemporalExecutionStreamHelper`), and an embedded per-tenant worker (`EmbeddedTemporalWorker`). Internal helpers cover DAG utilities, error classification for retryability, HITL signal handling, and tool execution orchestration. This module is self-contained (isolated in the dependency graph) and encapsulates all Temporal-specific concerns behind the executor API.

**Public surface:**
- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `resolve_and_execute_step`
- `ExecutorTemporalClient`
- `TemporalClientWrapper`
- `TemporalExecutionStreamHelper`
- `EmbeddedTemporalWorker`
- `HITLHandler`
- `ToolExecutionHandler`
- `classify_step_failure`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `ensure_sequential_deps`

**Collaborators:**
- `execution_service.executor.activity`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.executor.presigned_url_fetcher`
- `execution_service.repositories.agent_registry_repository`
- `execution_service.repositories.tenant_config_repository`
- `services.temporal_service`
- `helpers.event_builder`
- `utils.control_team_event_emitter`

> _Evidence_: `src/execution_service/executor/temporal/__init__.py:1`, `src/execution_service/executor/temporal/README.md:1`, `src/execution_service/executor/temporal/activities.py:1` (confidence 0.80)

## Module: `src/execution_service/models`
Defines the Pydantic request and response schemas that constitute the wire-level API contract for the execution service. Covers journey lifecycle operations (create, update, execute, cancel), human-in-the-loop input submission, journey state/payload retrieval, and step output updates/results. This module is isolated in the dependency graph, serving as a standalone schema layer intended to be consumed by API route handlers.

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
Provides data access for agent registry entries, exposing CRUD operations over agent configurations. Supports a dual-mode implementation: PostgreSQL-backed persistence for production and local JSON file storage for mock/testing scenarios. This module is currently isolated in the dependency graph, suggesting it is a leaf repository layer to be consumed by higher-level services within the execution_service.

**Public surface:**
- `AgentRegistryRepository`
- `_record_to_agent`

**Collaborators:**
- `models.agent_registry`
- `tenantconfig.database`

> _Evidence_: `src/execution_service/repositories/agent_registry_repository.py:1` (confidence 0.80)

## Module: `src/execution_service/routers`
Defines the HTTP/SSE API surface of the Execution Service via FastAPI routers, exposing endpoints for the full journey lifecycle: creation and state management (`journeys.py`), execution with streaming (`execute.py`, `stream.py`), input/approval signaling (`input.py`), planning state transitions (`planning.py`), step result retrieval and mutation (`steps.py`), workflow context aggregation for Ask Mode Q&A (`context.py`), and health checks (`health.py`). Routers validate incoming requests, enforce auth via token claims, delegate persistence to `JourneyStoreService`, and coordinate Temporal workflow execution through the execution client, streaming formatted events back to clients as SSE.

**Public surface:**
- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `execute_journey_stream`
- `stream_journey_events`
- `send_journey_input`
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `get_step_result`
- `update_step_output`
- `get_workflow_context`
- `health_check`

**Collaborators:**
- `execution_service.models.requests`
- `execution_service.models.responses`
- `execution_service.services.journey_store`
- `execution_service.core.temporal_client`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.utils.validation`
- `auth`
- `utils.control_team_event_emitter`

> _Evidence_: `src/execution_service/routers/context.py:1`, `src/execution_service/routers/execute.py:1`, `src/execution_service/routers/health.py:1` (confidence 0.80)

## Module: `src/execution_service/services`
Provides a service layer for journey lifecycle management, exposing operations to create, update, cancel, and rerun journeys, as well as query journey/execution state and step results. Delegates the actual orchestration to a Temporal workflow client from `execution_service.core.temporal_client`. Currently isolated in the module dependency graph (no fan-in/fan-out recorded), suggesting it is either a newly introduced service layer or consumed via runtime wiring not captured statically.

**Public surface:**
- `JourneyStoreService`

**Collaborators:**
- `execution_service.core.temporal_client`

> _Evidence_: `src/execution_service/services/journey_store.py:1` (confidence 0.80)

## Module: `src/execution_service/utils`
Provides shared utility helpers for the `execution_service`, currently focused on validating HTTP tracing and transaction-related headers (trace-id, transaction-id, product-caller) for incoming FastAPI requests. The module is isolated in the dependency graph, exposing helpers that callers within the service can import ad hoc rather than being wired into a broader import chain.

**Public surface:**
- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

> _Evidence_: `src/execution_service/utils/__init__.py:1`, `src/execution_service/utils/__init__.py:1`, `src/execution_service/utils/__init__.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub`
Serves as the top-level package for the AI Integration Hub, providing a FastAPI application (`app.py`) that acts as the main web server entry point. It configures HTTP routes for chat, evaluation, health checks, models, and agents; wires up middleware, exception handlers, and application lifecycle hooks (startup/shutdown); runs Alembic database migrations; and initializes supporting services such as the execution service client, agent registry, Redis LLM cache, tenant database, and control team event emitter. The package is currently isolated in the dependency graph, indicating it is a standalone service.

**Public surface:**
- `app`
- `startup_event`
- `shutdown_event`
- `http_exception_handler`
- `unhandled_exception_handler`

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
- `tenantconfig.database`

> _Evidence_: `src/reinvention_ai_integration_hub/__init__.py:1`, `src/reinvention_ai_integration_hub/app.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/agent_matching`
Provides agent matching strategies that pair workflow steps with suitable agents from a registry. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and exposes two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based scoring, and `SingleShotAgentMatcher`, which uses a single LLM call to rank agents across all steps with validation, dependency resolution, and retry logic. The module appears to be currently isolated in the module dependency graph (no fan-in or fan-out recorded), though its files reference agent registry services, MCP connectors, tenant config repositories, A2A clients, and prompt templates.

**Public surface:**
- `WorkflowStep`
- `RankedAgent`
- `StepAgentMatch`
- `HybridAgentMatcherError`
- `HybridAgentMatcherResult`
- `HybridAgentMatcher`
- `SingleShotAgentMatcher`
- `SingleShotAgentMatcherError`

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:1`, `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py:1`, `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/agent_matching/a2a`
Implements the Agent-to-Agent (A2A) protocol integration layer for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` exposing FastAPI endpoints for publishing Agent Cards and matching agents by skills, (2) an `A2AClientAgent` for delegating tasks to and executing work on remote agents following the A2A protocol, and (3) an `A2ASDKAdapter` that bidirectionally converts between the project's internal `a2a_protocol` models and the official `a2a-sdk` types. Together these enable both inbound agent discovery and outbound task delegation over A2A while preserving compatibility with existing internal models. The graph reports this module as isolated, so no other modules in the tracked graph currently import from or into it.

**Public surface:**
- `A2AClientAgent`
- `get_a2a_client_agent`
- `TaskRequirements`
- `TaskPriority`
- `AgentMatch`
- `DelegatedTask`
- `A2AClientAgentError`
- `TaskDelegationError`
- `A2ASDKAdapter`
- `get_sdk_adapter`
- `AgentCardService`
- `get_agent_card_service`
- `get_well_known_agent_card`
- `get_agent_card_litellm`
- `discover_agents`
- `get_agent_card_by_id`
- `get_agent_skills`
- `match_agents_by_skills`
- `SkillMatchRequest`
- `SkillMatchResult`

**Collaborators:**
- `models.a2a_protocol`
- `models.agent_registry`
- `services.agent_registry_service`
- `a2a.client (a2a-sdk)`
- `a2a.types (a2a-sdk)`
- `fastapi`
- `httpx`

> _Evidence_: `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py:1`, `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:1`, `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/auth`
Provides authentication and authorization services for the reinvention_ai_integration_hub, centered on Keycloak integration. It handles JWT Bearer token validation using JWKS-fetched signing keys, OAuth 2.0 token exchange (RFC 8693), and role/permission-based access decisions. Exposes FastAPI dependency injection (`get_token_claims`) that verifies incoming tokens, extracts user and realm claims into a `TokenClaims` dataclass, enforces role policies, and seeds request-scoped event context for downstream emitters.

**Public surface:**
- `TokenClaims`
- `get_token_claims`
- `validate_token`
- `exchange_token`
- `resolve_em_token`
- `check_decision`

**Collaborators:**
- `utils.control_team_event_emitter`
- `fastapi`
- `fastapi.security`
- `jwt`
- `requests`

> _Evidence_: `src/reinvention_ai_integration_hub/auth/__init__.py:1`, `src/reinvention_ai_integration_hub/auth/dependency.py:1`, `src/reinvention_ai_integration_hub/auth/keycloak.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/core`
Provides the core orchestration and execution layer for the Reinvention AI Integration Hub, encompassing agentic conversation loops with LLM tool calling, MCP (Model Context Protocol) tool discovery and execution, Agent-to-Agent (A2A) protocol communication, planning workflows with validation and state machines, and dynamic skill/prompt loading. It coordinates multi-turn LLM interactions, handles tool approval flows, sanitizes messages, routes tool calls to MCP servers with tenant-based filtering, and emits SSE events for real-time planning lifecycle updates.

**Public surface:**
- `AgenticOrchestrator`
- `MCPConnector`
- `get_tool_server_map`
- `MCPExecutor`
- `ToolCallHandler`
- `generate_tool_description`
- `A2ACaller`
- `A2ACallerError`
- `A2ACardResolutionError`
- `A2ASkillNotFoundError`
- `A2AJsonRpcError`
- `fetch_agent_card`
- `call_a2a_jsonrpc`
- `build_message_params`
- `build_task_params`
- `PlanValidator`
- `PlanningFailedError`
- `AgentActivityEmitter`
- `build_agent_activity_event`
- `SkillsLoader`

**Collaborators:**
- `reinvention_ai_integration_hub.models.chat_completion`
- `reinvention_ai_integration_hub.models.tenant_config`
- `reinvention_ai_integration_hub.models.planning`
- `reinvention_ai_integration_hub.services.agent_registry_service`

> _Evidence_: `src/reinvention_ai_integration_hub/core/__init__.py:1`, `src/reinvention_ai_integration_hub/core/a2a_caller.py:1`, `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/executor`
Provides the executor layer responsible for mapping abstract workflow steps to concrete MCP (Model Context Protocol) tool invocations. It exposes two matching strategies: `MCPToolMatcher`, a lightweight heuristic matcher tailored for market-research workflows, and `DynamicMCPToolMatcher`, an LLM-driven semantic matcher that resolves steps against tools discovered at runtime. The package uses lazy `__getattr__` loading to defer heavy imports until accessed. The module is currently isolated in the dependency graph (no fan-in or fan-out), suggesting it is a standalone component intended to be wired in by higher-level orchestration code.

**Public surface:**
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`

**Collaborators:**
- `core.mcp_connector`
- `models.chat_completion`

> _Evidence_: `src/reinvention_ai_integration_hub/executor/__init__.py:1`, `src/reinvention_ai_integration_hub/executor/mcp_tool_matcher.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/helpers`
Provides shared helper utilities for the reinvention_ai_integration_hub, including SSE stream response building (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), metadata assembly (`MetadataBuilder`), Claude Agent Skill loading with hot-reload and YAML front-matter parsing (`ClaudeSkillLoader`), stateless journey progress tracking from conversation history (`JourneyContextTracker`), and a standalone CLI tool (`populate_marketplace_info.py`) for populating agent marketplace metadata into a Postgres registry. Together these modules standardize how streaming LLM output, journey/step events, metadata, and skill definitions are produced and consumed across the hub.

**Public surface:**
- `stream_response_builder`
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

**Collaborators:**
- `helpers.event_builder`
- `helpers.journey_context_tracker`
- `helpers.metadata_builder`
- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

> _Evidence_: `src/reinvention_ai_integration_hub/helpers/__init__.py:1`, `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py:1`, `src/reinvention_ai_integration_hub/helpers/event_builder.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/models`
This module centralizes all Pydantic data models used across the Reinvention AI Integration Hub, defining the schemas for tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with lifecycle operations, the Agent-to-Agent (A2A) Protocol v1.0 (agent cards, tasks, messages, authentication), context building from Enterprise Memory, workflow planning and execution, and evaluation result tracking. It acts as the shared type/schema layer for the application, exporting core models via its `__init__.py` for use by other modules. The graph indicates this module is currently isolated (no fan-in/fan-out edges detected), suggesting it is either consumed dynamically or the graph analysis did not capture its consumers.

**Public surface:**
- `TenantConfig`
- `ChatCompletionRequest`
- `ChatCompletionResponse`
- `AgentRegistry`
- `A2AProtocol`
- `A2AAgentCard`
- `A2ATask`
- `AgentCard`
- `AgentSkill`
- `AgentCapabilities`
- `AgentRegistryCreate`
- `AgentRegistryUpdate`
- `AgentUploadResponse`
- `ChatMessage`
- `ToolCall`
- `AgenticState`
- `MCPProviderFields`
- `ContextBuilderConfig`
- `ProjectContext`
- `ChatContext`

> _Evidence_: `src/reinvention_ai_integration_hub/models/__init__.py:1`, `src/reinvention_ai_integration_hub/models/a2a_protocol.py:1`, `src/reinvention_ai_integration_hub/models/agent_registry.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/prompts`
Central repository for prompt templates used across the AI integration hub, organizing prompts by functional area including agent ranking, journey synthesis, skill inference, summarization, ask-mode intent classification, and evaluation. Currently, most submodules are placeholders, with `ask_mode_intent` being the primary populated module providing the `ASK_MODE_INTENT_PROMPT` for classifying user queries as either contextual questions requiring RAG retrieval or general chat. The graph indicates this module is isolated, suggesting prompts are either not yet wired into consumers or accessed dynamically.

**Public surface:**
- `ASK_MODE_INTENT_PROMPT`

> _Evidence_: `src/reinvention_ai_integration_hub/prompts/__init__.py:1`, `src/reinvention_ai_integration_hub/prompts/agent_ranking.py:1`, `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/repositories`
Provides the data access layer for the integration hub, encapsulating persistence logic for agent registry entries, tenant configurations, and workflow domain objects. It implements the repository pattern with support for PostgreSQL (via SQLAlchemy) and mock/JSON storage backends, and defines abstract interfaces (e.g., `WorkflowRepository`) that concrete implementations like `SQLAlchemyWorkflowRepository` fulfill. This module isolates CRUD operations, ORM mapping, and serialization concerns from the rest of the application.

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
Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing REST endpoints across several domains: chat completions with semantic caching and streaming support (`chat.py`), agent registry CRUD and status management (`agents.py`), evaluation result retrieval (`evaluation.py`), model listing with tenant-aware allowlists proxying to LiteLLM (`models.py`), and service health/root informational endpoints (`health.py`). Each router handles authentication, request validation, and delegates business logic to underlying services and repositories. The package `__init__.py` aggregates `chat` and `health` routers for consumption by the main application entry point.

**Public surface:**
- `router`
- `chat_completions`
- `chat_completions_stream`
- `reconnect_journey_stream`
- `invalidate_chat_cache`
- `get_agent`
- `list_agents`
- `create_agent`
- `delete_agent`
- `update_agent_status`
- `AgentStatusUpdate`
- `get_evaluation`
- `list_models`
- `root`
- `health_check`

**Collaborators:**
- `auth`
- `models.agent_registry`
- `models.chat_completion`
- `models.evaluation`
- `services.agent_registry_service`
- `services.manifest_transformer`
- `services.journey_builder_service`
- `services.redis_llm_cache_service`
- `services.evaluation_service`
- `repositories.tenant_config_repository`

> _Evidence_: `src/reinvention_ai_integration_hub/routers/__init__.py:1`, `src/reinvention_ai_integration_hub/routers/agents.py:1`, `src/reinvention_ai_integration_hub/routers/chat.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services`
This module implements the service layer of the Reinvention AI Integration Hub, orchestrating business logic for AI-powered journey building, workflow planning, and conversational agent flows. It provides services for agent registry management with in-memory caching (`AgentRegistryService`), document retrieval and RAG-based context injection (`DocumentRetrievalService`, `ContextBuilderService`, `DocumentProcessor`), conversation handling (`ConversationIntentDetector`, `ConversationSummarizer`, `ConversationBuilderService`, `FormMetadataExtractor`), workflow planning and execution (`PlanningService`, `WorkflowMatchingService`, `WorkflowPlanParser`, `JourneyBuilderService`, `ExecutionServiceClient`), LLM response evaluation (`EvaluationService`), Redis-backed LLM caching (`RedisLlmCacheService`), skill classification (`SubskillClassifier`), and marketplace manifest transformation (`transform_marketplace_manifest`). The `JourneyBuilderService` acts as the central orchestrator composing most of the other services in this package with core orchestration, repositories, and helpers modules.

**Public surface:**
- `AgentRegistryService`
- `get_agent_registry_service`
- `ContextBuilderService`
- `get_context_builder_service`
- `ConversationBuilderService`
- `ConversationIntentDetector`
- `ConversationSummarizer`
- `DocumentProcessor`
- `DocumentRetrievalService`
- `get_document_retrieval_service`
- `EvaluationService`
- `ExecutionServiceClient`
- `get_execution_service_client`
- `FormMetadataExtractor`
- `JourneyBuilderService`
- `transform_marketplace_manifest`
- `PlanningService`
- `WorkflowNotFoundError`
- `RedisLlmCacheService`
- `get_llm_cache_service`

**Collaborators:**
- `reinvention_ai_integration_hub.core`
- `reinvention_ai_integration_hub.repositories`
- `reinvention_ai_integration_hub.models`
- `reinvention_ai_integration_hub.agent_matching`
- `reinvention_ai_integration_hub.helpers`
- `reinvention_ai_integration_hub.auth`
- `reinvention_ai_integration_hub.prompts`
- `reinvention_ai_integration_hub.utils`
- `reinvention_ai_integration_hub.executor`

> _Evidence_: `src/reinvention_ai_integration_hub/services/__init__.py:1`, `src/reinvention_ai_integration_hub/services/agent_registry_service.py:1`, `src/reinvention_ai_integration_hub/services/context_builder_service.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service`
Self-contained deployment module that packages and configures a LiteLLM proxy server for multi-tenant LLM routing across 30+ providers (OpenAI, Anthropic, Gemini, Groq). It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) composing a PostgreSQL backend, the LiteLLM proxy, and an MCP config sync sidecar. The module handles configuration loading (`Config`), health checks (`healthcheck.py`), and synchronization of MCP server definitions from a YAML file into the LiteLLM database (`sync_mcp_servers_to_db`). The module is isolated (no in-repo imports or importers), operating as a standalone infrastructure/proxy service.

**Public surface:**
- `Config`
- `sync_mcp_servers_to_db`
- `healthcheck.py`
- `docker-compose.yml`
- `Dockerfile.sync`
- `entrypoint-sync.sh`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore:1`, `src/reinvention_ai_integration_hub/services/litellm_service/.env.example:1`, `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/client`
Provides a unified client facade for LiteLLM model inference within the integration hub, abstracting the choice between SDK-based and Proxy-based connectors. It exposes a single entry point that handles initialization, streaming and non-streaming completion requests, model discovery, and health checks by delegating to the appropriate underlying connector implementation.

**Public surface:**
- `client`
- `ConnectorType`
- `LiteLLMClient`

**Collaborators:**
- `connectors.sdk_connector`
- `connectors.proxy_connector`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/connectors`
Provides connector implementations for interfacing with LiteLLM in two modes: direct SDK-based access (`SDKConnector`) for in-process model inference, and HTTP-based access (`ProxyConnector`) for communicating with a remote LiteLLM Proxy Server. Both connectors expose a consistent surface for completions, streaming completions, model listing, and health checks, enabling the parent `litellm_service` to abstract over deployment topology. This module is currently isolated in the dependency graph and acts as a self-contained integration layer.

**Public surface:**
- `SDKConnector`
- `ProxyConnector`
- `sdk_connector`
- `proxy_connector`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/server`
Provides the runtime configuration and launcher for a self-hosted LiteLLM proxy server that fronts multiple AI providers (OpenAI, Anthropic, AWS Bedrock, Google, Groq, Cohere, Azure, Mistral, Meta, Perplexity, Together AI). The `start_server.py` script bootstraps the process by verifying/installing dependencies, loading environment variables from `.env`, and spawning the LiteLLM proxy subprocess against `config.yaml`, which declares the `model_list` and per-model `litellm_params` routing. This module is isolated in the dependency graph, functioning as a standalone operational entrypoint rather than a library consumed by other modules.

**Public surface:**
- `check_and_install_dependencies`
- `load_environment`
- `start_server`
- `main`
- `model_list`
- `litellm_params`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/server/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/server/config.yaml:1`, `src/reinvention_ai_integration_hub/services/litellm_service/server/start_server.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/test`
Provides a test/validation suite for the LiteLLM service, exercising client behavior across multiple scenarios: SDK-vs-proxy performance comparison, multi-model routing through the proxy, transcript summarization (CLI and library), tenant-based model access restrictions, and rate-limit/throttling validation. Each test script loads configuration via `dotenv` and the `config` module, invokes the `LiteLLMClient` from `client.client`, collects metrics (latency, tokens, success/failure), and produces JSON reports for regression and operational verification.

**Public surface:**
- `PerformanceComparison`
- `MultiModelProxyTester`
- `TranscriptSummarizer`
- `TenantRestrictionTester`
- `print_header`
- `print_test_info`
- `make_test_request`
- `run_throttling_test`
- `main`

**Collaborators:**
- `config`
- `client.client`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/__init__.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/testcomparisonsdkandproxy.py:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/testdifferentmodelusingproxy.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/test/data`
Holds static test fixture data (sample transcript text files) used by the litellm_service test suite. Contains `sample_transcript.txt` (a Q1 planning meeting transcript) and `testdata1.txt` (a customer service banking call transcript) to exercise transcript processing and summarization logic. This directory is isolated in the dependency graph as it exports no code symbols.

**Public surface:**
- `sample_transcript.txt`
- `testdata1.txt`

**Collaborators:**
- `litellm_service tests`

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/data/sample_transcript.txt:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/data/testdata1.txt:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/litellm_service/test/output`
This module serves as an output artifact directory for the LiteLLM service test suite, storing JSON files that capture results from various test executions. It archives performance benchmark comparisons between SDK and Proxy connectors, multi-model performance metrics, tenant-based access restriction validation results, and throttling/rate-limiting test outcomes. The module is isolated with no code dependencies, functioning purely as a persistent record of test runs with timestamped filenames for historical tracking and debugging.

> _Evidence_: `src/reinvention_ai_integration_hub/services/litellm_service/test/output/comparison_sdk_proxy_20260112_130045.json:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/output/comparison_sdk_proxy_20260112_140633.json:1`, `src/reinvention_ai_integration_hub/services/litellm_service/test/output/multimodel_metrics_20260112_140456.json:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/temporal_service`
Provides shared Temporal workflow infrastructure for the Integration Hub monorepo, wrapping the Temporal SDK client for connection management and exposing singleton accessors for a Temporal client and worker. Includes Docker Compose orchestration for running the Temporal server, UI, and PostgreSQL backend, plus environment configuration templates covering connection settings, task queues, worker concurrency, retries, timeouts, and human-in-the-loop parameters. This module appears isolated in the dependency graph, serving as standalone infrastructure to be consumed by other services requiring durable workflow execution.

**Public surface:**
- `set_temporal_client`
- `set_temporal_worker`
- `client`
- `worker`
- `TemporalClientWrapper`

**Collaborators:**
- `temporalio.client`
- `services.temporal_planning.worker`

> _Evidence_: `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py:1`, `src/reinvention_ai_integration_hub/services/temporal_service/.env.example:1`, `src/reinvention_ai_integration_hub/services/temporal_service/README.md:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/services/workflow_context_source`
Defines an abstraction for retrieving workflow execution context data for journeys, along with a factory for instantiating concrete implementations by source type. Currently provides a Temporal-backed implementation (`TemporalWorkflowContextSource`) that fetches context via an execution service client. The module is isolated in the dependency graph, suggesting it is either newly introduced or consumed dynamically/via string-based lookups rather than direct imports.

**Public surface:**
- `WorkflowContextSource`
- `get_workflow_context_source`
- `TemporalWorkflowContextSource`

**Collaborators:**
- `services.execution_service_client`

> _Evidence_: `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py:1`, `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py:1`, `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/tenantconfig`
Provides tenant configuration persistence abstraction for the integration hub, defining a `DatabaseAdapter` interface and concrete implementations for AWS RDS PostgreSQL and local JSON-file-based mocking. Manages SQLAlchemy models (`TenantConfigTable`, `AgentRegistryTable`), session lifecycle, and exposes a factory (`get_database_adapter`) that selects the appropriate adapter based on environment configuration. This module appears isolated in the current dependency graph but is designed as the tenant/agent configuration data-access layer for the broader system.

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

**Collaborators:**
- `models.tenant_config`

> _Evidence_: `src/reinvention_ai_integration_hub/tenantconfig/__init__.py:1`, `src/reinvention_ai_integration_hub/tenantconfig/adapter.py:1`, `src/reinvention_ai_integration_hub/tenantconfig/aws_rds_postgres.py:1` (confidence 0.80)

## Module: `src/reinvention_ai_integration_hub/utils`
Provides shared utility functionality for the Integration Hub, including a comprehensive Control Team event emission subsystem (lifecycle events for streams, journeys, and step executions with JWT/trace context tracking and Kafka publication) and validation/sanitization helpers for API tracing headers. Also documents the Control Team event schemas via `CT_Events_README.md`. Currently isolated in the dependency graph with no recorded intra-project fan-in or fan-out.

**Public surface:**
- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
- `emit_http_error_event`
- `emit_internal_error_event`
- `build_event_context`
- `emit_event`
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
Provides the pytest-based test suite for the reinvention_ai_integration_hub project, covering unit and integration tests across the agent registry, chat completions API (streaming, caching, Bedrock models, query flows), routing and intent detection, workflow matching, ServiceNow client and ITSM agent responses, manifest transformation, marketplace authentication, caller token storage, Redis LLM cache keying, control team event emission, and the core IntegrationEngine. It also bundles a runnable FastAPI harness (`agent_registry_app.py`) and launcher (`start_agent_registry_server.py`) used by tests and spikes. Consumed by the `spikes/HUB-003`, `spikes/HUB-006`, and `spikes/SHARED-001` modules as their validation and reference-implementation source.

**Public surface:**
- `agent_registry_app (FastAPI app with endpoints: root, health_check, get_all_agents, get_agent_by_id, get_hyperscalar_agents, get_framework_agents, create_agent, update_agent, delete_agent, deactivate_agent, activate_agent, get_cache_stats, invalidate_cache, match_workflow)`
- `test_agent_registry`
- `test_chat_completions_query`
- `test_chat_completions_stream`
- `test_get_incident`
- `test_get_comments`
- `test_search_knowledge_base`
- `test_list_incidents`
- `extract_matching_payload`
- `main`

**Collaborators:**
- `spikes/HUB-003`
- `spikes/HUB-006`
- `spikes/SHARED-001`
- `reinvention_ai_integration_hub.services.agent_registry_service`
- `reinvention_ai_integration_hub.services.workflow_matching_service`
- `reinvention_ai_integration_hub.services.redis_llm_cache_service`
- `reinvention_ai_integration_hub.services.journey_builder_service`
- `reinvention_ai_integration_hub.services.conversation_builder_service`
- `reinvention_ai_integration_hub.services.conversation_intent_detector`
- `reinvention_ai_integration_hub.agent_matching.llm_agent_matcher`

> _Evidence_: `tests/__init__.py:1`, `tests/agent_registry_app.py:1`, `tests/conftest.py:1` (confidence 0.80)

## Module: `tests/data`
Holds static JSON test fixtures used by the test suite, including sample workflows (collect-to-cash, proposal development, medical device, mainframe-to-cloud migration), journey creation payloads, and GPT-4 model configuration payloads. These files provide input data for validating workflow processing, journey creation, and prompt builder functionality without depending on other modules.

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
