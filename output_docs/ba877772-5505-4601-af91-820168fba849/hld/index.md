# code-analyser-repo-ndngakzq — High-Level Design

The Integration Hub is a multi-tenant platform that lets organizations orchestrate AI-powered workflows across language models, enterprise tools, and registered agents. It solves the problem of connecting scattered automation pieces—chat completions from providers like OpenAI, third-party SaaS connectors for Salesforce or ServiceNow, and custom agents that expose capabilities—into reliable, auditable journeys that can pause for human approval or retry failed steps. Two teams might use it: a service-desk manager building an ITSM remediation workflow that pulls incident data, asks an LLM to summarize the problem, then routes a ticket through the right approval chain; or a compliance officer ensuring that API calls to external systems respect data-residency rules and filter personally identifiable information before logging responses.

At its heart, the system is two cooperating FastAPI services. The first, `reinvention_ai_integration_hub`, handles authentication (Keycloak tokens), routes LLM requests through an embedded proxy that enforces per-tenant model allowlists and caches responses in Redis, and matches workflow steps to the best-fit agent by scoring their declared capabilities. The second, `execution_service`, compiles a plan into a directed graph of steps and runs it on Temporal, a workflow engine that guarantees each step completes exactly once even if a server restarts mid-execution. When a step needs to call an external tool, the executor dispatches it through the Model Context Protocol (MCP), a standardized interface for agent actions, or falls back to an LLM if no tool matches. Policy checks happen at the connector boundary: an Open Policy Agent layer verifies that the tenant is allowed to reach a given API, scans responses for sensitive data, and writes an audit trail.

The codebase also includes six numbered spike folders—prototypes that validated Temporal multi-tenancy, Kafka event streaming, and regional data-residency routing before those patterns moved into production. A shared event library, database migrations with per-environment seed data, and Kubernetes deployment manifests round out the repository. The dependency graph is intentionally flat (109 modules, 9 recorded edges) because most wiring happens at runtime through FastAPI's dependency injection and lazy imports required by Temporal's sandboxed workers.

Below you will find detailed breakdowns of the agent-matching logic, the durable execution model, the connector security layer, and the multi-region tenant-routing design. Each sub-page assumes you have read this overview and dives into schema definitions, sequence diagrams, and policy examples.

## System at a glance

| Dimension | Value |
|---|---|
| Architecture style | modular monolith with spike-driven R&D satellites — two cooperating FastAPI services (`reinvention_ai_integration_hub` and `execution_service`) composed via HTTP/Temporal rather than imports, surrounded by isolated prototype modules and shared infrastructure (config, tests, event-library) |
| Primary domain | Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases |
| Modules | 110 |
| Parsed files | 585 |
| HTTP routes | 66 |
| Domain entities | 139 |
| Background jobs | 0 |
| Deployment manifests | 0 |
| Bounded contexts | 110 |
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
