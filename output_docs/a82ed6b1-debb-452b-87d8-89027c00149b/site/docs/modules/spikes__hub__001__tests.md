# Module — `spikes/HUB-001/tests`

_Domain hint: `Workflow orchestration / distributed data processing (Temporal-based plan execution with multi-tenancy)`_

## Responsibility

Provides integration tests for the HUB-001 spike, validating Temporal workflow behavior including end-to-end plan execution from templates, workflow recovery after Docker container/pod failures, and multi-tenant isolation across task queues. This module is isolated in the dependency graph and serves as the test harness for the spike's Temporal-based orchestration components.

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

## Collaborators

- `app.services.temporal_client`
- `app.services.temporal_workflow`
- `app.templates.plan_templates`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/tests/test_plan_execution.py` | This test file validates the end-to-end execution of data processing plans through Temporal workf… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This file implements integration tests for validating Temporal workflow recovery after Docker con… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Temporal workflow system by starting workflows for… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |

---

See also: [Modules index](index.md) — every module in this run.
