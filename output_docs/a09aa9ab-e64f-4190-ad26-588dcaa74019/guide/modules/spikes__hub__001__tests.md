# Module — `spikes/HUB-001/tests`

_Domain hint: `Workflow orchestration / distributed system reliability testing (Temporal-based data processing hub)`_

## Responsibility

Integration test suite for the HUB-001 spike, validating Temporal workflow behavior across three concerns: end-to-end plan execution from templates, resilience to worker pod (Docker container) failures with correct recovery, and multi-tenant isolation via separate task queues. Tests exercise the `app.services.temporal_client` and related workflow services, orchestrating Docker container lifecycle to simulate real failure scenarios. This module is isolated in the dependency graph and has no internal consumers.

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
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This test file validates Temporal workflow resilience by simulating Docker container (worker pod)… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Temporal workflow system by starting workflows for… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |

---

See also: [Modules index](index.md) — every module in this run.
