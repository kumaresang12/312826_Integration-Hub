# Module — `spikes/HUB-001/backend/app/services`

_Domain hint: `Workflow orchestration and journey/plan execution platform (Temporal-based automation hub)`_

## Responsibility

Provides the service layer for the HUB-001 backend, primarily orchestrating Temporal-based workflow execution for two distinct flows: dynamic plan execution (`PlanExecutionWorkflow` with `StepExecutionActivity` and legacy ART/GenWizard/SynOps activities) and multi-step journey execution (`JourneyWorkflow` with tool execution, human approval, and error-handling activities). It also exposes clients (`TemporalWorkflowClient`) and workers (`TemporalWorker`, `run_journey_worker`) for connecting to Temporal, mock MCP clients for external service simulation, and a Kafka-backed manifest event emitter (wrapped as a Temporal activity) for lifecycle observability. This module appears isolated in the dependency graph, suggesting it is either a self-contained spike or consumed via runtime entry points not captured by static imports.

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

## Collaborators

- `app.templates.plan_templates`
- `app.core.config`
- `app.schemas.events`
- `temporalio`
- `kafka (dynamically loaded)`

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

See also: [Modules index](index.md) — every module in this run.
