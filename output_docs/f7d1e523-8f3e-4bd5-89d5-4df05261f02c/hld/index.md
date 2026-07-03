# code-analyser-repo-h966g2wo — High-Level Design

The Reinvention AI Integration Hub is a multi-tenant orchestration platform that lets users ask questions and trigger work through a chat interface, then runs the resulting plans as durable, multi-step journeys. Behind the scenes, the system matches incoming requests to the right AI agents, resolves tools using the Model Context Protocol, and hands off execution to Temporal workflows that can pause for human approval, call out to remote agents, and stream progress events back to the client. It surfaces an OpenAI-compatible chat completions API so existing tools can plug in without changes, while a separate execution service manages the long-running workflows that back each journey.

The runtime is split across two main services. `src/reinvention_ai_integration_hub` is the front door: it handles authentication via Keycloak, routes traffic through a LiteLLM gateway that supports multiple model providers, and decides which agent or workflow best fits the user's intent. `src/execution_service` takes over once a journey is selected, coordinating Temporal workers that execute each step, invoke MCP tools, and publish lifecycle events to Kafka. Both services share models, repositories, and helpers, and both lean on lazy imports to stay compatible with Temporal's sandboxed execution model. A handful of exploratory spikes (HUB-001, HUB-003, HUB-006, SHARED-001, and others) sit alongside the core code, each validating a piece of the design—Temporal durability, manifest compilation, security shims with policy enforcement, multi-region data residency—before it landed in the main hub.

Configuration lives in seed scripts and migration files under `database/migrations`, tenant setup is managed in `src/reinvention_ai_integration_hub/tenantconfig`, and deployment orchestration uses Docker Compose and Kubernetes manifests in `infrastructure`. The pages below walk through the service architecture, data flow, and each major subsystem in more detail.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with spike-driven R&D sandboxes (two runtime services — Integration Hub API and Execution Service — composed via lazy-loaded packages over shared Temporal, LiteLLM, Kafka, and Keycloak infrastructure) |
| Primary domain | Multi-tenant AI agent orchestration and workflow execution (chat completions, MCP tool invocation, agent-to-agent protocol, durable Temporal journeys with human-in-the-loop) |
| Modules | 111 |
| Parsed files | 585 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 107 |
| Business capabilities | 111 |

## Dive deeper

- [System context](system-context.md) — what's inside the boundary, what's outside, who talks to it.
- [Components](components.md) — major components, their responsibilities, and the fan-in / fan-out leaders.
- [Architecture](architecture.md) — architectural style, key patterns, layering, and the system diagram.
- [Data flows](data-flows.md) — how requests flow through the system end-to-end for the busiest routes.
- [Integration](integration.md) — external systems this service talks to (DBs, caches, queues, third-party APIs).
- [Deployment](deployment.md) — services, container images, background workers, scaling notes.


---

**Related surfaces.** [Overview](../overview/index.md) · [Codebase Guide](../guide/index.md) · [API Reference](../reference/index.md) · [Operations](../operations/index.md)
