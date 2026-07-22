# code-analyser-repo-sg9xr26f — System Context

The system boundary is defined by two discrete FastAPI entry points—`start_server.py` hosting 66 routes for the chat-completion and orchestration hub, and `start_execution_service.py` hosting the Temporal-backed durable workflow runtime. Inbound traffic hits the hub's tenant-scoped agents and evaluation endpoints; the hub authenticates via Keycloak/OPA, routes inference through `services/litellm_service`, matches requests to plans via `agent_matching`, then delegates long-running journeys to the execution service's `JourneyExecutionWorkflow` and `PlanningWorkflow` workers. Outbound, the execution service talks to Temporal Cloud for workflow state, Redis and MinIO for ephemeral auth tokens and verbose responses, and streams progress back over SSE. No external-system integrations are wired into the runtime proper—tool invocation surfaces are abstracted by MCP and A2A protocols inside `core.AgenticOrchestrator`, leaving concrete connector logic to the spike layer.

The substrate's near-flat dependency graph (117 modules at layer 0, only 9 edges) signals deliberate isolation rather than layered design. `config` sits as the most-depended-on module (fan-in 6), feeding test harnesses and the HUB-006 security shim, but no composition root emerges—`start_server.py` and `start_execution_service.py` each bootstrap their own object graphs. Five isolated spike directories (HUB-001 through HUB-004, HUB-006, SHARED-001/002) explore Temporal patterns, a journey-manifest compiler, Kafka event backbones, and multi-region residency without yet folding into the runtime boundary.

Concrete deployment artifacts—Kubernetes overlays, Alembic migrations with per-environment seed data, and Bruno/Postman collections—are detailed in **Operations** and **Configuration**. API contracts and the spike codebases live in **Reference → Codebase Guide**.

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
