# Module — `spikes/HUB-003/temporal_executor` (LLD)

The `spikes/HUB-003/temporal_executor` module implements a proof-of-concept agentic workflow engine that transforms compiled journey manifests into executable Temporal workflows. Its public surface centers on `JourneyWorkflow` — the orchestration entry point — alongside activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`) that handle step-level execution, human-in-the-loop approvals, and error routing. A `JourneyExecutor` client and `run_journey_from_file` CLI offer submission and worker management, with `TemporalConfig` resolving environment-based connection parameters.

This module carries zero fan-in and zero fan-out; it depends only on the external `temporalio` SDK and the sibling `compiler.compiler` module to consume journey manifests, but no other module in the codebase calls into it. The isolation is deliberate — as a HUB-003 spike, it explores Temporal-based journey execution without entangling production paths. The collaborator set remains minimal: `temporalio` for workflow primitives and `compiler.compiler` for the manifest schema. The absence of downstream dependents means changes here cannot ripple into the rest of the system, preserving the exploratory boundary.

For a complete file inventory and implementation details — including `activities.py`, `client.py`, `config.py`, and the `HOW_TO_APPROVE_HITL.md` and `HOW_TO_START_WORKFLOW.md` guides — consult the **Codebase Guide** entry for `spikes/HUB-003/temporal_executor`.

_Domain hint: `Workflow orchestration / journey execution runtime (agentic workflow engine spike)`_

## Responsibility

Provides a Temporal-based execution engine for compiled journey manifests, converting them into runnable Temporal workflows. It exposes a `JourneyWorkflow` that orchestrates step execution — including task/tool invocation, human-in-the-loop approvals, branching, and looping — backed by activities like `execute_tool_activity`, `wait_for_human_approval_activity`, and `handle_step_error_activity`. A `JourneyExecutor` client plus a CLI (`run_executor.py`) handle worker startup, workflow submission, and lifecycle management, with configuration loaded via `TemporalConfig` from environment variables. This module is an isolated spike (HUB-003) with no fan-in or fan-out in the graph; it stands alone as a proof-of-concept for executing journey manifests on Temporal.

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
| `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md` | Documentation file that explains how to manually approve human-in-the-loop (HITL) workflows using… | — |
| `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md` | This is a documentation file that provides step-by-step instructions for starting and executing j… | — |
| `spikes/HUB-003/temporal_executor/README.md` | Provides comprehensive documentation for the Temporal Executor module. Describes the architecture… | — |
| `spikes/HUB-003/temporal_executor/activities.py` | Defines Temporal activity functions for executing tools, waiting for human approval, and handling… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-003/temporal_executor/client.py` | Provides a client interface for executing compiled journey manifests as Temporal workflows, inclu… | `JourneyExecutor`, `run_journey_from_file`, `start_worker` |
| `spikes/HUB-003/temporal_executor/config.py` | This file defines configuration management for Temporal workflow execution, providing a dataclass… | `TemporalConfig` |
| `spikes/HUB-003/temporal_executor/example_usage.py` | This file demonstrates example usage of the temporal executor by compiling a journey manifest fro… | `main` |
| `spikes/HUB-003/temporal_executor/requirements.txt` | Declares Python package dependencies required for the temporal_executor module, specifically the… | — |
| `spikes/HUB-003/temporal_executor/run_executor.py` | Provides a CLI entrypoint for the temporal_executor package that allows users to either start a T… | `main` |
| `spikes/HUB-003/temporal_executor/workflows.py` | Defines the JourneyWorkflow class, a Temporal workflow that orchestrates the execution of compile… | `JourneyWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__temporal_executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
