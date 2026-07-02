# code-analyser-repo-bkaeruvu — High-Level Design

The Reinvention AI Integration Hub is a multi-tenant platform that lets users interact with AI agents through a familiar chat interface and orchestrates multi-step workflows behind the scenes. When a user sends a message, the system matches their request to the right agent, plans a sequence of steps—calling external tools via the Model Context Protocol, handing off to other agents, or pausing for human approval—and executes that plan reliably even if servers restart. The platform exposes an OpenAI-compatible chat completions API and runs durable workflows on Temporal, a technology that checkpoints progress so long-running tasks can resume after interruptions.

Under the hood, the codebase is organized as two main services that share infrastructure. The Integration Hub API, built from modules under `src/reinvention_ai_integration_hub`, handles incoming chat requests, agent matching, and authentication through Keycloak. The Execution Service, under `src/execution_service`, runs the workflows themselves—orchestrating calls to LLM providers via LiteLLM, invoking MCP tools, streaming events over server-sent events, and managing human-in-the-loop approval gates. Both services lean on shared components for configuration, tenant routing, and repositories, but the dependency graph is deliberately sparse because many imports happen lazily at runtime to keep Temporal's workflow sandboxes happy.

A significant portion of the repository contains spike-driven experiments—folders labeled HUB-001 through HUB-006 and SHARED-001 through SHARED-002—where the team validated ideas like Kafka event streaming, multi-region data residency, security policy enforcement with Open Policy Agent, and manifest compilation for journey definitions. These sandboxes are self-contained proofs of concept that informed the production design without cluttering the main service code.

The pages below break down the architecture by theme: how requests flow from chat to journey execution, how agents and tools are discovered and invoked, how multi-tenancy and regional compliance work, and how the exploratory spikes fit into the bigger picture.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with spike-driven R&D sandboxes (two runtime services — Integration Hub API and Execution Service — composed via lazy-loaded packages over shared Temporal, LiteLLM, Kafka, and Keycloak infrastructure) |
| Primary domain | Multi-tenant AI agent orchestration and workflow execution (chat completions, MCP tool invocation, agent-to-agent protocol, durable Temporal journeys with human-in-the-loop) |
| Modules | 110 |
| Parsed files | 585 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 107 |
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
