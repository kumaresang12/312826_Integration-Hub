# Module — `spikes/HUB-001/backend` (LLD)

The `spikes/HUB-001/backend` module serves as the runtime container and operational toolkit for executing Temporal-based journey workflows, bundling Python 3.12, the Temporal SDK, and Kafka client dependencies into a deployable service image. Its public surface exposes `main` and `check_workflows` as entry points—the former launches compiled journey definitions against a Temporal server, while the latter provides inspection capabilities for live workflow state. With zero fan-in and zero fan-out, this module stands isolated in the dependency graph; it consumes external libraries (`temporalio.client`, `app.services.journey_workflow`, `confluent-kafka`) but neither imports from nor exports to any sibling modules in the codebase, positioning it as a standalone composition root rather than a reusable library.

This isolation reflects its role as a spike artifact: `run_journey.py` and `check_workflows.py` are operational scripts packaged alongside a Dockerfile, intended for direct invocation in a containerized environment rather than programmatic composition. The absence of dependent modules means no other code relies on this backend's symbols, while the absence of dependency modules suggests it either vendors its journey logic or expects it injected at runtime. For the complete file manifest and per-file purpose statements—including the Dockerfile that defines the container boundary—consult the Codebase Guide entry for `spikes/HUB-001/backend`.

_Domain hint: `Workflow orchestration / journey execution backend`_

## Responsibility

Provides the backend runtime environment for executing Temporal-based journey workflows. Packages a Python 3.12 container with Temporal SDK and Kafka dependencies, and supplies operational entry-point scripts to launch compiled journey definitions as Temporal workflows (`run_journey.py`) and to inspect running workflow state on the Temporal server (`check_workflows.py`). This module appears isolated in the dependency graph, functioning as a standalone deployable service and CLI toolkit rather than a library consumed by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 2 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `main`
- `check_workflows`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Docker container image for the backend service that runs Temporal workflows with Python… | `Docker image with Python 3.12`, `temporalio>=1.8.0`, `confluent-kafka[avro]>=2.3.0` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides functionality to connect to a Temporal server and retrieve information about w… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | Command-line script that loads a compiled journey JSON file and executes it by starting a Tempora… | `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
