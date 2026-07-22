# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module serves as the composition root for the execution service's Temporal-based orchestration layer, housing the durable `JourneyStoreWorkflow` that tracks a journey's full lifecycle and the `ExecutionServiceTemporalClient` that coordinates journey-store workflows with per-tenant execution workflows. Despite exporting 11 public symbols—including workflow classes, task-queue constants, and finalization utilities like `count_successful_steps`—the substrate reports zero fan-in and zero fan-out, marking it isolated in the dependency graph. This signals the module's entry points are consumed through dynamic runtime mechanisms (likely FastAPI route handlers or Temporal worker registration) rather than static import edges, a deliberate architectural choice to preserve Temporal sandbox compatibility by lazy-loading symbols in `__init__.py`.

The module collaborates with five dependencies: `services.temporal_service.client` for the underlying Temporal client, `execution_service.executor.normalizer` and `execution_service.executor.temporal.workflow` for per-tenant execution logic, `execution_service.executor.caller_token_store` for credential management, and the `temporalio` SDK itself. These collaborators position `core` as the orchestration boundary that bridges high-level journey persistence with lower-level step execution, yet the absence of dependency edges suggests runtime wiring (worker registration, activity dispatch) dominates over compile-time imports. This coupling pattern keeps the module self-contained but may obscure call paths during code navigation.

For the five files implementing journey workflows, worker management, client coordination, and finalization logic, consult the **Codebase Guide** entry for `src/execution_service/core`.

_Domain hint: `Workflow execution orchestration for user/agent journeys (Temporal-based durable execution)`_

## Responsibility

Provides the core orchestration layer for the execution service, built on Temporal. It defines the durable `JourneyStoreWorkflow` that persists a journey's lifecycle (creation, planning, execution, completion), an `ExecutionServiceTemporalClient` that coordinates between journey-store workflows and per-tenant execution workflows (handling plan approval, execution start/pause/resume, and step-result syncing), and an `ExecutionServiceWorker` that runs Temporal workers across the journey-store queue and per-tenant execution queues. It also includes finalization utilities that tally step outcomes (success/failed/skipped) and determine terminal workflow status. The module is marked isolated in the graph, indicating it acts as a self-contained core exposed via lazy-loaded `__init__` symbols to keep imports Temporal-sandbox friendly.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 11 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyStoreWorkflow`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`
- `finalize_execution_run`
- `count_successful_steps`
- `count_failed_steps`
- `count_skipped_steps`
- `journey_id_from_exec_workflow_id`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/core/__init__.py` | Serves as the core module entry point for the execution service, providing lazy-loaded exports of… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/finalize_execution.py` | This file is responsible for finalizing execution runs by counting step statuses (success, failed… | `count_successful_steps`, `count_failed_steps`, `count_skipped_steps`, … (+2) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a durable journey store workflow using Temporal that manages the lifecycle of a journe… | `JourneyStoreWorkflow` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client wrapper for managing journey lifecycles, coordinating betwee… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Provides the ExecutionServiceWorker class that manages Temporal workers for the execution service… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
