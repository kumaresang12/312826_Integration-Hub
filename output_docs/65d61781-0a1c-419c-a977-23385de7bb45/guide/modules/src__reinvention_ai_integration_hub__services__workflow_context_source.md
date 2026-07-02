# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source`

_Domain hint: `Workflow orchestration / journey execution context retrieval`_

## Responsibility

Defines an abstraction for retrieving workflow execution context data for journeys, along with a factory for instantiating concrete implementations by source type. Currently provides a Temporal-backed implementation (`TemporalWorkflowContextSource`) that fetches context via an execution service client. The module is isolated in the dependency graph, suggesting it is either newly introduced or consumed dynamically/via string-based lookups rather than direct imports.

## Public surface

- `WorkflowContextSource`
- `get_workflow_context_source`
- `TemporalWorkflowContextSource`

## Collaborators

- `services.execution_service_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the package initializer for the workflow_context_source module, exposing the… | `base`, `factory` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | Defines the abstract base class interface for workflow context sources, which are responsible for… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module that provides a function to instantiate WorkflowContextSource implementations base… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-based implementation of WorkflowContextSource that retrieves workflow context… | `TemporalWorkflowContextSource` |

---

See also: [Modules index](index.md) — every module in this run.
