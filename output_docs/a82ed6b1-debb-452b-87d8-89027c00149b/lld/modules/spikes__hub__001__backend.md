# Module — `spikes/HUB-001/backend` (LLD)

The `spikes/HUB-001/backend` module serves as the operational entry point for a Temporal-based workflow execution system, packaging deployment artifacts and CLI tools that orchestrate journeys via external workflow definitions. Its public surface exposes a `Dockerfile` for containerized worker deployment alongside two Python scripts: `check_workflows` monitors active workflow and task-queue state, while `main` (via `run_journey.py`) reads compiled journey JSON and dispatches `JourneyWorkflow` executions through the Temporal client. Both utilities depend on `temporalio.client` for server connectivity and `app.services.journey_workflow` for the workflow class itself, establishing this module as a thin operational shim with minimal logic beyond marshaling invocations.

The module exhibits zero fan-in and zero fan-out within the codebase's module graph, indicating it lives at the system's edge as a standalone composition root with no internal dependents. This isolation is typical for spike infrastructure: `backend` coordinates external actors (Temporal server, Docker runtime, operator CLI sessions) rather than being consumed by other application layers. The trade-off is straightforward—changes to workflow contracts in `app.services.journey_workflow` will require corresponding updates here, and the lack of internal dependents means no module will break if this entry point evolves independently.

For file-level details—including the full container build steps in `Dockerfile` and argument-parsing logic in both Python scripts—consult the **Codebase Guide** entry for `spikes/HUB-001/backend`.

_Domain hint: `Temporal workflow orchestration / journey execution backend`_

## Responsibility

Provides the backend deployment and operational tooling for a Temporal-based workflow execution system. Packages the Temporal worker as a Docker container (`Dockerfile`), and offers CLI utilities to monitor workflow state (`check_workflows.py`) and to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`). This module appears isolated in the dependency graph, functioning as a standalone entry-point layer that connects to a Temporal server and invokes workflows defined elsewhere in the application.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Dockerfile`
- `check_workflows`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Docker container image for running the Temporal worker backend application using Python… | `docker_container_image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file is a utility script for checking and reporting on Temporal workflows and task queues. I… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | This file provides a command-line interface to execute journey workflows. It loads a compiled jou… | `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
