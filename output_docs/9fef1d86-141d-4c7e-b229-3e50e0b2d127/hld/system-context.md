# code-analyser-repo-afbcz2pr — System Context

The system boundary is drawn by two FastAPI entry points that expose 66 HTTP routes: `start_server.py` mounts the OpenAI-compatible chat completions API and agent registry endpoints, while `start_execution_service.py` exposes journey execution, streaming, and planning routes. Outside the boundary sit LLM providers fronted by a LiteLLM proxy, a Temporal cluster orchestrating durable workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`, `JourneyStoreWorkflow`), PostgreSQL storing tenant configuration and agent manifests via Alembic-managed schema, and MCP servers invoked through the connector/executor layer. The key integration surface is the Temporal task queue fan-out: the execution service enqueues per-tenant workflows, Temporal workers poll and execute them with SSE streaming and human-in-the-loop gates, and the planning orchestrator composes multi-step agentic flows that can recursively invoke Agent-to-Agent delegation.

The module graph reveals a design trade-off: only nine cross-module edges exist, with `config` (in-degree 6) and `tests` (in-degree 3) the sole shared dependencies, because production coupling lives *within* `src/reinvention_ai_integration_hub/core` and `src/execution_service/executor` as in-package imports invisible to top-level analysis. The eight spikes (`HUB-001` through `HUB-006`, `SHARED-001` and `SHARED-002`) are hermetic experiments for Temporal durability, MCP protocols, Kafka backbones, and multi-region data residency; their isolation confirms they remain outside the production composition root.

Concrete deployment artifacts—Kubernetes manifests with per-environment Kustomize overlays, Helm charts, Docker Compose stacks—live under `k8s/`. Runtime configuration, LiteLLM proxy topology, and Temporal connection strings are detailed in **Configuration**.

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
