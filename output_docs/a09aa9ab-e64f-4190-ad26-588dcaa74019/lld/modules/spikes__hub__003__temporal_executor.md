# Module — `spikes/HUB-003/temporal_executor` (LLD)

The `spikes/HUB-003/temporal_executor` module is a standalone prototype that orchestrates multi-step journeys as durable Temporal workflows, delegating each step—tool execution, loop iteration, human approval—to dedicated activities. Its public surface of eight symbols centers on `JourneyWorkflow` (the recursive workflow definition), `JourneyExecutor` (the client for starting workflows and workers), and three activity functions (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) that encapsulate side effects and external blocking operations. `TemporalConfig` bundles connection parameters, while `run_journey_from_file` and `start_worker` serve as CLI entry points for launching workers or executing manifest JSON files.

The substrate shows zero fan-in and zero fan-out: this module is a leaf spike with no collaborators and no dependents. While example usage mentions a `compiler.compiler` module to produce manifests, the dependency graph confirms it remains decoupled—manifests are passed as serialized JSON at runtime rather than imported types. That isolation is typical of a spike codebase but means integration touch-points (manifest schema compatibility, error propagation to callers) live outside the module boundary. The ten files inside include three Markdown guides (`HOW_TO_APPROVE_HITL.md`, `HOW_TO_START_WORKFLOW.md`, `README.md`) that document the manual steps for signal-based human approval via Temporal's Web UI, a strong hint that the approval contract is not yet programmatic.

For file-level detail and responsibility breakdowns inside this module, see the **Codebase Guide** entry for `spikes/HUB-003/temporal_executor`.

_Domain hint: `Workflow orchestration / journey execution engine (HUB-003 spike) with human-in-the-loop support built on Temporal`_

## Responsibility

This module implements a Temporal-based workflow executor for running compiled journey manifests as distributed workflows. It provides a `JourneyWorkflow` that recursively processes journey steps (tasks, loops, human approvals) via Temporal activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`), a `JourneyExecutor` client for starting workflows and workers against a Temporal server, configuration management via `TemporalConfig`, and CLI entry points (`run_executor.py`, `example_usage.py`) for launching workers or executing journeys from JSON manifest files. It also documents human-in-the-loop (HITL) approval signaling via Temporal's Web UI/CLI. Although it references a `compiler.compiler` module in example usage to produce manifests, the graph shows it is isolated (a standalone spike prototype).

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 8 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyWorkflow`
- `JourneyExecutor`
- `run_journey_from_file`
- `start_worker`
- `TemporalConfig`
- `execute_tool_activity`
- `wait_for_human_approval_activity`
- `handle_step_error_activity`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md` | Provides step-by-step documentation for testing human-in-the-loop (HITL) workflows by sending app… | — |
| `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md` | This is a documentation file that explains how to start and execute journey workflows in Temporal… | — |
| `spikes/HUB-003/temporal_executor/README.md` | Documents the Temporal Executor module which executes compiled journey manifests using Temporal w… | — |
| `spikes/HUB-003/temporal_executor/activities.py` | This file defines Temporal activity functions for workflow execution, including tool execution si… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-003/temporal_executor/client.py` | Provides a client interface for executing compiled journey manifests through Temporal workflows.… | `JourneyExecutor`, `run_journey_from_file`, `start_worker` |
| `spikes/HUB-003/temporal_executor/config.py` | Provides configuration management for Temporal workflow execution, including connection settings… | `TemporalConfig` |
| `spikes/HUB-003/temporal_executor/example_usage.py` | Demonstrates example usage of the temporal executor system by compiling a journey manifest, execu… | `main` |
| `spikes/HUB-003/temporal_executor/requirements.txt` | Specifies the Python package dependencies required for the temporal_executor module, listing exte… | — |
| `spikes/HUB-003/temporal_executor/run_executor.py` | CLI entry point for the Temporal executor that provides two commands: 'worker' to start a Tempora… | `main` |
| `spikes/HUB-003/temporal_executor/workflows.py` | Implements a Temporal workflow that orchestrates journey execution by recursively processing step… | `JourneyWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__temporal_executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
