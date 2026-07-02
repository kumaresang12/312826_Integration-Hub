# code-analyser-repo-7wur7mhr — System Context

The Reinvention AI Integration Hub establishes its system boundary through two co-deployed FastAPI applications — `src/reinvention_ai_integration_hub` exposes chat completions, agent registry, and model evaluation endpoints, while `src/execution_service` handles journey lifecycle, streaming execution, and human-in-the-loop input — both running atop a Temporal-based durable execution substrate. The 66 documented route entry points serve tenant-isolated requests authenticated through Keycloak JWT flows, route LLM inference to a co-located LiteLLM proxy service (`services/litellm_service`), and orchestrate multi-step agentic workflows by dispatching against MCP tools, A2A agents, or arbitrary HTTP APIs. Observability events flow outbound to Kafka topics via the `event-library` abstraction, forming the primary integration surface for downstream analytics or audit pipelines, while tenant configuration, journey state, and execution logs persist to tenant-scoped database schemas mediated by the `repositories` and `tenantconfig` modules.

The graph topology is strikingly flat — only 9 inter-module edges across 109 modules — with `config` acting as the sole shared composition root (in-degree 6) and `tests` as the test harness spine (in-degree 3). This near-absence of layering creates tight module autonomy but raises the question of where cross-cutting concerns like auth token validation, tenant context injection, or retry policy are enforced. Six active spike directories (`spikes/HUB-00{1..6}`, `spikes/SHARED-00{1,2}`) explore Temporal multi-tenancy patterns, MCP server integration, manifest compilation, Kafka event backbones, connector gateway security, and multi-region data residency, signaling open design questions not yet folded into the production codebase.

Concrete FastAPI route definitions, service-to-service handoff contracts, and Temporal workflow signatures live in **Reference > API Surface**; deployment topology and Helm chart structure are documented under **Operations > Deployment**; tenant-scoped repository patterns and Alembic migration lineage appear in **Codebase Guide > Data Layer**.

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
