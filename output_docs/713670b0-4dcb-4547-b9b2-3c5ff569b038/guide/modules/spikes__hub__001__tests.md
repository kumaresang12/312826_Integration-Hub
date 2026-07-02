# Module — `spikes/HUB-001/tests`

_Domain hint: `Workflow orchestration / Temporal-based data processing platform (tenant-isolated hub)`_

## Responsibility

Provides integration and resilience tests for the HUB-001 Temporal-based workflow spike. Exercises end-to-end plan execution from templates, validates workflow recovery after Docker worker container failures, and verifies multi-tenant isolation via separate task queues under concurrent load. This module is isolated in the dependency graph and consumes the spike's `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` internals directly.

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
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This test file validates Temporal workflow resilience by simulating Docker container failures. It… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Temporal workflow system running in Docker. It star… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |

---

See also: [Modules index](index.md) — every module in this run.
