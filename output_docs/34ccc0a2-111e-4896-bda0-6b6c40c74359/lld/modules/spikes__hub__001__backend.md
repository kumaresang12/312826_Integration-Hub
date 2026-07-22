# Module — `spikes/HUB-001/backend` (LLD)

The `spikes/HUB-001/backend` module lives at the operational edge of the journey-orchestration spike, providing the runtime scaffolding and Docker packaging needed to execute `JourneyWorkflow` instances on a Temporal server. With zero fan-in and zero fan-out, it sits isolated from the dependency graph—importing `app.services.journey_workflow` and `temporalio.client` but not exposing any API to other modules. Its public surface consists of a Dockerfile, the `run_journey.py` CLI entrypoint that loads compiled journey JSON and starts workflows, and `check_workflows.py` for listing open executions on the Temporal cluster.

Because this module is a leaf in the module graph with no dependents, changes to its deployment logic or CLI interface carry no ripple risk to the rest of the codebase. The Dockerfile installs `temporalio` and `confluent-kafka[avro]`, signaling that the worker image must talk both to Temporal for orchestration and to Kafka for event ingress. That dual integration surface is not abstracted behind a domain boundary here—responsibility for workflow definitions and business rules remains with `app.services.journey_workflow`, while this module focuses solely on instantiation, monitoring, and containerized deployment.

For the file-level breakdown of `run_journey.py`, `check_workflows.py`, and the Dockerfile build stages, see the Codebase Guide entry for `spikes/HUB-001/backend`.

_Domain hint: `Workflow orchestration / journey execution runtime (HUB-001 spike)`_

## Responsibility

Provides the backend runtime scaffolding for executing Temporal-based journey workflows integrated with Kafka. Contains the Docker build definition for a Python 3.12 worker image (installing `temporalio` and `confluent-kafka[avro]`), a CLI entrypoint (`run_journey.py`) that loads a compiled journey JSON and starts a `JourneyWorkflow` on the Temporal server, and a diagnostic utility (`check_workflows.py`) for listing and inspecting open workflow executions. This module is isolated in the dependency graph and serves as the operational/deployment layer for kicking off and monitoring journey workflows defined elsewhere in the application.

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
- `Dockerfile`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | This Dockerfile builds a containerized Python 3.12 application environment for running Temporal w… | `Docker container image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides a diagnostic utility to connect to a Temporal server and query workflow execut… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | CLI script for executing journey workflows via Temporal. It loads a compiled journey JSON file, c… | `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
