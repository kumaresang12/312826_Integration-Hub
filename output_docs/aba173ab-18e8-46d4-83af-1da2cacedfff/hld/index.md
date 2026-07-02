# code-analyser-repo-gord7d8b — High-Level Design

The Reinvention AI Integration Hub solves a familiar problem for enterprises that want to automate complex workflows with AI: how do you orchestrate multi-step tasks that combine large language models, third-party tools, human approvals, and agent-to-agent collaboration, all while keeping tenant data isolated and regionally compliant? This platform provides an OpenAI-compatible chat API and a durable workflow engine that executes what we call "journeys"—structured, agentic workflows that can reason with an LLM, call out to tools through the Model Context Protocol, delegate subtasks to other agents, and pause for human review before continuing.

Under the hood, the system is built from two production services and a large family of experimental prototypes. The main API service (`reinvention_ai_integration_hub`) handles chat completions, agent discovery, and tenant configuration, while the execution service runs journeys as durable Temporal workflows with per-tenant task queues and human-in-the-loop approval gates. Around this core sits a constellation of spikes—proof-of-concept modules like HUB-003 (a journey manifest compiler), SHARED-001 (multi-region residency), and HUB-002 (MCP server integration)—that explore new capabilities before they graduate into the platform. A shared event library publishes lifecycle events to Kafka, and Alembic migrations with JSON seed files manage the multi-tenant database schema and agent registry.

Most modules live in isolation—109 components with only nine import edges between them—because they wire together at runtime through dependency injection, HTTP calls, or Temporal workflows rather than static Python imports. The configuration module is the one focal point, feeding tenant settings, model allow-lists, and regional routing rules to the API, the LiteLLM gateway, and the various spikes. Developer tooling includes Bruno API collections, Docker Compose stacks, and Kubernetes manifests for local and production deployment.

The pages below zoom into specific cross-sections: the dependency graph and its sparse shape, the bounded contexts that emerged from the code, the routes and capabilities surfaced by the API, and the infrastructure that ties it all together.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith of independently-deployable services surrounded by a large exploratory spike portfolio — the two production services (`reinvention_ai_integration_hub` API and `execution_service` Temporal orchestrator) communicate over HTTP/Temporal rather than in-process, while `spikes/*` and infrastructure modules (k8s, migrations, event-library) form loosely-coupled satellites; shape is best described as a service-oriented platform with a spike/prototype sandbox |
| Primary domain | Multi-tenant AI agent orchestration and workflow (journey) automation platform — LLM chat completions, agentic tool use via MCP, agent-to-agent delegation, and durable human-in-the-loop workflow execution |
| Modules | 110 |
| Parsed files | 584 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 109 |
| Business capabilities | 110 |

## Dive deeper

- [System context](system-context.md) — what's inside the boundary, what's outside, who talks to it.
- [Components](components.md) — major components, their responsibilities, and the fan-in / fan-out leaders.
- [Architecture](architecture.md) — architectural style, key patterns, layering, and the system diagram.
- [Data flows](data-flows.md) — how requests flow through the system end-to-end for the busiest routes.
- [Integration](integration.md) — external systems this service talks to (DBs, caches, queues, third-party APIs).
- [Deployment](deployment.md) — services, container images, background workers, scaling notes.


---

**Related surfaces.** [Overview](../overview/index.md) · [Codebase Guide](../guide/index.md) · [API Reference](../reference/index.md) · [Operations](../operations/index.md)
