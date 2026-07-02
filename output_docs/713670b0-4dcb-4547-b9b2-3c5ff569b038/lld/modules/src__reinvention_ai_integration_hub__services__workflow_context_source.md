# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source` (LLD)

The `src/reinvention_ai_integration_hub/services/workflow_context_source` module establishes an abstraction layer for retrieving workflow execution context in support of AI-assisted workflow querying (Ask Mode). Its public surface comprises three symbols: the abstract `WorkflowContextSource` base class, a `get_workflow_context_source` factory function, and the concrete `TemporalWorkflowContextSource` implementation. This design follows a pluggable source pattern, allowing the system to swap context retrieval strategies without disturbing downstream consumers. The module exhibits zero fan-in and zero fan-out, indicating it has not yet been integrated into the broader dependency graph—neither depended upon by other modules nor depending on them—though it does collaborate with `services.execution_service_client` at the file level for Temporal journey context fetching.

The abstraction encapsulates the complexity of fetching workflow state from external orchestration systems, with `temporal_source.py` providing the sole concrete implementation that queries Temporal via the execution service client. The factory in `factory.py` mediates instantiation, enabling future source types (database-backed, mock, or alternative orchestrators) to be introduced without API churn. The module's isolation—no dependent modules, no dependency modules—suggests it may be under development or intended as a leaf capability that higher-level workflow query handlers will soon consume. For architects evaluating integration points, this zero-coupling state simplifies initial adoption but requires explicit wiring at the composition root once Ask Mode features go live.

For a complete file inventory and per-file purpose statements, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/services/workflow_context_source`.

_Domain hint: `Workflow execution context retrieval for AI-assisted workflow querying (Ask Mode)`_

## Responsibility

Defines an abstraction layer for retrieving workflow execution context (for Workflow Ask Mode) via a pluggable source pattern. Exposes an abstract `WorkflowContextSource` base class, a factory to instantiate concrete implementations by source type, and a Temporal-backed implementation `TemporalWorkflowContextSource` that fetches journey context through the execution service client.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 3 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `WorkflowContextSource`
- `get_workflow_context_source`
- `TemporalWorkflowContextSource`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the public interface for the workflow_context_source service module, exposing… | `base`, `factory` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | Defines the abstract base class WorkflowContextSource, which provides an interface for fetching w… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module that provides a function to instantiate WorkflowContextSource implementations base… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-based implementation of WorkflowContextSource that retrieves workflow context… | `TemporalWorkflowContextSource` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
