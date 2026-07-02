# code-analyser-repo-hqyadf9e — High-Level Design

**Reinvention AI Integration Hub** is an enterprise platform that connects users to large language models, discovers the right AI agent for a given task, and executes multi-step workflows—called *journeys*—with approval gates and human oversight. It solves the coordination problem that arises when a company wants to offer conversational AI, route requests to dozens of specialized agents (internal or third-party), and track the progress of long-running processes such as incident resolution or transformation projects. The system runs as two FastAPI services: an integration hub that handles chat completions and agent registry lookups, and an execution service that runs journeys on Temporal, a durable workflow engine.

Under the hood, the integration hub embeds a LiteLLM proxy so each tenant can be routed to different model providers with semantic caching and streaming responses. When a user's message arrives, an agentic orchestrator decides whether to answer immediately or match the request to a registered agent via a hybrid LLM-plus-skills ranker; agents can advertise themselves using the Agent-to-Agent (A2A) protocol or expose tools through the Model Context Protocol (MCP). If the chosen path is a journey, the hub compiles a manifest—a YAML or JSON blueprint describing steps, branches, and approval points—into an executable graph and hands it to the execution service, which streams progress events back over server-sent events (SSE) and accepts human-in-the-loop signals to pause, resume, or override decisions.

A separate `spikes/` tree contains self-contained proof-of-concept modules that test ideas like multi-region data residency (`SHARED-001`), secure connector gateways with policy enforcement (`HUB-006`), and Kafka-based telemetry pipelines. Those spikes share only the top-level `config` and `tests` packages, keeping experiments isolated while the main services remain a modular monolith with minimal import coupling.

The pages below walk through the agent registry and matching flow, journey orchestration mechanics, connector security and governance, multi-tenant infrastructure, and the event streaming backbone that feeds observability dashboards.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with a spike/prototype workspace — two FastAPI services (integration hub + execution service) composed of loosely-coupled feature packages, fronted by a LiteLLM proxy and backed by Temporal, with a parallel `spikes/*` tree of self-contained POCs (only `config` and `tests` shared across them) |
| Primary domain | Enterprise multi-tenant AI/agent orchestration platform — LLM chat completion, agent registry (A2A/MCP), and durable multi-phase 'journey' workflow execution with Human-in-the-Loop |
| Modules | 110 |
| Parsed files | 584 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 108 |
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
