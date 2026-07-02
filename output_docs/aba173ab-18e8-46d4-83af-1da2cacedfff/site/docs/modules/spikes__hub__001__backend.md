# Module — `spikes/HUB-001/backend`

_Domain hint: `Temporal workflow orchestration / journey execution backend`_

## Responsibility

Provides the backend deployment and operational tooling for a Temporal-based workflow execution system. Packages the Temporal worker as a Docker container (`Dockerfile`), and offers CLI utilities to monitor workflow state (`check_workflows.py`) and to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`). This module appears isolated in the dependency graph, functioning as a standalone entry-point layer that connects to a Temporal server and invokes workflows defined elsewhere in the application.

## Public surface

- `Dockerfile`
- `check_workflows`
- `main`

## Collaborators

- `temporalio.client`
- `app.services.journey_workflow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Docker container image for running the Temporal worker backend application using Python… | `docker_container_image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file is a utility script for checking and reporting on Temporal workflows and task queues. I… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | This file provides a command-line interface to execute journey workflows. It loads a compiled jou… | `main` |

---

See also: [Modules index](index.md) — every module in this run.
