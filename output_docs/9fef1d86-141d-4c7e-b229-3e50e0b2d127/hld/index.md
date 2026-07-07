# code-analyser-repo-afbcz2pr — High-Level Design

The Reinvention AI Integration Hub, also known as Journey Builder, is a multi-tenant platform that lets enterprise users interact with large language models—like GPT-4 or Claude—through a single, OpenAI-compatible API while also running complex, multi-step automation workflows called "journeys." A journey might start with a chat prompt from a user, call out to an AI model to generate a plan, invoke third-party tools via the Model Context Protocol (MCP), hand off subtasks to other specialized agents using an Agent-to-Agent protocol, pause for human approval, and stream progress updates in real time. The platform sits between your users and a constellation of AI providers, ITSM systems like ServiceNow, CRM connectors like Salesforce, and a growing marketplace of agents and tools.

Under the hood, the system is a modular monolith written in Python and FastAPI. Two entry-point scripts—`start_server.py` and `start_execution_service.py`—boot separate but cooperating HTTP services: the first exposes routes for chat completions, agent registry, and model evaluation (`/chat/completions`, `/agents`, `/models`), while the second exposes journey execution endpoints (`/journeys/execute`, `/stream`, `/planning`). Chat requests are proxied through LiteLLM, which load-balances across model providers; journey execution is orchestrated by Temporal, a durable workflow engine that checkpoints state, retries failures, and coordinates human-in-the-loop gates. Tenant configuration, agent metadata, and workflow state live in Postgres; lifecycle events flow into Kafka for downstream audit and observability. Authentication is handled by Keycloak, and the repository includes a handful of architectural spikes—time-boxed experiments labeled HUB-001 through HUB-006—exploring Temporal durability, MCP server prototypes, Kafka backbones, and multi-region data residency.

The pages that follow break down the data model, runtime architecture, key workflows, and infrastructure. If you want to understand how a chat prompt becomes a durable journey, start with the execution-service page; for tenant onboarding and agent provisioning, see the data-model page; for deployment and observability, consult the infrastructure section.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with embedded Temporal-based execution service and a constellation of isolated architectural spikes |
| Primary domain | Multi-tenant agentic AI orchestration / integration hub — LLM chat completions, journey (workflow) planning and durable execution, MCP tool and A2A agent invocation, with ITSM and marketplace agent integrations |
| Modules | 118 |
| Parsed files | 607 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 114 |
| Business capabilities | 118 |

## Dive deeper

- [System context](system-context.md) — what's inside the boundary, what's outside, who talks to it.
- [Components](components.md) — major components, their responsibilities, and the fan-in / fan-out leaders.
- [Architecture](architecture.md) — architectural style, key patterns, layering, and the system diagram.
- [Data flows](data-flows.md) — how requests flow through the system end-to-end for the busiest routes.
- [Integration](integration.md) — external systems this service talks to (DBs, caches, queues, third-party APIs).
- [Deployment](deployment.md) — services, container images, background workers, scaling notes.


---

**Related surfaces.** [Overview](../overview/index.md) · [Codebase Guide](../guide/index.md) · [API Reference](../reference/index.md) · [Operations](../operations/index.md)
