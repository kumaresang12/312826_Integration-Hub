# Module — `src/execution_service/core`

_Domain hint: `Workflow execution orchestration for user/agent journeys (Temporal-based durable execution)`_

## Responsibility

Provides the core orchestration layer for the execution service, built on Temporal. It defines the durable `JourneyStoreWorkflow` that persists a journey's lifecycle (creation, planning, execution, completion), an `ExecutionServiceTemporalClient` that coordinates between journey-store workflows and per-tenant execution workflows (handling plan approval, execution start/pause/resume, and step-result syncing), and an `ExecutionServiceWorker` that runs Temporal workers across the journey-store queue and per-tenant execution queues. It also includes finalization utilities that tally step outcomes (success/failed/skipped) and determine terminal workflow status. The module is marked isolated in the graph, indicating it acts as a self-contained core exposed via lazy-loaded `__init__` symbols to keep imports Temporal-sandbox friendly.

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

## Collaborators

- `services.temporal_service.client`
- `execution_service.executor.normalizer`
- `execution_service.executor.temporal.workflow`
- `execution_service.executor.caller_token_store`
- `temporalio`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/core/__init__.py` | Serves as the core module entry point for the execution service, providing lazy-loaded exports of… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/finalize_execution.py` | This file is responsible for finalizing execution runs by counting step statuses (success, failed… | `count_successful_steps`, `count_failed_steps`, `count_skipped_steps`, … (+2) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a durable journey store workflow using Temporal that manages the lifecycle of a journe… | `JourneyStoreWorkflow` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client wrapper for managing journey lifecycles, coordinating betwee… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Provides the ExecutionServiceWorker class that manages Temporal workers for the execution service… | `ExecutionServiceWorker` |

---

See also: [Modules index](index.md) — every module in this run.
