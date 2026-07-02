# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source`

_Domain hint: `Workflow orchestration / AI workflow context retrieval (Ask Mode support)`_

## Responsibility

Defines an abstraction for fetching workflow execution context (status, steps completed, total steps, etc.) to support Workflow Ask Mode. Exposes an abstract `WorkflowContextSource` base class, a concrete `TemporalWorkflowContextSource` that pulls journey context from an execution service client, and a `get_workflow_context_source` factory that selects an implementation by source type. The module is currently isolated in the dependency graph (no listed fan-in/fan-out), so its consumers are not resolved through the graph.

## Public surface

- `WorkflowContextSource`
- `TemporalWorkflowContextSource`
- `get_workflow_context_source`

## Collaborators

- `services.execution_service_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the public interface module for the workflow context source functionality. It… | `base`, `factory` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | This file defines the abstract base class WorkflowContextSource, which establishes the interface… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module that provides a function to instantiate WorkflowContextSource implementations base… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-backed implementation of WorkflowContextSource that retrieves workflow contex… | `TemporalWorkflowContextSource` |

---

See also: [Modules index](index.md) — every module in this run.
