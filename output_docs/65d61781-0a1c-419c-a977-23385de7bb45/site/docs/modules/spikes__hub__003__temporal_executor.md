# Module — `spikes/HUB-003/temporal_executor`

_Domain hint: `Workflow orchestration / durable execution for agentic 'journey' automations with human-in-the-loop steps`_

## Responsibility

Provides a Temporal-based execution runtime for compiled journey manifests, spanning workflow orchestration, activity implementations, client/worker bootstrap, configuration, and CLI entrypoints. `workflows.py` defines the `JourneyWorkflow` that steps through a manifest, dispatching to activities in `activities.py` (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) to run tools, gate on human-in-the-loop approvals, and handle errors, while supporting loops and conditional edges. `client.py` and `run_executor.py` expose ways to start a worker or launch a workflow from a compiled journey file, with `TemporalConfig` centralizing connection settings. The module is isolated (no graph fan-in/out) — it's a self-contained spike demonstrating how manifests produced by the sibling `compiler` package (used only in `example_usage.py`) can be executed on Temporal.

## Public surface

- `JourneyWorkflow`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `JourneyExecutor`
- `run_journey_from_file`
- `start_worker`
- `TemporalConfig`
- `main`

## Collaborators

- `compiler (referenced in example_usage.py for producing manifests)`
- `temporalio (external Temporal SDK)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md` | Documentation file explaining how to test and approve human-in-the-loop (HITL) workflows using Te… | — |
| `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md` | Documentation file that provides comprehensive instructions for starting and executing journey wo… | — |
| `spikes/HUB-003/temporal_executor/README.md` | This is a documentation file (README) that describes the Temporal Executor module. It provides gu… | — |
| `spikes/HUB-003/temporal_executor/activities.py` | This file defines Temporal activity functions for executing tools, handling human approval workfl… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-003/temporal_executor/client.py` | This file provides a client interface for executing journey workflows in Temporal, managing conne… | `JourneyExecutor`, `run_journey_from_file`, `start_worker` |
| `spikes/HUB-003/temporal_executor/config.py` | Provides configuration management for Temporal workflow execution, defining connection parameters… | `TemporalConfig` |
| `spikes/HUB-003/temporal_executor/example_usage.py` | This file demonstrates how to compile a journey manifest and execute it using the Temporal workfl… | `main` |
| `spikes/HUB-003/temporal_executor/requirements.txt` | This requirements file specifies the Python package dependencies needed for the temporal_executor… | — |
| `spikes/HUB-003/temporal_executor/run_executor.py` | Provides a CLI entrypoint for running Temporal workers or executing compiled journey workflows. I… | `main` |
| `spikes/HUB-003/temporal_executor/workflows.py` | This file defines the main Temporal workflow for executing compiled journey manifests. It orchest… | `JourneyWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
