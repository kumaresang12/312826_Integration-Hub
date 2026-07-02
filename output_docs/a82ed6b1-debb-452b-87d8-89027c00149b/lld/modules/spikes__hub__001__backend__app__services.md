# Module — `spikes/HUB-001/backend/app/services` (LLD)

The `spikes/HUB-001/backend/app/services` module serves as the orchestration engine for two workflow domains: plan execution pipelines and customer journey automation, both backed by Temporal's distributed workflow runtime. It exports a rich public surface of 18 symbols including `JourneyWorkflow` for journey orchestration, activity functions like `execute_tool_activity` and `wait_for_human_approval_activity` for step execution, and mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) simulating external service boundaries. The module depends on six collaborators—`app.templates.plan_templates` for pipeline templates, `app.schemas.events` for event contracts, `kafka.producers.manifest_producer` and `kafka.config` for event emission, `app.core.config` for runtime settings, and the `temporalio` SDK—yet shows zero fan-in and zero fan-out, confirming its status as an isolated spike prototype with no inbound callers or module-level dependents within the codebase.

This isolation smell indicates the module exists outside the main application's dependency graph, typical of a proof-of-concept exploring Temporal workflow patterns and Kafka event streaming without yet integrating into production code paths. The `manifest_event_emitter.py` implements lazy-loaded Kafka publishing with correlation ID tracking and logging fallback, while `journey_activities.py` and `journey_workflow.py` demonstrate activity composition for task execution, human approval gates, loops, and conditional routing steps. The lack of dependent modules suggests these workflows are invoked externally (likely via Temporal workers polling task queues) rather than through internal Python imports, reducing coupling but complicating discoverability for engineers unfamiliar with the Temporal dispatch model.

For a complete file listing and per-file purpose statements within this module, consult the **Codebase Guide** entry for `spikes/HUB-001/backend/app/services`.

_Domain hint: `Workflow orchestration and customer journey automation platform (Temporal-based execution engine with Kafka event streaming)`_

## Responsibility

Provides the service layer for the HUB-001 backend spike, implementing Temporal-based workflow orchestration for two distinct use cases: plan execution pipelines (via `PlanExecutionWorkflow` with step-by-step activities like initialize/load/transform/validate/save) and customer journey execution (via `JourneyWorkflow` supporting task, human approval, loop, and conditional routing steps). It also includes mock MCP clients (ART, GenWizard, SynOps) for simulating external service integrations, Temporal client/worker infrastructure for connecting to and processing tasks from a Temporal server, and a Kafka-backed manifest event emitter with lazy loading and logging fallback for distributed event tracking with correlation IDs. This module appears to be isolated in the dependency graph, suggesting it is a self-contained spike prototype.

## At a glance

| Dimension | Value |
|---|---|
| Files | 11 |
| Public surface | 18 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `JourneyWorkflow`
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
| `spikes/HUB-001/backend/app/services/__init__.py` | This is an empty package initialization file for the services module. It marks the services direc… | — |
| `spikes/HUB-001/backend/app/services/journey_activities.py` | This file provides Temporal workflow activities for executing journey steps, including tool execu… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-001/backend/app/services/journey_workflow.py` | Defines a Temporal workflow for orchestrating journey execution with support for task steps, huma… | `JourneyWorkflow` |
| `spikes/HUB-001/backend/app/services/manifest_event_activities.py` | Defines Temporal workflow activities for emitting manifest events. It provides an activity wrappe… | `emit_manifest_event` |
| `spikes/HUB-001/backend/app/services/manifest_event_emitter.py` | This file provides a service for emitting manifest events to Kafka with support for lazy initiali… | `emit` |
| `spikes/HUB-001/backend/app/services/mcp_client.py` | This file provides mock client implementations for three services (ArtClient, GenWizardClient, Sy… | `ArtClient`, `GenWizardClient`, `SynOpsClient` |
| `spikes/HUB-001/backend/app/services/temporal_activities.py` | Defines Temporal activities for orchestrating workflow execution, including step-by-step pipeline… | `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, … (+1) |
| `spikes/HUB-001/backend/app/services/temporal_client.py` | This file provides a client wrapper for interacting with Temporal workflow orchestration system.… | `TemporalWorkflowClient` |
| `spikes/HUB-001/backend/app/services/temporal_worker.py` | This file implements a Temporal worker service that connects to a Temporal server and processes w… | `TemporalWorker`, `run_worker` |
| `spikes/HUB-001/backend/app/services/temporal_worker_journey.py` | This file implements a Temporal worker specifically for executing journey workflows. It connects… | `run_journey_worker` |
| `spikes/HUB-001/backend/app/services/temporal_workflow.py` | This file defines a Temporal workflow for executing multi-step plans with activity orchestration,… | `PlanExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
