# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source` (LLD)

The `src/reinvention_ai_integration_hub/services/workflow_context_source` module encapsulates the abstraction and factory machinery for retrieving workflow execution context during AI-assisted workflow inspection, specifically in Workflow Ask Mode. It exports three symbols: the `WorkflowContextSource` abstract base, a `get_workflow_context_source` factory function that selects implementations by source type string, and the `TemporalWorkflowContextSource` concrete class. This design allows the system to switch context providers without changing consumers, though currently only the Temporal implementation ships.

Fan-in and fan-out both register zero, indicating this module sits at the edge of the dependency graph with no modules directly importing its public surface and no internal dependencies on sibling modules. The single collaborator, `services.execution_service_client`, is invoked by `TemporalWorkflowContextSource` in `temporal_source.py` to query customer journey workflow status and steps. This coupling is appropriate for a leaf module whose sole responsibility is to adapt an external execution service into the application's workflow context model, keeping side-effect surface confined to one boundary.

All four files in the module are healthy. For a complete file listing and deeper context on each source file's purpose, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services/workflow_context_source`.

_Domain hint: `Workflow execution context retrieval for AI-assisted workflow inspection (Workflow Ask Mode)`_

## Responsibility

Defines an abstraction for fetching workflow execution context (status, steps) used in Workflow Ask Mode, with a factory that selects a concrete implementation by source type string. Currently ships a Temporal-backed implementation that queries an execution service client to retrieve customer journey workflow context.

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
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the package initialization module for the workflow_context_source service. It… | — |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | This file defines the abstract base class interface for workflow context sources. It establishes… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module for creating WorkflowContextSource instances. It provides a factory function that… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-backed implementation of WorkflowContextSource that retrieves workflow contex… | `TemporalWorkflowContextSource` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
