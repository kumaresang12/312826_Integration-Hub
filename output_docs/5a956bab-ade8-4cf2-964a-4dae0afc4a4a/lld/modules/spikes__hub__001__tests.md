# Module — `spikes/HUB-001/tests` (LLD)

The `spikes/HUB-001/tests` module validates the HUB-001 spike's Temporal-based orchestration hub through three integration test files that exercise plan execution, worker failure recovery, and tenant isolation. It collaborates with `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` at runtime, though zero fan-in and zero fan-out indicate these dependencies are invoked dynamically rather than via statically imported symbols tracked in the dependency graph—a pattern typical for test harnesses that instantiate the system under test in setUp fixtures or pytest parametrization.

The public surface exports ten test-related functions including `test_plan_execution`, `test_pod_failure_recovery`, `test_tenant_isolation`, and Docker container manipulation helpers (`stop_container`, `start_container`, `get_worker_containers`), suggesting the tests spin up ephemeral worker containers to simulate pod failures and verify workflow resilience. The `start_tenant_workflows` and `verify_tenant_isolation` symbols confirm the suite validates that separate task queues correctly partition workloads across tenants, a critical invariant for multi-tenant orchestration.

Because this module lives under `spikes/` and declares no dependents, it represents validation infrastructure for an experimental feature rather than production test coverage—expect these tests to either graduate into a permanent test suite or be retired once the spike concludes. For the full list of test files and their individual purposes, consult the **Codebase Guide** entry for `spikes/HUB-001/tests`.

_Domain hint: `Workflow orchestration / Temporal-based execution hub (spike validation)`_

## Responsibility

Provides integration tests for the HUB-001 spike's Temporal-based orchestration hub, validating end-to-end plan execution, worker pod failure recovery in Docker, and multi-tenant workflow isolation across separate task queues. This is an isolated test module with no fan-in/fan-out graph relationships; it exercises `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` at runtime rather than through static imports tracked in the graph.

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
| `spikes/HUB-001/tests/test_plan_execution.py` | Integration test file that validates end-to-end plan execution workflow through Temporal. Tests p… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This file contains integration tests for Temporal workflow resilience during Docker container fai… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Docker environment by starting workflows for multip… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
