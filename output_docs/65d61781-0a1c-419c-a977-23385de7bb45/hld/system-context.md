# code-analyser-repo-n6w6f6ti — System Context

The system boundary encloses two co-deployed FastAPI services—`src/reinvocation_ai_integration_hub` and `src/execution_service`—that together form a multi-tenant orchestration plane for LLM-mediated workflows. The Hub service owns the public surface: 66 FastAPI routes authenticate tenants via Keycloak JWT, proxy completion requests through an embedded LiteLLM instance (`services/litellm_service`), and match incoming intents to registered agents using plan-generation logic in `agent_matching` and `core`. The Execution service consumes those plans, compiling them into Temporal DAGs that invoke MCP tools, delegate to agents, or fall back to direct LLM calls, with optional human-in-the-loop gates managed by `executor/temporal`. No traditional API gateway or service mesh appears in the substrate; ingress terminates directly at the Hub's FastAPI application, and the two services share in-process Pydantic schemas, tenant/agent repositories, and a Control Team event layer rather than crossing network boundaries. Outside the system boundary sit Keycloak for tenant identity, a Temporal cluster for durable execution, enterprise SaaS connectors reached via MCP, and optionally a Kafka backbone prototyped in the SHARED-002 spike for async event propagation—though the dependency graph's extreme sparsity (9 edges across 109 modules) and reliance on dynamic dispatch (FastAPI DI, lazy imports) mean most integration seams are runtime contracts rather than compile-time imports.

Concrete route definitions, environment variable contracts (Keycloak endpoints, Temporal namespaces, LiteLLM proxy bind address), and the Helm chart that co-locates both services live in **Configuration** and **Operations**, while the agent-matching protocol and Temporal workflow signatures are detailed in the **Codebase Guide**.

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
