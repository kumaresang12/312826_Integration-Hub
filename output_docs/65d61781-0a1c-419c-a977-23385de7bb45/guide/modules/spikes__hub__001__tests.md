# Module — `spikes/HUB-001/tests`

_Domain hint: `Workflow orchestration / Temporal-based execution hub (spike validation)`_

## Responsibility

Provides integration tests for the HUB-001 spike's Temporal-based orchestration hub, validating end-to-end plan execution, worker pod failure recovery in Docker, and multi-tenant workflow isolation across separate task queues. This is an isolated test module with no fan-in/fan-out graph relationships; it exercises `app.services.temporal_client`, `app.services.temporal_workflow`, and `app.templates.plan_templates` at runtime rather than through static imports tracked in the graph.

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
| `spikes/HUB-001/tests/test_plan_execution.py` | Integration test file that validates end-to-end plan execution workflow through Temporal. Tests p… | `test_plan_execution` |
| `spikes/HUB-001/tests/test_pod_failure_docker.py` | This file contains integration tests for Temporal workflow resilience during Docker container fai… | `start_test_workflow`, `get_worker_containers`, `stop_container`, … (+3) |
| `spikes/HUB-001/tests/test_tenant_isolation_docker.py` | This test file verifies tenant isolation in a Docker environment by starting workflows for multip… | `start_tenant_workflows`, `verify_tenant_isolation`, `test_tenant_isolation` |

---

See also: [Modules index](index.md) — every module in this run.
