# Module — `spikes/HUB-001/tests`

_Domain hint: `Workflow orchestration / Temporal-based data processing pipeline (HUB spike)`_

## Responsibility

Provides integration tests for the HUB-001 spike, validating Temporal workflow-based plan execution, worker resilience under Docker container failures, and multi-tenant workflow isolation via task queues. This module is isolated in the dependency graph and serves as a standalone test harness that exercises the spike's `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` components.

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
| `spikes/HUB-001/tests/test_plan_execution.py` | This test file validates the execution of data processing plans through Temporal workflows. It cr… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This file contains integration tests for validating Temporal workflow recovery after Docker conta… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file validates tenant isolation in a multi-tenant Temporal workflow system using Docker… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |

---

See also: [Modules index](index.md) — every module in this run.
