# Module — `spikes/HUB-003/temporal_executor`

_Domain hint: `Workflow orchestration / journey execution engine (HITL-capable)`_

## Responsibility

Provides a Temporal-based execution runtime for compiled journey manifests, orchestrating multi-step workflows including task execution, human-in-the-loop (HITL) approvals, loops, and conditional branching. The module wraps the Temporal SDK to define workflows (`JourneyWorkflow`), activities (tool execution, approval waits, error handling), configuration, and a client/worker entry point. It also ships CLI runners and example scripts for starting workers and executing journeys from files. This is a standalone spike module (no fan-in/fan-out) intended as a proof-of-concept for HUB-003, consuming compiled manifests produced by a sibling `compiler` package.

## Public surface

- `JourneyWorkflow`
- `JourneyExecutor`
- `run_journey_from_file`
- `start_worker`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `TemporalConfig`
- `main`

## Collaborators

- `temporalio`
- `compiler`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md` | Documentation file explaining the process for manually approving human-in-the-loop (HITL) workflo… | — |
| `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md` | Provides operational documentation for starting and executing journey workflows using Temporal, c… | — |
| `spikes/HUB-003/temporal_executor/README.md` | This README documents the Temporal executor module, which is responsible for executing compiled j… | — |
| `spikes/HUB-003/temporal_executor/activities.py` | Provides Temporal workflow activities for executing tools, handling human approval workflows, and… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-003/temporal_executor/client.py` | Provides a client interface for executing compiled journey manifests as Temporal workflows. Manag… | `JourneyExecutor`, `run_journey_from_file`, `start_worker` |
| `spikes/HUB-003/temporal_executor/config.py` | Provides configuration management for Temporal connection settings. Defines a dataclass that enca… | `TemporalConfig` |
| `spikes/HUB-003/temporal_executor/example_usage.py` | Serves as an example/demonstration of how to use the Temporal journey executor. It loads a journe… | `main` |
| `spikes/HUB-003/temporal_executor/requirements.txt` | Specifies Python package dependencies for the temporal executor project, including the Temporalio… | — |
| `spikes/HUB-003/temporal_executor/run_executor.py` | Provides a command-line interface for the Temporal executor, allowing users to either start a wor… | `main` |
| `spikes/HUB-003/temporal_executor/workflows.py` | Implements a Temporal workflow for executing compiled journey manifests, orchestrating step-by-st… | `JourneyWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
