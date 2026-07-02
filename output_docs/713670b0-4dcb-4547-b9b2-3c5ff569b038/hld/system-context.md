# code-analyser-repo-5_vr8tho — System Context

The Reinvention AI Integration Hub boundary encompasses two independently deployed FastAPI surfaces: the main orchestration API (`src/reinvention_ai_integration_hub`) exposing 66 REST routes for agent registry, chat, evaluation, and planning, and a parallel execution service API (`src/execution_service/routers`) mediating durable workflow state via Temporal. Inside the boundary sit the LiteLLM proxy bridge (`services/litellm_service`), tenant configuration persistence, Keycloak-based auth, Redis semantic cache, and the core orchestration engine (`core`) that infers skills and composes agent journeys from MCP tool calls and A2A invocations. The system's external integration points include the downstream Temporal cluster (driving `JourneyExecutionWorkflow` and `PlanningWorkflow` DAG execution), Keycloak IdP for multi-tenant tokens, and the Redis cache; explored but not yet in the production surface are a Kafka event backbone (event-library for CloudEvents), a connector gateway with OPA/PII policy, and MCP server endpoints exposed by spikes HUB-001–006 and SHARED-001/002. The dependency graph is intentionally flat—only `config` (fan-in 6) and `tests` (fan-in 3) act as shared roots—because each service package and spike self-contains its composition, trading reuse for deployment independence and avoiding layering violations that would couple the orchestration API to execution-service internals.

Concrete service URLs, route paths, Temporal task-queue naming conventions, and environment-variable wiring for LiteLLM/Keycloak/Redis endpoints are documented in **Configuration** and **Operations**; code organization and the spike catalog live in the **Codebase Guide**.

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
