# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source`

_Domain hint: `Workflow execution context retrieval for AI-assisted workflow querying (Ask Mode)`_

## Responsibility

Defines an abstraction layer for retrieving workflow execution context (for Workflow Ask Mode) via a pluggable source pattern. Exposes an abstract `WorkflowContextSource` base class, a factory to instantiate concrete implementations by source type, and a Temporal-backed implementation `TemporalWorkflowContextSource` that fetches journey context through the execution service client.

## Public surface

- `WorkflowContextSource`
- `get_workflow_context_source`
- `TemporalWorkflowContextSource`

## Collaborators

- `services.execution_service_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the public interface for the workflow_context_source service module, exposing… | `base`, `factory` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | Defines the abstract base class WorkflowContextSource, which provides an interface for fetching w… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module that provides a function to instantiate WorkflowContextSource implementations base… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-based implementation of WorkflowContextSource that retrieves workflow context… | `TemporalWorkflowContextSource` |

---

See also: [Modules index](index.md) — every module in this run.
