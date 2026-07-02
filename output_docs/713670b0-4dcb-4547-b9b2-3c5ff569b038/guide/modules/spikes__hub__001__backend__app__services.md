# Module — `spikes/HUB-001/backend/app/services`

_Domain hint: `Workflow orchestration / journey execution platform (Temporal-based automation hub)`_

## Responsibility

Provides the service layer for the HUB-001 backend, implementing Temporal-based workflow orchestration for journey and plan execution. It defines two parallel workflow tracks: a journey track (`JourneyWorkflow` with `journey_activities` for tool execution, human approvals, and step error handling) and a plan track (`PlanExecutionWorkflow` with `temporal_activities` for pipeline step execution). It also supplies worker entry points (`TemporalWorker`, `run_journey_worker`) and a client (`TemporalWorkflowClient`) for launching workflows, a manifest event emission subsystem (`manifest_event_emitter`, `manifest_event_activities`) that publishes lifecycle events to Kafka with logging fallback, and mock MCP clients (`ArtClient`, `GenWizardClient`, `SynOpsClient`) used to simulate external tool/code-generation calls during workflow execution. The module is currently isolated in the dependency graph, suggesting it is a self-contained spike.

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
| `spikes/HUB-001/backend/app/services/__init__.py` | This is an empty __init__.py file that marks the services directory as a Python package, allowing… | — |
| `spikes/HUB-001/backend/app/services/journey_activities.py` | This file defines Temporal workflow activities for executing journey steps, including tool execut… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-001/backend/app/services/journey_workflow.py` | This file defines a Temporal workflow that orchestrates the execution of journeys by processing s… | `JourneyWorkflow` |
| `spikes/HUB-001/backend/app/services/manifest_event_activities.py` | This file defines Temporal activities for emitting manifest events. It serves as a bridge between… | `emit_manifest_event` |
| `spikes/HUB-001/backend/app/services/manifest_event_emitter.py` | This file provides a service for emitting manifest events to Kafka, with fallback to logging. It… | `emit` |
| `spikes/HUB-001/backend/app/services/mcp_client.py` | This file provides mock MCP (Model Context Protocol) client implementations for testing workflow… | `ArtClient`, `GenWizardClient`, `SynOpsClient` |
| `spikes/HUB-001/backend/app/services/temporal_activities.py` | This file implements Temporal activity classes for workflow execution, including a generic step e… | `StepExecutionActivity`, `ToolActivity`, `ConnectorActivity`, … (+1) |
| `spikes/HUB-001/backend/app/services/temporal_client.py` | Provides a client service for interacting with Temporal workflows, specifically for starting plan… | `TemporalWorkflowClient` |
| `spikes/HUB-001/backend/app/services/temporal_worker.py` | This file implements a Temporal worker service that connects to a Temporal server, registers work… | `TemporalWorker`, `run_worker` |
| `spikes/HUB-001/backend/app/services/temporal_worker_journey.py` | This file implements a Temporal worker service that connects to a Temporal server and runs worker… | `run_journey_worker` |
| `spikes/HUB-001/backend/app/services/temporal_workflow.py` | This file defines a Temporal workflow for executing dynamic plans by orchestrating sequential ste… | `PlanExecutionWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
