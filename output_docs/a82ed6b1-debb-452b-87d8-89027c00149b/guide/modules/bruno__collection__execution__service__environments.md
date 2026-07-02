# Module — `bruno-collection/Execution Service/environments`

_Domain hint: `Workflow/journey execution service — API testing environment configuration`_

## Responsibility

Provides Bruno API client environment configuration for local development of the Execution Service, defining the base URL and identifier variables (tenant, workflow, step, journey, auth token) used when invoking Execution Service endpoints from Bruno request collections. This module is isolated with no inter-module dependencies.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines environment configuration for local development of the Execution Service, providing base… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
