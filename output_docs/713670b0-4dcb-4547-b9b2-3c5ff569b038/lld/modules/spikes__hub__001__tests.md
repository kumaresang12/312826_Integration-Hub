# Module — `spikes/HUB-001/tests` (LLD)

The `spikes/HUB-001/tests` module is a zero-fan-in leaf that exercises the Temporal workflow spike's orchestration internals without being imported by any production code. It holds ten exported symbols—`test_plan_execution`, `test_pod_failure_recovery`, `test_tenant_isolation`, and seven test helpers—that directly consume `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates`. Because this suite lives inside the spike tree it bypasses any stable public surface and couples tightly to implementation details, which is appropriate for validating a prototype but signals that these tests cannot migrate to a shared harness without refactoring their import paths.

The three files split concerns cleanly: `test_plan_execution.py` proves end-to-end plan submission and completion, `test_pod_failure_docker.py` uses `stop_container` and `start_container` to kill worker processes mid-flight and assert on recovery semantics, and `test_tenant_isolation_docker.py` launches concurrent workflows via `start_tenant_workflows` then calls `verify_tenant_isolation` to confirm that separate task queues prevent cross-tenant data leakage. All three rely on Docker as the worker runtime, so the suite will not run in environments that lack container orchestration or expose the Temporal gRPC endpoint differently.

For the list of test files and their individual purposes, see the **Codebase Guide** entry for `spikes/HUB-001/tests`.

_Domain hint: `Workflow orchestration / Temporal-based data processing platform (tenant-isolated hub)`_

## Responsibility

Provides integration and resilience tests for the HUB-001 Temporal-based workflow spike. Exercises end-to-end plan execution from templates, validates workflow recovery after Docker worker container failures, and verifies multi-tenant isolation via separate task queues under concurrent load. This module is isolated in the dependency graph and consumes the spike's `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` internals directly.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 10 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `test_plan_execution`
- `test_pod_failure_recovery`
- `test_tenant_isolation`
- `start_test_workflow`
- `get_worker_containers`
- `stop_container`
- `start_container`
- `check_workflow_status`
- `start_tenant_workflows`
- `verify_tenant_isolation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/tests/test_plan_execution.py` | This test file validates the end-to-end execution of data processing plans through Temporal workf… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This test file validates Temporal workflow resilience by simulating Docker container failures. It… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Temporal workflow system running in Docker. It star… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
