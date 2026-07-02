# Module — `bruno-collection/Execution Service/environments` (LLD)

The `bruno-collection/Execution Service/environments` module is a configuration leaf with zero fan-in and zero fan-out, serving exclusively as a Bruno API client environment definition for local development against the Execution Service. Its public surface exposes six exported symbols—`BASE_URL`, `tenant_id`, `workflow_id`, `step_id`, `journey_id`, and `token`—which together provide the target endpoint and reusable test identifiers required when manually exercising Execution Service endpoints from the Bruno tooling. Because this module declares no collaborators and no other module imports it, it sits outside the runtime dependency graph; it exists solely to support developer workflows during manual API exploration and ad-hoc verification.

The single file `local.bru` contains all configuration, establishing a hermetic environment definition that points to a local instance and pre-populates authentication credentials and common request parameters. This isolation ensures that changes to test identifiers or auth tokens remain confined to the developer experience without coupling to production code or automated test suites. The lack of dependents confirms that automated integration tests obtain their configuration through other channels, leaving this module as a convenience layer for interactive Bruno sessions.

For the complete file listing and detailed purpose statement, consult the **Codebase Guide** entry for `bruno-collection/Execution Service/environments`.

_Domain hint: `Workflow execution service — API testing/tooling configuration`_

## Responsibility

Provides Bruno API client environment configuration for the Execution Service, defining the local development target with `BASE_URL` and reusable identifiers (`tenant_id`, `workflow_id`, `step_id`, `journey_id`) and an auth `token` used when manually exercising Execution Service endpoints from Bruno.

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
| `bruno-collection/Execution Service/environments/local.bru` | Defines local development environment configuration for the Execution Service API, providing base… | `BASE_URL`, `tenant_id`, `workflow_id`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service__environments.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
