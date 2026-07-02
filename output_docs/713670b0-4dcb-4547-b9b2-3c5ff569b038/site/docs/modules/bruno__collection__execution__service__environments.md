# Module — `bruno-collection/Execution Service/environments`

_Domain hint: `Workflow execution service — API testing environment`_

## Responsibility

Provides Bruno environment configuration for local development against the Execution Service API, supplying the `BASE_URL` endpoint and shared identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`, `token`) used by request definitions in the collection. This module is isolated in the dependency graph and functions purely as configuration data for the Bruno HTTP client.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines environment configuration for local development of the Execution Service API, including b… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
