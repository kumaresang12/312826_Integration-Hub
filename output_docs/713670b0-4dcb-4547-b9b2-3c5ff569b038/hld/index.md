# code-analyser-repo-5_vr8tho — High-Level Design

The Reinvention AI Integration Hub is a multi-tenant orchestration platform that plans and executes AI agent "journeys" — workflows composed of LLM chat completions, Model Context Protocol tool calls, and agent-to-agent delegations — for enterprise automation and ITSM use cases. When a tenant submits a natural-language goal, the hub infers the required skills, matches them against a registry of agents and tools, generates a directed acyclic graph of steps, and hands off the plan to a durable execution engine. That engine, backed by Temporal, schedules the work across tenant-isolated task queues, streams progress events over server-sent events, and pauses for human-in-the-loop approvals when policies require it.

Under the hood, the platform is two independently deployable FastAPI services: `reinvention_ai_integration_hub` for chat, agent registry, and orchestration logic, and `execution_service` for long-running workflow execution. The integration hub routes LLM requests through a self-hosted LiteLLM proxy with Redis semantic caching, authenticates requests via Keycloak JWT tokens, and enforces tenant-specific policies — including PII redaction rules backed by Open Policy Agent — on every connector invocation. The execution service implements `JourneyExecutionWorkflow` and `PlanningWorkflow` in its `executor/temporal` layer, scheduling steps as Temporal activities and publishing lifecycle events to Kafka using a shared `event-library`. A constellation of spike prototypes explores adjacent concerns: HUB-003 and HUB-006 trial alternate Temporal topologies and MCP server patterns, SHARED-001 and SHARED-002 prototype multi-region data residency and cross-tenant memory stores, and a gated connector layer in one spike demonstrates Salesforce, ServiceNow, and Zendesk integrations with audit trails and compliance guardrails.

The pages below unpack the request flow through both services, the Temporal worker topology, the agent-matching and skill-inference pipeline, and the policy-enforcement architecture. Diagrams on the component and data-flow pages show how tenant configuration, the LiteLLM proxy, the execution service's DAG scheduler, and the Kafka event backbone fit together.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith of independently deployable FastAPI services (integration hub API + Temporal-backed execution service) alongside a large parallel collection of self-contained spike prototypes and shared infra libraries |
| Primary domain | Multi-tenant AI/LLM agent orchestration and workflow (journey) execution platform for enterprise automation (ITSM, integration hub) |
| Modules | 110 |
| Parsed files | 585 |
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
