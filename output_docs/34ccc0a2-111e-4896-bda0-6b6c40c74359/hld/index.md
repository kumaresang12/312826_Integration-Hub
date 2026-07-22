# code-analyser-repo-sg9xr26f — High-Level Design

The reinvention-ai-integration-hub is a multi-tenant platform that lets enterprises connect large language models, orchestrate multi-step workflows, and govern integrations with third-party systems like Salesforce, ServiceNow, and Zendesk. It solves the problem of safely routing AI requests across tenants, executing durable plans that may wait for human approval, and invoking tools—whether over the Model Context Protocol or agent-to-agent discovery—under strict security and compliance rules. Two FastAPI services handle the work: the main hub exposes chat completions and agent selection at `src/reinvention_ai_integration_hub`, while an execution service at `src/execution_service` runs journey workflows on Temporal, a database that persists workflow state so steps can resume after failures or approvals.

Under the hood, the hub routes model calls through a LiteLLM proxy, maintains an agent registry that matches user requests to the right assistant, and enforces tenant configuration and Keycloak authentication via Open Policy Agent rules. The execution service compiles journey manifests into directed graphs of steps, schedules per-tenant Temporal workers, and publishes lifecycle events to Kafka so external systems can track progress. A set of spike folders—`HUB-001` through `HUB-006` and `SHARED-001`/`SHARED-002`—capture proof-of-concept experiments: multi-region data residency, a security shim that validates connector responses for malicious payloads, and an MCP server that surfaces journeys as callable tools.

The codebase is organized as a modular monolith with 117 of 120 modules sitting in a single dependency layer; only a handful of edges link them, mostly converging on `config` and shared test utilities. Alembic migrations seed tenant data for development and UAT environments, Kubernetes overlays define production and sandbox deployments, and Bruno collections document the 66 HTTP routes that drive chat, evaluation, agent lookup, and journey orchestration.

The pages below unpack the architecture in detail: entity and capability maps, route inventories, dependency graphs, and deployment views. Start with the capabilities page to see what the platform can do, then explore the modules and routes to understand how each piece contributes.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with isolated spike sandboxes |
| Primary domain | Multi-tenant enterprise AI agent orchestration and workflow execution (LLM chat completions, Temporal-backed journey execution, MCP/A2A tool integration) |
| Modules | 117 |
| Parsed files | 624 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 114 |
| Business capabilities | 117 |

## Dive deeper

- [System context](system-context.md) — what's inside the boundary, what's outside, who talks to it.
- [Components](components.md) — major components, their responsibilities, and the fan-in / fan-out leaders.
- [Architecture](architecture.md) — architectural style, key patterns, layering, and the system diagram.
- [Data flows](data-flows.md) — how requests flow through the system end-to-end for the busiest routes.
- [Integration](integration.md) — external systems this service talks to (DBs, caches, queues, third-party APIs).
- [Deployment](deployment.md) — services, container images, background workers, scaling notes.


---

**Related surfaces.** [Overview](../overview/index.md) · [Codebase Guide](../guide/index.md) · [API Reference](../reference/index.md) · [Operations](../operations/index.md)
