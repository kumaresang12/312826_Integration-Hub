# Module — `spikes/HUB-001/backend` (LLD)

The `spikes/HUB-001/backend` module serves as the containerized Temporal worker backend and command-line entrypoint layer for the HUB-001 spike, orchestrating journey execution through `app.services.journey_workflow`. Its public surface comprises a `Dockerfile` that builds a Python 3.12 worker image, a `run_journey.py` CLI that accepts compiled journey JSON and launches `JourneyWorkflow` instances via the `temporalio.client`, and a `check_workflows.py` diagnostic for inspecting open workflows and task queue states. With zero fan-in and zero fan-out, this module sits isolated in the dependency graph—no other modules depend on it, and it depends on no sibling modules—making it a true composition root for the spike's runtime infrastructure.

The isolation reflects its role as a throwaway entrypoint: `run_journey.py` reads JSON definitions from disk, instantiates workflow clients, and delegates orchestration to `app.services.journey_workflow`, while `check_workflows.py` provides read-only observability into the Temporal cluster. Both scripts exist solely to exercise the workflow service during spike exploration, not to integrate into the broader system. This topology is typical for proof-of-concept backends that need to remain decoupled from production module hierarchies.

For a complete file listing and per-file purpose summaries—including the `Dockerfile` build configuration—consult the **Codebase Guide** entry for `spikes/HUB-001/backend`.

_Domain hint: `Workflow orchestration / journey execution runtime (Temporal-based backend spike)`_

## Responsibility

Provides the containerized Temporal worker backend infrastructure and command-line utilities for the HUB-001 spike. It includes a Dockerfile for building the Python 3.12-based worker image, a `run_journey.py` CLI that loads compiled journey JSON definitions and launches `JourneyWorkflow` instances via the Temporal client, and a `check_workflows.py` diagnostic tool for inspecting open workflows, task queues, and workflow status summaries. This module appears to be a standalone entrypoint layer (isolated in the graph) that wraps and drives the `app.services.journey_workflow` service.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `main`
- `check_workflows`
- `Docker container image`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Dockerfile for building a containerized Temporal worker backend application. Uses Pytho… | `Docker container image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides a utility to connect to a Temporal service and inspect workflow states. It lis… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | This file provides a command-line interface to execute journey workflows using Temporal. It loads… | `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
