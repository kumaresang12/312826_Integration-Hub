# Module — `spikes/HUB-001/backend/app/services` (LLD)

The `spikes/HUB-001/backend/app/services` module serves as the orchestration service layer, implementing Temporal-based workflow definitions and activities for two distinct execution paths: `PlanExecutionWorkflow` for data-pipeline step orchestration and `JourneyWorkflow` for human-in-the-loop automation journeys with conditional branching and approval gates. It exposes a public surface of twelve workflow and activity symbols—including `execute_tool_activity`, `wait_for_human_approval_activity`, and `handle_step_error_activity`—plus client infrastructure (`TemporalWorkflowClient`, `TemporalWorker`) and a Kafka-backed manifest event emitter (`emit_manifest_event`) that draws on `app.schemas.events` for event schema definitions. The module bridges to external legacy systems through mock client stubs (`ArtClient`, `GenWizardClient`, `SynOpsClient` in `mcp_client.py`) and depends on `temporalio` for workflow primitives and `kafka` for event streaming.

Despite its seventeen exported symbols, the module registers zero fan-in and zero fan-out in the dependency graph, marking it as currently isolated: no other analysed modules import from `app.services`, and it imports no peer modules within the spike codebase. This isolation suggests either that the spike's entry points (API routes, worker harnesses) live outside the scanned module set or that integration wiring remains incomplete. The collaborator list confirms outbound coupling to shared infrastructure (`app.core.config`, `app.templates.plan_templates`) but no reciprocal dependents.

For a file-level breakdown of the eleven Python sources—including `journey_workflow.py`, `manifest_event_emitter.py`, and the activity modules—consult the **Codebase Guide** entry for `spikes/HUB-001/backend/app/services`.

_Domain hint: `Workflow orchestration and journey/plan execution for an automation hub integrating legacy enterprise services`_

## Responsibility

Provides the service layer for the HUB-001 backend, centered on Temporal-based workflow orchestration. It defines two main workflow families: plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and related activities) for running data pipeline steps, and journey execution (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) supporting task steps, human-in-the-loop approvals, loops, and conditional branching. It also supplies Temporal client/worker infrastructure (`TemporalWorkflowClient`, `TemporalWorker`, `run_worker`, `run_journey_worker`), a manifest event emission pipeline to Kafka (`manifest_event_emitter`, `emit_manifest_event`), and mock clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for integrating with legacy ART/GenWizard/SynOps services. Marked as isolated in the dependency graph, so no other modules in the provided graph currently import from or feed into it.

## At a glance

| Dimension | Value |
|---|---|
| Files | 11 |
| Public surface | 17 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
