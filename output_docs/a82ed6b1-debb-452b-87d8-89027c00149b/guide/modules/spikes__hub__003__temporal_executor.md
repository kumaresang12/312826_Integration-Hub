# Module — `spikes/HUB-003/temporal_executor`

_Domain hint: `workflow orchestration / journey execution engine (spike HUB-003)`_

## Responsibility

This module implements a Temporal-based workflow executor that runs compiled journey manifests as durable workflows. It defines the `JourneyWorkflow` orchestrator, activity implementations (tool execution, human-in-the-loop approval, error handling), a client/worker lifecycle wrapper, and a CLI entry point. It is a self-contained spike (isolated in the dependency graph) that consumes compiled manifests (referenced via `compiler.compiler` in the example script) and turns them into executable Temporal workflows supporting sequential steps, loops, conditional branches, and HITL approvals.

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

- `temporalio (Temporal SDK)`
- `compiler (journey manifest compiler, used by example_usage.py)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md` | Documentation file that provides step-by-step instructions for manually approving human-in-the-lo… | — |
| `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md` | Documentation file that provides step-by-step instructions for starting and executing journey wor… | — |
| `spikes/HUB-003/temporal_executor/README.md` | This README documents the Temporal executor module, explaining its architecture, installation ste… | — |
| `spikes/HUB-003/temporal_executor/activities.py` | Defines Temporal workflow activities for executing tools, handling human approval workflows, and… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-003/temporal_executor/client.py` | Provides a client interface for executing compiled journey manifests as Temporal workflows, inclu… | `JourneyExecutor`, `run_journey_from_file`, `start_worker` |
| `spikes/HUB-003/temporal_executor/config.py` | This file provides a configuration dataclass for Temporal workflow execution settings. It include… | `TemporalConfig` |
| `spikes/HUB-003/temporal_executor/example_usage.py` | Demonstrates end-to-end usage of the temporal executor system by compiling a journey manifest fro… | `main` |
| `spikes/HUB-003/temporal_executor/requirements.txt` | This requirements file specifies the Python package dependencies needed for the temporal_executor… | — |
| `spikes/HUB-003/temporal_executor/run_executor.py` | Provides a CLI entry point for the Temporal executor that can either start a Temporal worker or e… | `main` |
| `spikes/HUB-003/temporal_executor/workflows.py` | Defines a Temporal workflow for orchestrating journey manifests with support for task execution,… | `JourneyWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
