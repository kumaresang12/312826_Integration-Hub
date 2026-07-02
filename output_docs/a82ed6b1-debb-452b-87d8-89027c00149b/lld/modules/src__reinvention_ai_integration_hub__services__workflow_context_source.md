# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source` (LLD)

The `src/reinvention_ai_integration_hub/services/workflow_context_source` module provides an abstraction for fetching workflow execution context—status, steps completed, total steps—to support Workflow Ask Mode. It exposes three key symbols: the abstract `WorkflowContextSource` base class, a concrete `TemporalWorkflowContextSource` that queries journey context via `services.execution_service_client`, and a `get_workflow_context_source` factory that selects an implementation by source type. The module is structured around base-and-factory composition, with `base.py`, `temporal_source.py`, and `factory.py` cleanly separating interface, implementation, and construction.

Despite its well-defined public surface, the substrate reports zero fan-in and zero fan-out, indicating that the dependency graph does not yet resolve any consumers of this module. This isolation suggests either that call sites are not yet indexed or that the module has been introduced ahead of full integration. The module does declare `services.execution_service_client` as a collaborator, confirming that `TemporalWorkflowContextSource` depends on an external client to retrieve Temporal workflow state.

For a detailed file breakdown—including `__init__.py`, `base.py`, `factory.py`, and `temporal_source.py`—consult the Codebase Guide entry for `services/workflow_context_source`, which enumerates all four files and their individual purposes.

_Domain hint: `Workflow orchestration / AI workflow context retrieval (Ask Mode support)`_

## Responsibility

Defines an abstraction for fetching workflow execution context (status, steps completed, total steps, etc.) to support Workflow Ask Mode. Exposes an abstract `WorkflowContextSource` base class, a concrete `TemporalWorkflowContextSource` that pulls journey context from an execution service client, and a `get_workflow_context_source` factory that selects an implementation by source type. The module is currently isolated in the dependency graph (no listed fan-in/fan-out), so its consumers are not resolved through the graph.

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
- `TemporalWorkflowContextSource`
- `get_workflow_context_source`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the public interface module for the workflow context source functionality. It… | `base`, `factory` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | This file defines the abstract base class WorkflowContextSource, which establishes the interface… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module that provides a function to instantiate WorkflowContextSource implementations base… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-backed implementation of WorkflowContextSource that retrieves workflow contex… | `TemporalWorkflowContextSource` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
