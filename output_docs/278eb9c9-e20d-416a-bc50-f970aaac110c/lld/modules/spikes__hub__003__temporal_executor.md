# Module — `spikes/HUB-003/temporal_executor` (LLD)

The `spikes/HUB-003/temporal_executor` module wraps the Temporal SDK to provide a proof-of-concept execution runtime for compiled journey manifests, orchestrating multi-step workflows that include tool execution, human-in-the-loop approval gates, loops, and conditional branching. It exposes a public surface of nine symbols—`JourneyWorkflow`, `JourneyExecutor`, `run_journey_from_file`, `start_worker`, three activity functions (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`), `TemporalConfig`, and a CLI `main` entry point—giving clients both programmatic and command-line access to workflow orchestration. The module declares two collaborators, `temporalio` and the sibling spike package `compiler`, the latter supplying the manifest schemas consumed by the workflow logic.

With zero fan-in and zero fan-out, this module stands isolated from the broader system; it is a leaf spike intended for evaluation rather than production integration. No other modules depend on it, and it depends on no internal modules beyond `compiler`, so its design can evolve freely without rippling through the codebase. The public surface is tightly scoped to workflow definition, activity registration, configuration (`config.py`), and client orchestration (`client.py`), while `activities.py` holds the side-effect implementations that Temporal workers invoke during execution. The module ships with operational documentation (`HOW_TO_START_WORKFLOW.md`, `HOW_TO_APPROVE_HITL.md`) and example scripts, signaling its status as a runnable demonstration rather than a library component.

For a complete file listing and per-file purpose statements, see the Codebase Guide entry for `spikes/HUB-003/temporal_executor`.

_Domain hint: `Workflow orchestration / journey execution engine (HITL-capable)`_

## Responsibility

Provides a Temporal-based execution runtime for compiled journey manifests, orchestrating multi-step workflows including task execution, human-in-the-loop (HITL) approvals, loops, and conditional branching. The module wraps the Temporal SDK to define workflows (`JourneyWorkflow`), activities (tool execution, approval waits, error handling), configuration, and a client/worker entry point. It also ships CLI runners and example scripts for starting workers and executing journeys from files. This is a standalone spike module (no fan-in/fan-out) intended as a proof-of-concept for HUB-003, consuming compiled manifests produced by a sibling `compiler` package.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 9 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__temporal_executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
