# Module — `spikes/HUB-001/tests` (LLD)

The `spikes/HUB-001/tests` module delivers a standalone integration test harness for the HUB-001 Temporal workflow spike, validating end-to-end plan execution, pod failure recovery, and multi-tenant isolation. With zero fan-in and zero fan-out, this module sits outside the production dependency graph—a characteristic pattern for spike validation code that exercises `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` without being consumed by any other module. The public surface exports ten test entry points and Docker container manipulation helpers (`start_container`, `stop_container`, `get_worker_containers`) that simulate infrastructure failures during workflow execution.

The three test files cover orthogonal reliability concerns: `test_plan_execution.py` drives the happy path through plan templates and workflow submission, `test_pod_failure_docker.py` validates Temporal's recovery semantics by stopping worker containers mid-execution, and `test_tenant_isolation_docker.py` asserts that separate task queues prevent cross-tenant data leakage. Because the module depends on production services but no production code depends back, engineers modifying `temporal_client` or `temporal_workflow` must manually run these tests—there is no compile-time forcing function. The Docker container helpers (`check_workflow_status`, `start_tenant_workflows`) expose imperative test orchestration logic that could migrate to a shared test utility module if similar patterns emerge in other spikes.

For the complete file inventory and per-file purpose statements, see the Codebase Guide entry for `spikes/HUB-001/tests`.

_Domain hint: `Workflow orchestration testing (Temporal-based multi-tenant plan execution spike)`_

## Responsibility

Provides integration/spike tests for the HUB-001 Temporal-based workflow system, validating end-to-end plan execution, pod failure recovery via Docker container manipulation, and multi-tenant isolation across separate task queues. This module is isolated in the dependency graph (no fan-in/out) and serves as a standalone validation harness for the spike's Temporal client and workflow services.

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
| `spikes/HUB-001/tests/test_plan_execution.py` | This test file validates the plan execution workflow by creating a data processing plan from a te… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This test file validates Temporal workflow recovery after simulated pod failures by stopping/rest… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This file is a test suite that validates tenant isolation in a Temporal-based multi-tenant system… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
