# Module — `spikes/HUB-001/backend/app/services`

_Domain hint: `Workflow orchestration and execution (Temporal-based) for AI/agent journey and plan execution, with observability event streaming`_

## Responsibility

Provides the service layer for the HUB-001 backend spike, primarily implementing Temporal-based workflow orchestration for two distinct use cases: multi-step plan execution (via `PlanExecutionWorkflow` and related activities) and journey execution (via `JourneyWorkflow` handling task, human-approval, and loop step types). It includes Temporal client and worker infrastructure for connecting to the Temporal server, registering workflows/activities, and dispatching per-tenant task queues. Additionally, it provides mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) for simulating external service integrations and a manifest event emitter that publishes observability events to Kafka (with logging fallback) via Temporal activity adapters. The module appears self-contained within this spike (isolated in the dependency graph).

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

## Collaborators

- `app.templates.plan_templates`
- `app.core.config`
- `app.schemas.events`
- `temporalio`
- `kafka_producer`
- `kafka_config`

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

See also: [Modules index](index.md) — every module in this run.
