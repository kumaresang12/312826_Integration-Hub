# code-analyser-repo-xfdt854j — High-Level Design

**ReInvention AI Integration Hub** is a multi-tenant platform that helps enterprises automate complex workflows by orchestrating AI agents, third-party tools, and human approvals. If your organization needs to route customer support tickets through ServiceNow, summarize call transcripts with Claude, or schedule IT remediation tasks that wait for a manager's sign-off, this system plans the steps, matches them to the right agents or tools, and executes them reliably from start to finish.

Under the hood, two FastAPI services work together. The `reinvention_ai_integration_hub` service handles tenant authentication via Keycloak, routes chat completions through a multi-provider LLM proxy (supporting OpenAI, Anthropic, and others with per-tenant model allowlists), and uses a hybrid scoring engine to match workflow steps to registered agents or MCP tools. When a plan is ready, it hands off to the `execution_service`, which runs on Temporal—a durable workflow engine—to execute each step in order, retry failures, dispatch MCP tool calls, and pause for human-in-the-loop approvals when policy requires. Both services share a Postgres-backed agent registry, enforce multi-region data residency rules, and publish lifecycle events to Kafka so audit and analytics systems stay in sync.

The repository also contains six numbered prototype modules (HUB-001 through HUB-006, plus SHARED-001 and SHARED-002) that validate new patterns—Temporal multi-tenancy, secure connector gateways with OPA policy enforcement, and regional tenant routing—before they graduate into production code. A shared `event-library` handles Kafka serialization, Alembic migrations seed tenant and agent data per environment, and Helm charts deploy everything to Kubernetes.

The pages below unpack the architecture in layers: start with **Modules & Dependencies** for the static structure, then **Capabilities & Use Cases** for what the system can do, **APIs & Contracts** for integration points, and **Data & State** for how tenant and workflow state is stored and migrated.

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
