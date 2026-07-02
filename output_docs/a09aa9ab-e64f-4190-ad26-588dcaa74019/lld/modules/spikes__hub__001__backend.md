# Module — `spikes/HUB-001/backend` (LLD)

The `spikes/HUB-001/backend` directory supplies the containerized runtime and operational CLI for a Temporal-based journey execution prototype. Its public surface comprises a `Dockerfile` that provisions a Python 3.12-slim image with the Temporal SDK and Confluent Kafka/Avro clients, plus two entrypoint scripts: `run_journey.py` launches a `JourneyWorkflow` execution from a compiled journey JSON, and `check_workflows.py` inspects running workflow instances and task queues on the Temporal server. Both scripts reference an external `app.services.journey_workflow` module that defines the workflow logic itself, yet the substrate shows zero tracked dependency modules, which indicates this spike exists in isolation—either the workflow service lives outside the analyzed codebase or dependency edges were not captured during indexing.

With fan-in and fan-out both at zero and no dependent modules recorded, this module functions as a standalone composition root for the journey-execution prototype. The absence of inbound callers reinforces its role as a manual or CI-triggered execution harness rather than a library consumed by other components. The Temporal and Kafka collaborators suggest side-effect surfaces for durable workflow state and event streaming, so understanding deployment topology and external service configuration will be critical when reviewing changes here.

For a complete file inventory and per-file purpose summaries, consult the Codebase Guide entry for `spikes/HUB-001/backend`.

_Domain hint: `Workflow orchestration / customer journey execution (Temporal-driven backend spike)`_

## Responsibility

Backend container and operational entrypoints for a Temporal-based journey execution system. Defines the Docker image (Python 3.12-slim with Temporal SDK and Confluent Kafka/Avro clients) and provides CLI scripts to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`) and to inspect running workflows and task queues on the Temporal server (`check_workflows.py`). This directory appears to be an isolated spike/prototype module with no tracked inter-module dependencies.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Dockerfile (backend image)`
- `check_workflows`
- `main (run_journey)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | This Dockerfile defines a container image for the backend application, installing Python 3.12-sli… | `Docker image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides functionality to connect to a Temporal server and check the status of running… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | Command-line script that loads a compiled journey JSON file, connects to a Temporal server, and e… | `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
