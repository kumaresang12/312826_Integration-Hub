# Module — `spikes/HUB-003/temporal_executor`

_Domain hint: `Workflow orchestration / journey execution engine (HUB-003 spike) with human-in-the-loop support built on Temporal`_

## Responsibility

This module implements a Temporal-based workflow executor for running compiled journey manifests as distributed workflows. It provides a `JourneyWorkflow` that recursively processes journey steps (tasks, loops, human approvals) via Temporal activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`), a `JourneyExecutor` client for starting workflows and workers against a Temporal server, configuration management via `TemporalConfig`, and CLI entry points (`run_executor.py`, `example_usage.py`) for launching workers or executing journeys from JSON manifest files. It also documents human-in-the-loop (HITL) approval signaling via Temporal's Web UI/CLI. Although it references a `compiler.compiler` module in example usage to produce manifests, the graph shows it is isolated (a standalone spike prototype).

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

See also: [Modules index](index.md) — every module in this run.
