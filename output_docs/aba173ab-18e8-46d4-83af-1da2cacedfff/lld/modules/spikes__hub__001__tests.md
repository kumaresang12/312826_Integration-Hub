# Module — `spikes/HUB-001/tests` (LLD)

The `spikes/HUB-001/tests` module holds integration tests for a Temporal-based workflow orchestration spike, validating end-to-end plan execution, pod failure recovery, and multi-tenant task queue isolation. It sits outside the main dependency graph with zero fan-in and zero fan-out, functioning as a leaf test harness that exercises production modules—`app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates`—without being imported by them. The ten-symbol public surface includes both test entry points (`test_plan_execution`, `test_pod_failure_recovery`, `test_tenant_isolation`) and Docker orchestration helpers (`stop_container`, `start_container`, `get_worker_containers`) that simulate infrastructure failures during workflow runs.

This isolation is intentional for a spike: the tests import collaborators to verify behavior but remain decoupled from production code paths, preventing test infrastructure from leaking into runtime modules. The three files—`test_plan_execution.py`, `test_pod_failure_docker.py`, and `test_tenant_isolation_docker.py`—collectively probe the resilience and correctness of Temporal workflows under realistic conditions, including container restarts and concurrent tenant workloads on separate task queues. Because this module has no dependents, changes to test utilities or fixture setup carry no ripple risk beyond the spike boundary.

For the complete file manifest and per-file purpose statements, see the Codebase Guide entry for `spikes/HUB-001/tests`.

_Domain hint: `Workflow orchestration / distributed data processing (Temporal-based plan execution with multi-tenancy)`_

## Responsibility

Provides integration tests for the HUB-001 spike, validating Temporal workflow behavior including end-to-end plan execution from templates, workflow recovery after Docker container/pod failures, and multi-tenant isolation across task queues. This module is isolated in the dependency graph and serves as the test harness for the spike's Temporal-based orchestration components.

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
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This file implements integration tests for validating Temporal workflow recovery after Docker con… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Temporal workflow system by starting workflows for… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
