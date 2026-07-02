# Module — `spikes/HUB-001/backend`

_Domain hint: `Workflow orchestration / journey execution backend`_

## Responsibility

Provides the backend runtime environment for executing Temporal-based journey workflows. Packages a Python 3.12 container with Temporal SDK and Kafka dependencies, and supplies operational entry-point scripts to launch compiled journey definitions as Temporal workflows (`run_journey.py`) and to inspect running workflow state on the Temporal server (`check_workflows.py`). This module appears isolated in the dependency graph, functioning as a standalone deployable service and CLI toolkit rather than a library consumed by other modules.

## Public surface

- `main`
- `check_workflows`

## Collaborators

- `temporalio.client`
- `app.services.journey_workflow`
- `confluent-kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Docker container image for the backend service that runs Temporal workflows with Python… | `Docker image with Python 3.12`, `temporalio>=1.8.0`, `confluent-kafka[avro]>=2.3.0` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides functionality to connect to a Temporal server and retrieve information about w… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | Command-line script that loads a compiled journey JSON file and executes it by starting a Tempora… | `main` |

---

See also: [Modules index](index.md) — every module in this run.
