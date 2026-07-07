# Module — `bruno-collection/Execution Service/environments`

_Domain hint: `API testing / workflow execution service configuration`_

## Responsibility

Provides Bruno environment configuration for local development of the Execution Service, defining variables like `BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `token`, and `journey_id` that are referenced by Bruno API request collections when targeting a local environment. This module is isolated with no inter-module dependencies in the graph.

## Public surface

- `BASE_URL`
- `tenant_id`
- `workflow_id`
- `step_id`
- `token`
- `journey_id`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/environments/local.bru` | Configuration file defining environment variables for local development of the Execution Service,… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
