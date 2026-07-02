# Module — `spikes/HUB-001/backend/app/services`

_Domain hint: `Workflow orchestration and journey/plan execution for an automation hub integrating legacy enterprise services`_

## Responsibility

Provides the service layer for the HUB-001 backend, centered on Temporal-based workflow orchestration. It defines two main workflow families: plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and related activities) for running data pipeline steps, and journey execution (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) supporting task steps, human-in-the-loop approvals, loops, and conditional branching. It also supplies Temporal client/worker infrastructure (`TemporalWorkflowClient`, `TemporalWorker`, `run_worker`, `run_journey_worker`), a manifest event emission pipeline to Kafka (`manifest_event_emitter`, `emit_manifest_event`), and mock clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for integrating with legacy ART/GenWizard/SynOps services. Marked as isolated in the dependency graph, so no other modules in the provided graph currently import from or feed into it.

## Public surface

- `PlanExecutionWorkflow`
- `JourneyWorkflow`
- `StepExecutionActivity`
- `ToolActivity`
- `ConnectorActivity`
- `AggregateActivity`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `emit_manifest_event`
- `TemporalWorkflowClient`
- `TemporalWorker`
- `run_worker`
- `run_journey_worker`
- `ArtClient`
- `GenWizardClient`
- `SynOpsClient`

## Collaborators

- `app.templates.plan_templates`
- `app.core.config`
- `app.schemas.events`
- `temporalio`
- `kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/services/__init__.py` | This is an empty __init__.py file that marks the 'services' directory as a Python package, allowi… | — |
| `spikes/HUB-001/backend/app/services/journey_activities.py` | This file provides Temporal workflow activities for executing journey steps, including tool execu… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-001/backend/app/services/journey_workflow.py` | Defines a Temporal workflow for orchestrating journey execution with support for task steps, huma… | `JourneyWorkflow` |
| `spikes/HUB-001/backend/app/services/manifest_event_activities.py` | Defines Temporal workflow activities for emitting manifest events. Provides an activity wrapper a… | `emit_manifest_event` |
| `spikes/HUB-001/backend/app/services/manifest_event_emitter.py` | Provides a service for emitting manifest events to Kafka with lazy initialization support. Falls… | `emit`, `_lazy_init_kafka`, `_create` |
| `spikes/HUB-001/backend/app/services/mcp_client.py` | This file provides mock client implementations for three external services (ART, GenWizard, and S… | `ArtClient`, `GenWizardClient`, `SynOpsClient` |
| `spikes/HUB-001/backend/app/services/temporal_activities.py` | Defines Temporal workflow activities for executing data pipeline steps and integrating with legac… | `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, … (+1) |
| `spikes/HUB-001/backend/app/services/temporal_client.py` | Provides a client wrapper for interacting with Temporal workflow orchestration system, enabling c… | `TemporalWorkflowClient` |
| `spikes/HUB-001/backend/app/services/temporal_worker.py` | Provides a Temporal worker service that connects to a Temporal server and executes workflows and… | `TemporalWorker`, `run_worker` |
| `spikes/HUB-001/backend/app/services/temporal_worker_journey.py` | This file provides a Temporal worker service that connects to a Temporal server and executes jour… | `run_journey_worker` |
| `spikes/HUB-001/backend/app/services/temporal_workflow.py` | Implements a Temporal workflow for executing plans by processing steps sequentially with retry lo… | `PlanExecutionWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
