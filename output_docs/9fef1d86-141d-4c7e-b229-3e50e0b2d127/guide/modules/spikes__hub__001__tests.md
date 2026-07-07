# Module — `spikes/HUB-001/tests`

_Domain hint: `Workflow orchestration testing (Temporal-based multi-tenant plan execution spike)`_

## Responsibility

Provides integration/spike tests for the HUB-001 Temporal-based workflow system, validating end-to-end plan execution, pod failure recovery via Docker container manipulation, and multi-tenant isolation across separate task queues. This module is isolated in the dependency graph (no fan-in/out) and serves as a standalone validation harness for the spike's Temporal client and workflow services.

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
| `spikes/HUB-001/tests/test_plan_execution.py` | This test file validates the plan execution workflow by creating a data processing plan from a te… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This test file validates Temporal workflow recovery after simulated pod failures by stopping/rest… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This file is a test suite that validates tenant isolation in a Temporal-based multi-tenant system… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |

---

See also: [Modules index](index.md) — every module in this run.
