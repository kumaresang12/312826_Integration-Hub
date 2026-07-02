# Module — `spikes/HUB-001/backend/app/services` (LLD)

The `spikes/HUB-001/backend/app/services` module implements Temporal-based workflow orchestration for plan and journey execution, surfacing two workflow classes—`PlanExecutionWorkflow` and `JourneyWorkflow`—plus a suite of activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) and mock MCP clients (`ArtClient`, `GenWizardClient`) for simulating external integrations. Its responsibility centers on bridging the Temporal runtime with domain logic for multi-step plan sequences and journey task/approval/loop step types, while emitting observability events to Kafka via `emit_manifest_event` and the `manifest_event_emitter` module. The public surface of 17 exported symbols reflects a clear separation: workflows at the top, activities in the middle, and client adapters at the edges.

Fan-in and fan-out are both zero, signaling that this module is an isolated composition root within the HUB-001 spike—no other modules depend on it, and it depends only on stable collaborators outside the local application tree (`temporalio`, `kafka_producer`, `app.core.config`, `app.schemas.events`, `app.templates.plan_templates`). This isolation is intentional for spike work, but the absence of dependent modules means that the Temporal worker bootstrap and workflow registration live elsewhere (likely in a main or runner script not captured here). Readers navigating the orchestration logic should expect to find the activity implementations in `journey_activities.py` and the event emission adapter in `manifest_event_activities.py`, with the full file inventory and per-file purposes documented in the Codebase Guide entry for this module.

_Domain hint: `Workflow orchestration and execution (Temporal-based) for AI/agent journey and plan execution, with observability event streaming`_

## Responsibility

Provides the service layer for the HUB-001 backend spike, primarily implementing Temporal-based workflow orchestration for two distinct use cases: multi-step plan execution (via `PlanExecutionWorkflow` and related activities) and journey execution (via `JourneyWorkflow` handling task, human-approval, and loop step types). It includes Temporal client and worker infrastructure for connecting to the Temporal server, registering workflows/activities, and dispatching per-tenant task queues. Additionally, it provides mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for simulating external service integrations and a manifest event emitter that publishes observability events to Kafka (with logging fallback) via Temporal activity adapters. The module appears self-contained within this spike (isolated in the dependency graph).

## At a glance

| Dimension | Value |
|---|---|
| Files | 11 |
| Public surface | 17 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyWorkflow`
- `PlanExecutionWorkflow`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `emit_manifest_event`
- `StepExecutionActivity`
- `ToolActivity`
- `ConnectorActivity`
- `AggregateActivity`
- `ArtClient`
- `GenWizardClient`
- `SynOpsClient`
- `TemporalWorkflowClient`
- `TemporalWorker`
- `run_worker`
- `run_journey_worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/services/__init__.py` | This is an empty __init__.py file that marks the 'services' directory as a Python package, allowi… | — |
| `spikes/HUB-001/backend/app/services/journey_activities.py` | This file provides Temporal workflow activities for executing journey steps, including tool execu… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-001/backend/app/services/journey_workflow.py` | Implements a Temporal workflow for executing journey plans with multiple step types (task, human… | `JourneyWorkflow` |
| `spikes/HUB-001/backend/app/services/manifest_event_activities.py` | This file defines Temporal activity functions for emitting manifest events. It serves as an adapt… | `emit_manifest_event` |
| `spikes/HUB-001/backend/app/services/manifest_event_emitter.py` | This file provides a manifest event emission service that lazily initializes Kafka support and em… | `emit`, `_lazy_init_kafka`, `_create` |
| `spikes/HUB-001/backend/app/services/mcp_client.py` | Provides mock MCP (Model Context Protocol) client implementations for ART, GenWizard, and SynOps… | `ArtClient`, `GenWizardClient`, `SynOpsClient` |
| `spikes/HUB-001/backend/app/services/temporal_activities.py` | Defines Temporal activity classes for executing workflow steps, including generic step execution… | `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, … (+1) |
| `spikes/HUB-001/backend/app/services/temporal_client.py` | Provides a client wrapper for interacting with Temporal workflow orchestration, managing connecti… | `TemporalWorkflowClient` |
| `spikes/HUB-001/backend/app/services/temporal_worker.py` | Manages a Temporal worker service that connects to a Temporal server, registers workflows and act… | `TemporalWorker`, `run_worker` |
| `spikes/HUB-001/backend/app/services/temporal_worker_journey.py` | This file provides the entry point for starting a Temporal worker dedicated to journey execution.… | `run_journey_worker` |
| `spikes/HUB-001/backend/app/services/temporal_workflow.py` | Defines a Temporal workflow for executing multi-step plans by orchestrating step execution activi… | `PlanExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
