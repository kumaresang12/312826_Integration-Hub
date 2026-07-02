# Module — `spikes/HUB-003/temporal_executor` (LLD)

The `spikes/HUB-003/temporal_executor` module carries the responsibility of providing a Temporal-based durable execution runtime for compiled journey manifests, interpreting workflow steps—tasks, human approvals, loops, and conditional branching edges—through a `JourneyWorkflow` that delegates side effects to three activities: `execute_tool_activity`, `wait_for_human_approval_activity`, and `handle_step_error_activity`. Its public surface exports both the workflow and activity definitions alongside a `JourneyExecutor` client for submitting workflows, a `start_worker` function for launching the worker process, and a `TemporalConfig` dataclass that loads server connection settings from environment variables. The `example_usage.py` and `run_executor.py` entry points wire a compiled journey (via `compiler.compiler`) into a running Temporal cluster, making this module a self-contained spike rather than a reusable library component.

With zero fan-in and zero fan-out to other tracked modules, this module sits in complete isolation within the dependency graph—its only external collaborator is the `temporalio` SDK itself. That isolation reflects its spike nature: it demonstrates durable orchestration for AI agent journeys without integrating into the broader codebase. The lack of dependent modules means changes here carry no ripple risk, but also signals that no production code yet relies on this execution model. Documentation files `HOW_TO_START_WORKFLOW.md` and `HOW_TO_APPROVE_HITL.md` provide operational runbooks for testing HITL signal handling, further emphasizing the standalone experimental character.

For the complete file manifest and per-file purpose annotations within `spikes/HUB-003/temporal_executor`, consult the Codebase Guide entry for this module.

_Domain hint: `Durable workflow orchestration for AI/agent journey execution (HUB-003 spike)`_

## Responsibility

Provides a Temporal-based durable execution runtime for compiled journey manifests. It defines the `JourneyWorkflow` that interprets manifest steps (tasks, human approvals, loops, branching edges with conditions) and delegates side-effectful work to activities (`execute_tool_activity`, `wait_for_human_approval_activity`, `handle_step_error_activity`). Around this core it offers a `JourneyExecutor` client for submitting workflows and running workers, a `TemporalConfig` for server connection settings loaded from environment variables, and CLI/example entry points (`run_executor.py`, `example_usage.py`) that wire a compiled journey into a running Temporal cluster. Documentation files describe how to start the server/worker and how to approve HITL steps via signals. This module is isolated in the dependency graph (no fan-in/fan-out to other tracked modules), functioning as a standalone spike for journey execution on Temporal.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__temporal_executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
