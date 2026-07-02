# Module — `spikes/HUB-001/tests` (LLD)

The `spikes/HUB-001/tests` module is an integration test suite exercising Temporal workflow orchestration for the HUB-001 spike, which explores distributed data processing with multi-tenant isolation and failure recovery guarantees. It exposes ten public functions — including `test_plan_execution`, `test_pod_failure_recovery`, `test_tenant_isolation`, and container lifecycle utilities like `stop_container` and `start_container` — that validate end-to-end plan execution, worker pod resilience, and task queue isolation. This module has zero fan-in and zero fan-out, meaning no production code depends on it and it sits entirely outside the normal dependency graph, which is expected for a test suite.

The module collaborates with `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` to orchestrate real Temporal workflows and simulate failure scenarios by manipulating Docker containers that represent worker pods. Functions like `get_worker_containers` and `check_workflow_status` wrap Docker SDK calls and Temporal client queries, allowing tests in `test_pod_failure_docker.py` to kill a container mid-execution and verify that the workflow resumes correctly. The tenant isolation tests in `test_tenant_isolation_docker.py` use `start_tenant_workflows` and `verify_tenant_isolation` to confirm that separate task queues prevent cross-tenant execution leakage.

For the file-level breakdown of `test_plan_execution.py`, `test_pod_failure_docker.py`, and `test_tenant_isolation_docker.py`, consult the Codebase Guide entry for this module, which enumerates the three test files and their individual purposes.

_Domain hint: `Workflow orchestration / distributed system reliability testing (Temporal-based data processing hub)`_

## Responsibility

Integration test suite for the HUB-001 spike, validating Temporal workflow behavior across three concerns: end-to-end plan execution from templates, resilience to worker pod (Docker container) failures with correct recovery, and multi-tenant isolation via separate task queues. Tests exercise the `app.services.temporal_client` and related workflow services, orchestrating Docker container lifecycle to simulate real failure scenarios. This module is isolated in the dependency graph and has no internal consumers.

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
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This test file validates Temporal workflow resilience by simulating Docker container (worker pod)… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Temporal workflow system by starting workflows for… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
