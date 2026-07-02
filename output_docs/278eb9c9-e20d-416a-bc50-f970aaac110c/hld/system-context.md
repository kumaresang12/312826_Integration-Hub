# code-analyser-repo-hqyadf9e — System Context

The Integration Hub defines its boundary through two FastAPI entry points—`start_server.py` hosting the main Hub API and `start_execution_service.py` exposing Temporal-backed journey execution—that collectively surface 66 routes and delegate LLM traffic to an embedded LiteLLM proxy while maintaining no direct in-process bindings to external agents or MCP servers. The static import graph (109 nodes, 9 edges, acyclic) reveals deliberate decoupling: `reinvention_ai_integration_hub.core` orchestrator, `execution_service` workflows, and `event-library` Kafka publisher sit as import-isolated pillars, communicating at runtime through REST, CloudEvents, and Temporal signals rather than compile-time dependencies. The only visible fan-in is `config` (in-degree 6), pulled by the multi-region residency enforcement layer, the auth shim (HUB-006), and the LiteLLM test suite, establishing it as the composition root for environment-driven tenant routing and credential injection.

This topology pushes integration risk to runtime configuration and discovery: agents register via HTTP, MCP servers connect through ephemeral stdio or SSE transports, and Temporal schedules workflows against an external cluster whose endpoint lives in `config`. The `spikes/*` tree—Temporal multi-tenancy, secure connector gateways, journey manifest DSL—indicates active exploration of patterns not yet hardened into `src/`, so production surface and experimental surface coexist in the same repository. Concrete service names, agent registry schemas, Kafka topic structure, and control-plane telemetry contracts live in **Reference → Codebase Guide → Entry Points** and **Configuration → Environment Variables**.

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
