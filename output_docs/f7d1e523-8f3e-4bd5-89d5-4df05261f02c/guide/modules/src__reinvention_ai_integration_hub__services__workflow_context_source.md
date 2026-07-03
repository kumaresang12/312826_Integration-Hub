# Module — `src/reinvention_ai_integration_hub/services/workflow_context_source`

_Domain hint: `Workflow execution context retrieval for AI integration / Workflow Ask Mode`_

## Responsibility

Defines a pluggable abstraction for fetching workflow execution context used in Workflow Ask Mode. It exposes an abstract `WorkflowContextSource` base class with a `get_workflow_context` contract, a registry-backed factory `get_workflow_context_source` that resolves source types to concrete implementations, and a `TemporalWorkflowContextSource` implementation that pulls context from a Temporal-backed execution service. The module currently supports the 'temporal' source type but is structured to allow additional workflow backends to be registered.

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
| `src/reinvention_ai_integration_hub/services/workflow_context_source/base.py` | This file defines the abstract base class WorkflowContextSource, which establishes the interface… | `WorkflowContextSource` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/factory.py` | This file provides a factory function for creating WorkflowContextSource instances based on a spe… | `get_workflow_context_source` |
| `src/reinvention_ai_integration_hub/services/workflow_context_source/temporal_source.py` | Implements a Temporal-specific workflow context source that retrieves workflow execution context… | `TemporalWorkflowContextSource` |

---

See also: [Modules index](index.md) — every module in this run.
