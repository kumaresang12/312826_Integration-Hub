# Module — `spikes/HUB-001/backend/app/services` (LLD)

The `spikes/HUB-001/backend/app/services` module carries the service layer for a Temporal-based workflow orchestration hub, exposing two primary execution pathways: a legacy `PlanExecutionWorkflow` consuming ART, GenWizard, and SynOps mock clients, and a newer `JourneyWorkflow` that composes `execute_tool_activity`, `wait_for_human_approval_activity`, and `handle_step_error_activity` for multi-step journey automation. Its public surface includes eighteen symbols—notably `JourneyWorkflow`, `TemporalWorkflowClient`, `TemporalWorker`, and `emit_manifest_event`—yet the module registers zero fan-in and zero fan-out, indicating it is consumed via runtime entry points (worker processes, HTTP handlers, or CLI commands) rather than static Python imports captured by the dependency graph.

Collaborators are narrowly scoped: `app.templates.plan_templates` for plan definitions, `app.core.config` for service configuration, `app.schemas.events` for event schemas, `temporalio` for workflow primitives, and a dynamically loaded Kafka producer in `manifest_event_emitter.py` for lifecycle observability. The isolation in the dependency graph—no upstream or downstream modules—suggests this is either a self-contained spike or a composition root whose entry points lie outside static analysis reach. The module does expose `run_journey_worker` and `TemporalWorkflowClient`, hinting at a worker-bootstrap pattern, but without downstream consumers these remain runtime-wired rather than import-wired.

For the eleven files inside this module—including `journey_workflow.py`, `journey_activities.py`, and `mcp_client.py`—consult the Codebase Guide entry for `spikes/HUB-001/backend/app/services`, which enumerates each file's purpose and role in the orchestration flow.

_Domain hint: `Workflow orchestration and journey/plan execution platform (Temporal-based automation hub)`_

## Responsibility

Provides the service layer for the HUB-001 backend, primarily orchestrating Temporal-based workflow execution for two distinct flows: dynamic plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and legacy ART/GenWizard/SynOps activities) and multi-step journey execution (`JourneyWorkflow` with tool execution, human approval, and error-handling activities). It also exposes clients (`TemporalWorkflowClient`) and workers (`TemporalWorker`, `run_journey_worker`) for connecting to Temporal, mock MCP clients for external service simulation, and a Kafka-backed manifest event emitter (wrapped as a Temporal activity) for lifecycle observability. This module appears isolated in the dependency graph, suggesting it is either a self-contained spike or consumed via runtime entry points not captured by static imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 11 |
| Public surface | 18 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyWorkflow`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `emit_manifest_event`
- `emit`
- `ArtClient`
- `GenWizardClient`
- `SynOpsClient`
- `StepExecutionActivity`
- `ToolActivity`
- `ConnectorActivity`
- `AggregateActivity`
- `TemporalWorkflowClient`
- `TemporalWorker`
- `run_worker`
- `run_journey_worker`
- `PlanExecutionWorkflow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/services/__init__.py` | This is an initialization file for the services package in the backend application. It marks the… | — |
| `spikes/HUB-001/backend/app/services/journey_activities.py` | Provides Temporal activity implementations for journey orchestration, including tool execution, h… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-001/backend/app/services/journey_workflow.py` | Implements a Temporal workflow for orchestrating multi-step journeys with support for task execut… | `JourneyWorkflow` |
| `spikes/HUB-001/backend/app/services/manifest_event_activities.py` | Defines Temporal workflow activities for emitting manifest events. Provides an activity wrapper t… | `emit_manifest_event` |
| `spikes/HUB-001/backend/app/services/manifest_event_emitter.py` | This file provides a service for emitting manifest events to Kafka, with lazy initialization of K… | `emit` |
| `spikes/HUB-001/backend/app/services/mcp_client.py` | This file provides mock MCP (Model Context Protocol) client implementations for ART, GenWizard, a… | `ArtClient`, `GenWizardClient`, `SynOpsClient` |
| `spikes/HUB-001/backend/app/services/temporal_activities.py` | Defines Temporal activity classes for workflow orchestration, including step execution activities… | `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, … (+1) |
| `spikes/HUB-001/backend/app/services/temporal_client.py` | This file provides a client wrapper for interacting with Temporal workflow service, enabling conn… | `TemporalWorkflowClient` |
| `spikes/HUB-001/backend/app/services/temporal_worker.py` | Provides a TemporalWorker class that manages connections to Temporal server, registers workflows… | `TemporalWorker`, `run_worker` |
| `spikes/HUB-001/backend/app/services/temporal_worker_journey.py` | This file sets up and runs a Temporal worker specifically for journey-related workflows. It conne… | `run_journey_worker` |
| `spikes/HUB-001/backend/app/services/temporal_workflow.py` | Defines a Temporal workflow for executing dynamic plans by orchestrating sequential step executio… | `PlanExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
