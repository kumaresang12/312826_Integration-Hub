# Module — `spikes/HUB-001/backend`

_Domain hint: `Workflow orchestration / journey execution runtime (Temporal-based backend spike)`_

## Responsibility

Provides the containerized Temporal worker backend infrastructure and command-line utilities for the HUB-001 spike. It includes a Dockerfile for building the Python 3.12-based worker image, a `run_journey.py` CLI that loads compiled journey JSON definitions and launches `JourneyWorkflow` instances via the Temporal client, and a `check_workflows.py` diagnostic tool for inspecting open workflows, task queues, and workflow status summaries. This module appears to be a standalone entrypoint layer (isolated in the graph) that wraps and drives the `app.services.journey_workflow` service.

## Public surface

- `main`
- `check_workflows`
- `Docker container image`

## Collaborators

- `app.services.journey_workflow`
- `temporalio.client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Dockerfile for building a containerized Temporal worker backend application. Uses Pytho… | `Docker container image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides a utility to connect to a Temporal service and inspect workflow states. It lis… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | This file provides a command-line interface to execute journey workflows using Temporal. It loads… | `main` |

---

See also: [Modules index](index.md) — every module in this run.
