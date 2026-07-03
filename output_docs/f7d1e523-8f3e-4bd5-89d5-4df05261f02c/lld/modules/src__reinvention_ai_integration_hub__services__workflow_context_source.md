# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source` (LLD)

The `src/reinvention_ai_integration_hub/services/workflow_context_source` module defines a pluggable abstraction for retrieving workflow execution context in the AI integration hub's Workflow Ask Mode. It exposes three primary symbols: the abstract `WorkflowContextSource` base class, a registry-backed factory `get_workflow_context_source`, and the `TemporalWorkflowContextSource` concrete implementation that queries a Temporal-backed execution service. This design allows the system to support multiple workflow backends—currently only 'temporal' is registered—while maintaining a uniform interface for context retrieval across the application.

With zero fan-in, this module appears to be either newly introduced or consumed exclusively through dynamic resolution (the factory pattern obscures static import dependencies). It collaborates with `services.execution_service_client` to fetch live workflow state from Temporal, but has no other outbound module dependencies, keeping its side-effect surface narrow. The public surface is clean: one abstract contract, one factory function, and one concrete source, signaling a well-contained extension point for future workflow backends.

All four files are non-degraded, with `base.py` declaring the interface, `factory.py` implementing the registry, and `temporal_source.py` providing the Temporal adapter. For a detailed file-by-file breakdown, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/services/workflow_context_source`.

_Domain hint: `Workflow execution context retrieval for AI integration / Workflow Ask Mode`_

## Responsibility

Defines a pluggable abstraction for fetching workflow execution context used in Workflow Ask Mode. It exposes an abstract `WorkflowContextSource` base class with a `get_workflow_context` contract, a registry-backed factory `get_workflow_context_source` that resolves source types to concrete implementations, and a `TemporalWorkflowContextSource` implementation that pulls context from a Temporal-backed execution service. The module currently supports the 'temporal' source type but is structured to allow additional workflow backends to be registered.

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
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the package initializer for the workflow_context_source module, exposing the… | `base`, `factory` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | This file defines the abstract base class WorkflowContextSource, which establishes the interface… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | This file provides a factory function for creating WorkflowContextSource instances based on a spe… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Implements a Temporal-specific workflow context source that retrieves workflow execution context… | `TemporalWorkflowContextSource` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
