# Module — `spikes/HUB-001/backend`

_Domain hint: `Workflow orchestration / customer journey execution (Temporal-driven backend spike)`_

## Responsibility

Backend container and operational entrypoints for a Temporal-based journey execution system. Defines the Docker image (Python 3.12-slim with Temporal SDK and Confluent Kafka/Avro clients) and provides CLI scripts to launch `JourneyWorkflow` executions from compiled journey JSON files (`run_journey.py`) and to inspect running workflows and task queues on the Temporal server (`check_workflows.py`). This directory appears to be an isolated spike/prototype module with no tracked inter-module dependencies.

## Public surface

- `Dockerfile (backend image)`
- `check_workflows`
- `main (run_journey)`

## Collaborators

- `app.services.journey_workflow (referenced by run_journey.py)`
- `Temporal server`
- `Kafka (via confluent-kafka)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | This Dockerfile defines a container image for the backend application, installing Python 3.12-sli… | `Docker image` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides functionality to connect to a Temporal server and check the status of running… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | Command-line script that loads a compiled journey JSON file, connects to a Temporal server, and e… | `main` |

---

See also: [Modules index](index.md) — every module in this run.
