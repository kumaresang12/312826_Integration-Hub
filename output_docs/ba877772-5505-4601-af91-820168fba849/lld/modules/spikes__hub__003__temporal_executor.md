# Module — `spikes/HUB-003/temporal_executor` (LLD)

The `spikes/HUB-003/temporal_executor` module furnishes a complete Temporal-based execution runtime for compiled journey manifests, orchestrating durable workflows with human-in-the-loop gates and tool invocations. It exposes a public surface of nine symbols—`JourneyWorkflow` at the core, three activity functions (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`), client and worker bootstrap facilities (`JourneyExecutor`, `run_journey_from_file`, `start_worker`), shared configuration via `TemporalConfig`, and a CLI entrypoint (`main`). The workflow steps through a manifest's nodes, dispatching activities to run tools, gate on human approval, and recover from errors, while respecting loops and conditional edges in the graph.

With zero fan-in and zero fan-out, the module is topologically isolated—a self-contained spike that references the sibling `compiler` package only in `example_usage.py` and otherwise depends solely on the external `temporalio` SDK. This isolation means downstream modules do not yet consume its orchestration capabilities; it demonstrates feasibility rather than serving as a composition root. The lack of dependents also leaves the public surface untested by real graph pressure, so symbols like `JourneyExecutor` and `run_journey_from_file` may shift when integrated into a broader system.

For the list of implementation files—`workflows.py`, `activities.py`, `client.py`, `run_executor.py`, `config.py`, and supporting documentation—consult the **Codebase Guide** entry for `spikes/HUB-003/temporal_executor`.

_Domain hint: `Workflow orchestration / durable execution for agentic 'journey' automations with human-in-the-loop steps`_

## Responsibility

Provides a Temporal-based execution runtime for compiled journey manifests, spanning workflow orchestration, activity implementations, client/worker bootstrap, configuration, and CLI entrypoints. `workflows.py` defines the `JourneyWorkflow` that steps through a manifest, dispatching to activities in `activities.py` (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) to run tools, gate on human-in-the-loop approvals, and handle errors, while supporting loops and conditional edges. `client.py` and `run_executor.py` expose ways to start a worker or launch a workflow from a compiled journey file, with `TemporalConfig` centralizing connection settings. The module is isolated (no graph fan-in/out) — it's a self-contained spike demonstrating how manifests produced by the sibling `compiler` package (used only in `example_usage.py`) can be executed on Temporal.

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
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`
- `JourneyExecutor`
- `run_journey_from_file`
- `start_worker`
- `TemporalConfig`
- `main`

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__temporal_executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
