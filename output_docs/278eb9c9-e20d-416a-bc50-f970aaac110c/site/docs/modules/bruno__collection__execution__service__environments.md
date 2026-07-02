# Module — `bruno-collection/Execution Service/environments`

_Domain hint: `Workflow execution service API testing / local development configuration`_

## Responsibility

Provides Bruno environment configuration for local development of the Execution Service API collection, defining shared variables (base URL, authentication token, and resource identifiers) that individual request definitions reference when exercised against a local instance. This module is isolated in the dependency graph and stands alone as configuration input to the Bruno API client.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines environment configuration variables for local development of the Execution Service, inclu… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
