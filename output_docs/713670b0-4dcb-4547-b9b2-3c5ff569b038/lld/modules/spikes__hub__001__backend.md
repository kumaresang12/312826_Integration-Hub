# Module — `spikes/HUB-001/backend` (LLD)

The `spikes/HUB-001/backend` module packages a Temporal worker runtime for journey orchestration, delivering a self-contained spike deliverable with zero fan-in and zero fan-out. Its public surface comprises a Docker image with the worker environment, plus two operational CLI utilities: `run_journey.py` compiles and launches `JourneyWorkflow` executions from JSON journey definitions, while `check_workflows.py` inspects `PlanExecutionWorkflow` instances on the Temporal server. The module depends on `temporalio.client` and `app.services.journey_workflow` for workflow definitions and orchestration primitives, but no other application modules consume its exports—isolation typical of a proof-of-concept intended for demonstration rather than production integration.

The `Dockerfile` installs Python, `temporalio`, and `confluent-kafka[avro]` into the worker image, establishing the runtime contract for executing journey workflows. Because the module sits outside the main dependency graph, changes here carry no ripple risk to other subsystems, though eventual productionisation will require lifting the orchestration logic into a shared service layer and exposing the worker deployment through a composition root. The isolated posture also means onboarding engineers must understand Temporal worker semantics independently—there are no upstream callers to trace for usage patterns.

For the complete file inventory and line-level responsibilities within this module, see the Codebase Guide entry for `spikes/HUB-001/backend`.

_Domain hint: `Workflow orchestration / Temporal-based journey execution backend`_

## Responsibility

Provides the backend runtime for a Temporal-based journey/workflow orchestration spike (HUB-001). Packages a Temporal worker into a Docker image with Python, `temporalio`, and `confluent-kafka[avro]` dependencies, and ships operational CLI utilities: `run_journey.py` to compile and launch `JourneyWorkflow` executions from JSON journey definitions, and `check_workflows.py` to inspect `PlanExecutionWorkflow` instances on the Temporal server. Currently isolated in the dependency graph (self-contained spike deliverable).

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Docker image with Temporal worker runtime`
- `check_workflows`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/Dockerfile` | Defines a Docker container image for running a Temporal worker backend service. It installs Pytho… | `Docker image with Temporal worker runtime` |
| `spikes/HUB-001/backend/check_workflows.py` | This file provides a script to connect to a Temporal server and query/display information about P… | `check_workflows` |
| `spikes/HUB-001/backend/run_journey.py` | This file provides a CLI script to execute a compiled journey by starting a JourneyWorkflow in Te… | `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
