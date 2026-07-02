# Module — `bruno-collection/Execution Service/environments`

_Domain hint: `Workflow execution service — API testing/tooling configuration`_

## Responsibility

Provides Bruno API client environment configuration for the Execution Service, defining the local development target with `BASE_URL` and reusable identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`) and an auth `token` used when manually exercising Execution Service endpoints from Bruno.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines local development environment configuration for the Execution Service API, providing base… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
