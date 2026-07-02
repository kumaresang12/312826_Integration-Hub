# code-analyser-repo-7wur7mhr — High-Level Design

The Reinvention AI Integration Hub solves a coordination problem: enterprises want AI agents to automate multi-step business processes—market research, IT ticket triage, customer onboarding—but those processes span siloed systems (Salesforce, ServiceNow, Zendesk) and demand guardrails like human approval gates and audit trails. This platform gives product and engineering teams a place to define, execute, and observe those processes as durable "journeys" that survive failures and track every decision.

Under the hood, the hub runs two FastAPI services. The integration hub service handles chat completions (routing prompts to OpenAI, Anthropic, or a dozen other LLM providers), maintains an agent registry so teams can publish and discover specialized agents, and manages tenant configuration and model evaluation. The execution service takes a journey definition, breaks it into steps, matches each step to the right agent or tool using the Model Context Protocol, and orchestrates the run on Temporal—a workflow engine that retries failed steps, pauses for human input, and streams live progress over server-sent events. A shared LiteLLM proxy sits in front of all model calls, enforcing rate limits and caching. Kafka publishes lifecycle events (journey started, step completed) so dashboards and compliance systems stay in sync.

Authentication flows through Keycloak with OAuth token exchange; tenant data lives in Postgres partitions that respect geographic residency rules. The codebase also includes half a dozen spike prototypes—self-contained experiments in `spikes/HUB-001` through `HUB-006`—that explored Temporal multi-tenancy patterns, MCP server integrations, and Kafka event backbones before they landed in production modules. Alembic migrations script the database, Kubernetes manifests and Helm charts package the services, and a thin event-publishing library in `event-library` keeps observability wiring consistent.

The pages below unpack the architecture in layers: modules and their responsibilities, API routes and contracts, key data flows (chat completion, journey execution, agent matching), and cross-cutting concerns like multi-region routing and event streaming.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with spike/prototype sidecars — a Temporal-backed workflow orchestration platform composed of two FastAPI services (integration hub + execution service) plus a large collection of isolated exploratory spikes; the near-empty dependency graph (edges only through shared `config` and `tests`) reflects loose runtime composition rather than tight static coupling |
| Primary domain | Multi-tenant AI/LLM agent orchestration and enterprise workflow (‘journey’) execution |
| Modules | 110 |
| Parsed files | 585 |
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
