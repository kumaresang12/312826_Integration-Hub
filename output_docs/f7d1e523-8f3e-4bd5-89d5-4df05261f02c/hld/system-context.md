# code-analyser-repo-h966g2wo — System Context

The system boundary is defined by two FastAPI composition roots: `app.py` in `src/reinvention_ai_integration_hub` and its counterpart in `src/execution_service`, which together expose 66 HTTP routes for chat completions and workflow execution. Clients see an OpenAI-compatible surface at the integration hub, while the execution service runs Temporal-backed journeys with HITL gates and SSE streaming; both services share the `config` module (fan-in 6, consumed by spike submodules and the litellm test harness) as the system's sole cross-boundary configuration point. The static import graph captures only 9 edges across 109 nodes because most dependencies are runtime-wired or lazily imported to satisfy Temporal's sandbox constraints, making the codebase appear more decoupled in static analysis than it is at runtime.

The design accepts this static-versus-runtime split as a necessary trade-off: workflow isolation demands late binding, so traditional layering rules give way to convention-based composition enforced in the `app.py` roots. Spikes HUB-001 through HUB-006 and SHARED-001/002 occupy significant tree real estate as throw-away validation sandboxes for Temporal durability, MCP journey protocols, Kafka backbones, OPA/PII shims, and multi-region data residency; each spike informed the production modules but remains in-tree for reference. External integrations (LLMs, Temporal Cloud, event buses, identity providers) do not appear as first-class graph nodes because they are invoked through the `services/litellm_service` facade and environment-driven client factories, not statically imported modules.

Concrete entry points, route inventories, and environment-driven client bindings live in **Reference > Codebase Guide** and **Configuration**.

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
