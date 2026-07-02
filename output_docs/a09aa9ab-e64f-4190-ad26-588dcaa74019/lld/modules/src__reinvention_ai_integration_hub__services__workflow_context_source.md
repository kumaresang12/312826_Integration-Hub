# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source` (LLD)

The `src/reinvention_ai_integration_hub/services/workflow_context_source` module establishes an abstraction layer for retrieving workflow execution context data required by Workflow Ask Mode, exporting three primary symbols: `WorkflowContextSource` (the abstract interface), `get_workflow_context_source` (a factory function keyed by string type), and `TemporalWorkflowContextSource` (a Temporal-backed adapter that delegates to `services.execution_service_client`). This design applies the Strategy pattern to decouple consumers from concrete context retrieval mechanisms, allowing runtime selection of sources without compile-time coupling. The factory implementation in `factory.py` currently maps string keys to concrete classes, providing a lightweight service locator that can accommodate future sources beyond Temporal.

Despite the clean public surface and single collaborator, the module exhibits zero fan-in and zero fan-out in the broader dependency graph, signaling that no other modules currently import its exports. This isolation suggests the context source abstraction is either awaiting integration into a consumer (likely an Ask Mode orchestrator or LLM prompt builder) or exists as preparatory infrastructure not yet wired into the runtime call graph. The absence of dependent modules means changes to the interface remain low-risk, though the lack of usage also raises questions about whether the abstraction aligns with eventual consumer needs.

For a complete file listing and per-file purpose statements within this module, consult the **Codebase Guide** entry for `services/workflow_context_source`, which enumerates all four implementation files including `base.py`, `factory.py`, and `temporal_source.py`.

_Domain hint: `Workflow orchestration / Temporal-based workflow execution context retrieval for AI integration`_

## Responsibility

Defines an abstraction layer for fetching workflow execution context data used in Workflow Ask Mode. It provides an abstract `WorkflowContextSource` interface, a factory function to instantiate concrete sources by string type, and a Temporal-backed implementation that adapts the execution service client to the interface. The module is currently isolated in the dependency graph, indicating it is either a standalone utility or not yet wired into consumers.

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
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the package entry point for the workflow context source services module. It c… | — |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | Defines the abstract base class WorkflowContextSource that establishes the interface for fetching… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Provides a factory function to instantiate WorkflowContextSource implementations based on a speci… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a concrete implementation of WorkflowContextSource that retrieves workflow context data… | `TemporalWorkflowContextSource` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
