# Module — `bruno-collection/Execution Service/environments`

_Domain hint: `API testing / workflow execution service configuration`_

## Responsibility

Provides Bruno API client environment configuration for the Execution Service in local development. Defines variables such as `BASE_URL`, `token`, `tenant_id`, `workflow_id`, `step_id`, and `journey_id` used when executing API test requests against a locally running Execution Service. This module is isolated with no code-level dependencies on other modules; it functions purely as a configuration input for the Bruno collection runtime.

## Public surface

- `BASE_URL`
- `token`
- `tenant_id`
- `workflow_id`
- `step_id`
- `journey_id`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/environments/local.bru` | Defines environment configuration variables for the Execution Service in a local development envi… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
