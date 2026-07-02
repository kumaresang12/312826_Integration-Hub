# Module — `spikes/HUB-001/backend`

_Domain hint: `Workflow orchestration / Temporal-based journey execution backend`_

## Responsibility

Provides the backend runtime for a Temporal-based journey/workflow orchestration spike (HUB-001). Packages a Temporal worker into a Docker image with Python, `temporalio`, and `confluent-kafka[avro]` dependencies, and ships operational CLI utilities: `run_journey.py` to compile and launch `JourneyWorkflow` executions from JSON journey definitions, and `check_workflows.py` to inspect `PlanExecutionWorkflow` instances on the Temporal server. Currently isolated in the dependency graph (self-contained spike deliverable).

## Public surface

- `Docker image with Temporal worker runtime`
- `check_workflows`
- `main`

## Collaborators

- `temporalio.client`
- `app.services.journey_workflow`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Docker container image for running a Temporal worker backend service. It installs Pytho… | `Docker image with Temporal worker runtime` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides a script to connect to a Temporal server and query/display information about P… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | This file provides a CLI script to execute a compiled journey by starting a JourneyWorkflow in Te… | `main` |

---

See also: [Modules index](index.md) — every module in this run.
