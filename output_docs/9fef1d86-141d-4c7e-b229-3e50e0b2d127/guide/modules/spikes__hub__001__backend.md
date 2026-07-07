# Module — `spikes/HUB-001/backend`

_Domain hint: `Workflow orchestration / journey execution runtime (HUB-001 spike)`_

## Responsibility

Provides the backend runtime scaffolding for executing Temporal-based journey workflows integrated with Kafka. Contains the Docker build definition for a Python 3.12 worker image (installing `temporalio` and `confluent-kafka[avro]`), a CLI entrypoint (`run_journey.py`) that loads a compiled journey JSON and starts a `JourneyWorkflow` on the Temporal server, and a diagnostic utility (`check_workflows.py`) for listing and inspecting open workflow executions. This module is isolated in the dependency graph and serves as the operational/deployment layer for kicking off and monitoring journey workflows defined elsewhere in the application.

## Public surface

- `main`
- `check_workflows`
- `Dockerfile`

## Collaborators

- `app.services.journey_workflow`
- `temporalio.client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | This Dockerfile builds a containerized Python 3.12 application environment for running Temporal w… | `Docker container image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides a diagnostic utility to connect to a Temporal server and query workflow execut… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | CLI script for executing journey workflows via Temporal. It loads a compiled journey JSON file, c… | `main` |

---

See also: [Modules index](index.md) — every module in this run.
