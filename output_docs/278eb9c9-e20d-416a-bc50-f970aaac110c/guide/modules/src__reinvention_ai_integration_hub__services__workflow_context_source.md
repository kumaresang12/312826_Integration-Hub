# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source`

_Domain hint: `Workflow execution context retrieval for AI-assisted workflow inspection (Workflow Ask Mode)`_

## Responsibility

Defines an abstraction for fetching workflow execution context (status, steps) used in Workflow Ask Mode, with a factory that selects a concrete implementation by source type string. Currently ships a Temporal-backed implementation that queries an execution service client to retrieve customer journey workflow context.

## Public surface

- `WorkflowContextSource`
- `get_workflow_context_source`
- `TemporalWorkflowContextSource`

## Collaborators

- `services.execution_service_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/workflow_context_source/__init__.py` | This file serves as the package initialization module for the workflow_context_source service. It… | — |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | This file defines the abstract base class interface for workflow context sources. It establishes… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | Factory module for creating WorkflowContextSource instances. It provides a factory function that… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Provides a Temporal-backed implementation of WorkflowContextSource that retrieves workflow contex… | `TemporalWorkflowContextSource` |

---

See also: [Modules index](index.md) — every module in this run.
