# Module — `bruno-collection/Execution Service/environments` (LLD)

The `bruno-collection/Execution Service/environments` module supplies Bruno API client environment configuration for local development of the Execution Service, exporting six variables: `BASE_URL`, `token`, `tenant_id`, `workflow_id`, `step_id`, and `journey_id`. With zero fan-in and zero fan-out, this is a pure leaf module—it neither depends on nor is depended upon by any other module in the codebase. Its isolation reflects its purpose as a declarative configuration artifact consumed by the Bruno test runner rather than application code.

Because this module has no collaborators and a single file (`local.bru`), its public surface exists entirely to parameterize HTTP requests issued by the Bruno collection against a locally running Execution Service instance. The absence of code-level coupling means changes to these environment values propagate only at runtime through the Bruno toolchain, not through compile-time or import-time dependencies. For teams onboarding to the Execution Service test infrastructure, this module represents the entry point for local environment setup: the variables here must align with the service's expected authentication and resource identifiers.

For the file inventory and additional context, see the Codebase Guide entry for `bruno-collection/Execution Service/environments`.

_Domain hint: `API testing / workflow execution service configuration`_

## Responsibility

Provides Bruno API client environment configuration for the Execution Service in local development. Defines variables such as `BASE_URL`, `token`, `tenant_id`, `workflow_id`, `step_id`, and `journey_id` used when executing API test requests against a locally running Execution Service. This module is isolated with no code-level dependencies on other modules; it functions purely as a configuration input for the Bruno collection runtime.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service__environments.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
