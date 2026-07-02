# Module — `bruno-collection/Execution Service/environments` (LLD)

The `bruno-collection/Execution Service/environments` module defines a single Bruno environment configuration that isolates local development variables for the Execution Service API collection. With a fan-in and fan-out both at zero, this is a pure leaf module—it exports six symbols (`BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `token`, `journey_id`) but references no other modules and is referenced by none, standing entirely outside the runtime dependency graph. The public surface exists solely to supply shared variable bindings to individual `.bru` request definitions when exercised through the Bruno API client against a local instance.

Because the module has no collaborators, it imposes no coupling on the broader system; engineers modifying `local.bru` operate in complete isolation. The single file inside supplies all six exported names, meaning the environment configuration cannot drift across multiple sources—a desirable property for test infrastructure that must remain consistent across invocations.

For the complete file listing and domain context, consult the **Codebase Guide** entry for `bruno-collection/Execution Service/environments`, which enumerates the exact `.bru` environment definition file and its variable schema.

_Domain hint: `Workflow execution service API testing / local development configuration`_

## Responsibility

Provides Bruno environment configuration for local development of the Execution Service API collection, defining shared variables (base URL, authentication token, and resource identifiers) that individual request definitions reference when exercised against a local instance. This module is isolated in the dependency graph and stands alone as configuration input to the Bruno API client.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service__environments.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
