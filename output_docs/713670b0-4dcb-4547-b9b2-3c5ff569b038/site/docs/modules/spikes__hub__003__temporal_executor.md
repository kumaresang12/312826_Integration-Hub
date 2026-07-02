# Module — `spikes/HUB-003/temporal_executor`

_Domain hint: `Durable workflow orchestration for AI/agent journey execution (HUB-003 spike)`_

## Responsibility

Provides a Temporal-based durable execution runtime for compiled journey manifests. It defines the `JourneyWorkflow` that interprets manifest steps (tasks, human approvals, loops, branching edges with conditions) and delegates side-effectful work to activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`). Around this core it offers a `JourneyExecutor` client for submitting workflows and running workers, a `TemporalConfig` for server connection settings loaded from environment variables, and CLI/example entry points (`run_executor.py`, `example_usage.py`) that wire a compiled journey into a running Temporal cluster. Documentation files describe how to start the server/worker and how to approve HITL steps via signals. This module is isolated in the dependency graph (no fan-in/fan-out to other tracked modules), functioning as a standalone spike for journey execution on Temporal.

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

- `temporalio (Temporal Python SDK)`
- `compiler.compiler (journey manifest compiler, used by example_usage)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/temporal_executor/HOW_TO_APPROVE_HITL.md` | Documentation file explaining how to test and approve human-in-the-loop (HITL) workflows in Tempo… | — |
| `spikes/HUB-003/temporal_executor/HOW_TO_START_WORKFLOW.md` | This markdown documentation file provides step-by-step instructions for starting and executing jo… | — |
| `spikes/HUB-003/temporal_executor/README.md` | This README documents the Temporal executor module, which executes compiled journey manifests as… | — |
| `spikes/HUB-003/temporal_executor/activities.py` | This file defines Temporal activities for executing tools, waiting for human approval, and handli… | `execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity` |
| `spikes/HUB-003/temporal_executor/client.py` | Provides a client interface for executing compiled journey manifests in Temporal. It manages conn… | `JourneyExecutor`, `run_journey_from_file`, `start_worker` |
| `spikes/HUB-003/temporal_executor/config.py` | Provides configuration management for Temporal server connections, including a dataclass to hold… | `TemporalConfig` |
| `spikes/HUB-003/temporal_executor/example_usage.py` | Provides an example usage of the temporal executor system by loading a journey manifest from JSON… | `main` |
| `spikes/HUB-003/temporal_executor/requirements.txt` | Declares Python package dependencies required for the temporal executor module, including the Tem… | — |
| `spikes/HUB-003/temporal_executor/run_executor.py` | This file provides a CLI entry point for the Temporal executor system. It allows users to either… | `main` |
| `spikes/HUB-003/temporal_executor/workflows.py` | Implements a Temporal workflow for executing journey manifests with support for sequential steps,… | `JourneyWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
