# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source` (LLD)

The `src/reinvention_ai_integration_hub/services/workflow_context_source` module encapsulates the responsibility of retrieving workflow execution context data for journeys, exposing an abstract `WorkflowContextSource` interface alongside a concrete `TemporalWorkflowContextSource` implementation and a factory function `get_workflow_context_source` for instantiating sources by type. With a fan-in and fan-out of zero, this module sits isolated in the dependency graph—no other modules import it directly. This isolation signals either a recent addition not yet wired into the call graph or consumption via dynamic lookup (configuration-driven instantiation, plugin registry, or string-based dispatch), which hides the dependency from static analysis and complicates onboarding.

The public surface is lean: the base class `WorkflowContextSource` in `base.py`, the Temporal adapter in `temporal_source.py`, and the factory in `factory.py`. The single collaborator, `services.execution_service_client`, is consumed by `TemporalWorkflowContextSource` to fetch context from the Temporal execution backend. This narrow coupling keeps the module focused, but the lack of visible dependents means readers must trace consumption through runtime configuration or reflection rather than following import chains. The absence of degraded files and the clean four-file structure suggest the module is well-formed internally, yet its graph position raises questions about integration strategy.

For a file-by-file breakdown of this module's implementation—including the abstract interface contract and factory dispatch logic—consult the **Codebase Guide** entry for `workflow_context_source`, which enumerates all four constituents and their individual purposes.

_Domain hint: `Workflow orchestration / journey execution context retrieval`_

## Responsibility

Defines an abstraction for retrieving workflow execution context data for journeys, along with a factory for instantiating concrete implementations by source type. Currently provides a Temporal-backed implementation (`TemporalWorkflowContextSource`) that fetches context via an execution service client. The module is isolated in the dependency graph, suggesting it is either newly introduced or consumed dynamically/via string-based lookups rather than direct imports.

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
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | Defines the abstract base class interface for workflow context sources, which are responsible for… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module that provides a function to instantiate WorkflowContextSource implementations base… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-based implementation of WorkflowContextSource that retrieves workflow context… | `TemporalWorkflowContextSource` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__workflow_context_source.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
