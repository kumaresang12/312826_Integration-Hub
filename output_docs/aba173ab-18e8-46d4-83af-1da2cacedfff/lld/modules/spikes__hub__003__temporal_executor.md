# Module — `spikes/HUB-003/temporal_executor` (LLD)

The `spikes/HUB-003/temporal_executor` module is a self-contained spike that bridges compiled journey manifests into durable Temporal workflows, offering sequential step execution, loop/conditional branching, and human-in-the-loop approval checkpoints. With zero fan-in and zero fan-out, this module stands isolated in the dependency graph—no other module depends on it, and it depends on no internal peers—making it a pure leaf for exploration without coupling risk. Its only external collaborators are the Temporal SDK itself and the `compiler` module (invoked from `example_usage.py` to produce the manifests this executor consumes).

The public surface exports nine symbols: `JourneyWorkflow` (the orchestrator), three activity functions (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`), lifecycle utilities (`JourneyExecutor`, `run_journey_from_file`, `start_worker`), a `TemporalConfig` dataclass, and the `main` CLI entry point. `activities.py` implements the side-effect surface—tool invocation, approval polling, error wrapping—while `client.py` wraps workflow submission and worker startup. The workflow itself interprets compiled step graphs, dispatching activities and persisting decision state in the Temporal event log, which survives process restarts and supports long-running HITL pauses.

Because this is a spike, expect exploratory code: the module includes inline how-to docs (`HOW_TO_APPROVE_HITL.md`, `HOW_TO_START_WORKFLOW.md`) and a README explaining architecture choices. For the full file inventory and per-file purpose annotations, see the **Codebase Guide** entry for `spikes/HUB-003/temporal_executor`.

_Domain hint: `workflow orchestration / journey execution engine (spike HUB-003)`_

## Responsibility

This module implements a Temporal-based workflow executor that runs compiled journey manifests as durable workflows. It defines the `JourneyWorkflow` orchestrator, activity implementations (tool execution, human-in-the-loop approval, error handling), a client/worker lifecycle wrapper, and a CLI entry point. It is a self-contained spike (isolated in the dependency graph) that consumes compiled manifests (referenced via `compiler.compiler` in the example script) and turns them into executable Temporal workflows supporting sequential steps, loops, conditional branches, and HITL approvals.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__temporal_executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
