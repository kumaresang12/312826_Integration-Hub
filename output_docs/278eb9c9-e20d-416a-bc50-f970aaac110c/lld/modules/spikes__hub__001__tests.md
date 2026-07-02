# Module — `spikes/HUB-001/tests` (LLD)

The `spikes/HUB-001/tests` module functions as a standalone integration test harness for the HUB-001 Temporal workflow spike, validating plan execution, worker resilience, and multi-tenant isolation. With zero fan-in and zero fan-out, it sits completely outside the production dependency graph—no modules depend on it, and it depends on no other modules at the module level. Instead, it exercises collaborators `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` directly, importing their public surfaces without introducing coupling into the runtime architecture.

The module exports a public surface of ten symbols, including test entry points like `test_plan_execution`, `test_pod_failure_recovery`, and `test_tenant_isolation`, alongside Docker orchestration utilities such as `stop_container`, `start_container`, and `get_worker_containers`. These utilities enable the pod failure tests in `test_pod_failure_docker.py` to simulate worker crashes by stopping containers mid-workflow, while `test_tenant_isolation_docker.py` verifies that task queues correctly enforce tenant boundaries. The exported helpers suggest that while the module is structured as a test suite, it also provides reusable primitives for manipulating the Temporal worker environment during spike validation.

For the complete file inventory within this module—including `test_plan_execution.py`, `test_pod_failure_docker.py`, and `test_tenant_isolation_docker.py`—see the Codebase Guide entry for `spikes/HUB-001/tests`.

_Domain hint: `Workflow orchestration / Temporal-based data processing pipeline (HUB spike)`_

## Responsibility

Provides integration tests for the HUB-001 spike, validating Temporal workflow-based plan execution, worker resilience under Docker container failures, and multi-tenant workflow isolation via task queues. This module is isolated in the dependency graph and serves as a standalone test harness that exercises the spike's `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` components.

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
| `spikes/HUB-001/tests/test_plan_execution.py` | This test file validates the execution of data processing plans through Temporal workflows. It cr… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This file contains integration tests for validating Temporal workflow recovery after Docker conta… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file validates tenant isolation in a multi-tenant Temporal workflow system using Docker… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
