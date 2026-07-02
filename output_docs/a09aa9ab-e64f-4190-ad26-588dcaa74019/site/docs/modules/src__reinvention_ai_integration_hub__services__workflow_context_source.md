# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source`

_Domain hint: `Workflow orchestration / Temporal-based workflow execution context retrieval for AI integration`_

## Responsibility

Defines an abstraction layer for fetching workflow execution context data used in Workflow Ask Mode. It provides an abstract `WorkflowContextSource` interface, a factory function to instantiate concrete sources by string type, and a Temporal-backed implementation that adapts the execution service client to the interface. The module is currently isolated in the dependency graph, indicating it is either a standalone utility or not yet wired into consumers.

## Public surface

- `WorkflowContextSource`
- `get_workflow_context_source`
- `TemporalWorkflowContextSource`

## Collaborators

- `services.execution_service_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the package entry point for the workflow context source services module. It c… | — |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | Defines the abstract base class WorkflowContextSource that establishes the interface for fetching… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Provides a factory function to instantiate WorkflowContextSource implementations based on a speci… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a concrete implementation of WorkflowContextSource that retrieves workflow context data… | `TemporalWorkflowContextSource` |

---

See also: [Modules index](index.md) — every module in this run.
