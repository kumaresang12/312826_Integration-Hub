# code-analyser-repo-gord7d8b — System Context

The Reinvention AI Integration Hub defines its system boundary around two deployable composition roots: `src/reinvention_ai_integration_hub` orchestrates the inbound 66 FastAPI routes (chat completions, journey APIs, agent matching, auth, and LiteLLM gateway), while `src/execution_service` runs Temporal workflows (`JourneyStoreWorkflow`, `JourneyExecutionWorkflow`, `PlanningWorkflow`) over per-tenant task queues to execute durable, multi-step agentic plans. The substrate dependency graph is strikingly sparse—109 nodes, 9 edges, acyclic—with only `config` (fan-in 6) and `tests` (fan-in 3) acting as shared hubs. This structural isolation signals a deliberate trade-off: almost every spike (HUB-001 through SHARED-002) and many application modules remain graph-disconnected, implying they integrate at runtime via composition, dynamic imports, or service boundaries rather than compile-time Python imports. The cost of this flexibility is that coupling and integration points are invisible to static analysis, pushing architectural enforcement to deployment manifests, Temporal worker registration, and Kustomize overlays.

Outside the boundary sit external actors inferred from the runtime: LLM providers behind the LiteLLM gateway, MCP tool servers (HUB-002), Kafka clusters for event publishing (`event-library`), and human-in-the-loop approval endpoints. Seed data and Alembic migrations define the per-tenant data partition model that gates every inbound request. The concrete integration surface lives in **Reference → Codebase Guide** (router/service modules), **Operations → Deployment** (Kubernetes/Compose manifests, Temporal cluster config), and **Configuration** (tenant JSON seeds, model/marketplace config schema).

## Actors

_No actor mapping detected (business-semantics agent did not run or no actors inferred)._

## External systems

_No external-system hints detected from environment configuration. The service may run entirely against in-process state, or external systems may be referenced through config shapes the heuristic did not match._

## Entry points

| Framework | Routes |
|---|---|
| `fastapi` | 66 |


---

**Related surfaces.** [Reference (every route)](../reference/index.md) · [Concepts (bounded contexts)](../concepts/index.md) · [Configuration](../configuration/index.md)
