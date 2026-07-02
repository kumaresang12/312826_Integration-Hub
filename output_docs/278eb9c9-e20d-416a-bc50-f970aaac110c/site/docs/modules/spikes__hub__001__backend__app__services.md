# Module — `spikes/HUB-001/backend/app/services`

_Domain hint: `Workflow orchestration and customer journey automation (Temporal-driven plan/journey execution with MCP integration for AI-assisted code and workflow generation)`_

## Responsibility

This module provides the service layer for a Temporal-based workflow orchestration system, encompassing two parallel workflow tracks: a generic plan execution pipeline (`PlanExecutionWorkflow` with `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, `AggregateActivity`) and a customer journey orchestration pipeline (`JourneyWorkflow` with `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`). It includes Temporal client wrappers (`TemporalWorkflowClient`) and worker runners (`TemporalWorker`, `run_worker`, `run_journey_worker`) for lifecycle management, mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) simulating external AI/codegen services, and a manifest event emission subsystem (`emit`, `emit_manifest_event`) that publishes correlation-tracked events to Kafka with logging fallback. The module is currently isolated in the dependency graph (no fan-in/fan-out), suggesting it is a self-contained spike implementation.

## Public surface

- `JourneyWorkflow`
- `PlanExecutionWorkflow`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `emit_manifest_event`
- `emit`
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

## Collaborators

- `app.templates.plan_templates`
- `app.core.config`
- `app.schemas.events`
- `temporalio`
- `kafka_config`
- `kafka_producer`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/services/__init__.py` | This is an empty __init__.py file that designates the 'services' directory as a Python package, a… | — |
| `spikes/HUB-001/backend/app/services/journey_activities.py` | This file implements Temporal workflow activities for customer journey orchestration, including t… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-001/backend/app/services/journey_workflow.py` | Defines a Temporal workflow for executing multi-step journeys with support for task steps, human… | `JourneyWorkflow` |
| `spikes/HUB-001/backend/app/services/manifest_event_activities.py` | This file defines Temporal activity functions for emitting manifest events. It provides an activi… | `emit_manifest_event` |
| `spikes/HUB-001/backend/app/services/manifest_event_emitter.py` | This file is responsible for emitting manifest events to a Kafka topic (if available) or logging… | `emit` |
| `spikes/HUB-001/backend/app/services/mcp_client.py` | Provides mock MCP (Model Context Protocol) client implementations for ART, GenWizard, and SynOps… | `ArtClient`, `GenWizardClient`, `SynOpsClient` |
| `spikes/HUB-001/backend/app/services/temporal_activities.py` | Defines Temporal activity classes for workflow orchestration, including step execution routing, l… | `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, … (+1) |
| `spikes/HUB-001/backend/app/services/temporal_client.py` | This file provides a client wrapper for interacting with Temporal workflows. It handles connectin… | `TemporalWorkflowClient` |
| `spikes/HUB-001/backend/app/services/temporal_worker.py` | This file defines a Temporal worker service that manages workflow and activity execution for tena… | `TemporalWorker`, `run_worker` |
| `spikes/HUB-001/backend/app/services/temporal_worker_journey.py` | This file implements and runs a Temporal worker process that executes journey workflows and activ… | `run_journey_worker` |
| `spikes/HUB-001/backend/app/services/temporal_workflow.py` | This file defines a Temporal workflow for executing dynamic multi-step plans. It orchestrates seq… | `PlanExecutionWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
